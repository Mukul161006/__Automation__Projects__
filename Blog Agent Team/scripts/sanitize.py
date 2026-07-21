#!/usr/bin/env python3
"""
Sanitize n8n workflow exports for public/template release.

Reads every *.json in workflows/raw/, strips all secrets and client-specific
data, trims to the importable shape (name/nodes/connections/settings), and
writes clean files to workflows/.

Usage:  python3 scripts/sanitize.py
"""
import json, re, sys, pathlib

RAW_DIR   = pathlib.Path(__file__).resolve().parent.parent / "workflows" / "raw"
OUT_DIR   = pathlib.Path(__file__).resolve().parent.parent / "workflows"

# --- redaction map is kept OUT of version control ----------------------------
# It contains your real IDs / host / brand strings. Copy the example and fill it:
#   cp scripts/redactions.example.json scripts/redactions.local.json
# (redactions.local.json is git-ignored.) Pattern-based scrubbing below still
# runs even without it.
_REDACT_FILE = pathlib.Path(__file__).resolve().parent / "redactions.local.json"
if _REDACT_FILE.exists():
    _r = json.loads(_REDACT_FILE.read_text())
    SECRET_STRINGS = _r.get("secret_strings", {})
    BRAND_SUBS = [tuple(x) for x in _r.get("brand_subs", [])]
else:
    print("  (no redactions.local.json — running pattern-based scrub only)")
    SECRET_STRINGS, BRAND_SUBS = {}, []

# --- nice filenames by workflow name -----------------------------------------
NAME_TO_FILE = {
    "research agent":            "1-research-agent.json",
    "ideation agent":            "2-ideation-agent.json",
    "final draft agent":         "3-final-draft-agent.json",
    "reviewer & publisher agent":"4-reviewer-publisher.json",
    "master orchestrator":       "5-master-orchestrator.json",
}

SLACK_ID_RE = re.compile(r"^[UCWDGB][A-Z0-9]{6,}$")  # Slack user/channel/team IDs


def scrub_strings(obj):
    """Recursively apply literal + brand + regex string replacements."""
    if isinstance(obj, dict):
        return {k: scrub_strings(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [scrub_strings(v) for v in obj]
    if isinstance(obj, str):
        s = obj
        for a, b in SECRET_STRINGS.items():
            s = s.replace(a, b)
        for a, b in BRAND_SUBS:
            s = s.replace(a, b)
        return s
    return obj


def scrub_credentials(nodes):
    """Blank out credential IDs (keep the human-readable name as a hint)."""
    for n in nodes:
        creds = n.get("credentials")
        if isinstance(creds, dict):
            for ctype, cval in creds.items():
                if isinstance(cval, dict) and "id" in cval:
                    cval["id"] = "YOUR_CREDENTIAL_ID"


def scrub_slack_and_subworkflow(nodes):
    """Replace Slack user/channel IDs and Execute-Sub-workflow IDs with placeholders."""
    def walk(v, is_slack):
        if isinstance(v, dict):
            # resource-locator objects: {"__rl":true,"value":"U0...","mode":"list",...}
            if v.get("__rl") and isinstance(v.get("value"), str):
                val = v["value"]
                if SLACK_ID_RE.match(val):
                    v["value"] = "YOUR_SLACK_ID"
                    if "cachedResultName" in v:
                        v["cachedResultName"] = "approver"
                # Execute Sub-workflow references (n8n workflow IDs are ~16 alnum)
                elif v.get("mode") == "list" and re.match(r"^[A-Za-z0-9]{12,20}$", val):
                    v["value"] = "YOUR_SUBWORKFLOW_ID"
            for k, x in list(v.items()):
                # plain-string Slack IDs inside a Slack node (e.g. options.channelId)
                if is_slack and isinstance(x, str) and SLACK_ID_RE.match(x):
                    v[k] = "YOUR_SLACK_ID"
                else:
                    walk(x, is_slack)
        elif isinstance(v, list):
            for x in v:
                walk(x, is_slack)
    for n in nodes:
        is_slack = "slack" in n.get("type", "").lower()
        walk(n.get("parameters", {}), is_slack)


def sanitize(doc):
    # unwrap {"data": {...}} if present (MCP shape)
    wf = doc.get("data", doc)
    trimmed = {
        "name":        wf.get("name", "workflow"),
        "nodes":       wf.get("nodes", []),
        "connections": wf.get("connections", {}),
        "settings":    wf.get("settings", {}),
    }
    # drop instance-only settings that shouldn't ship
    trimmed["settings"].pop("availableInMCP", None)
    scrub_credentials(trimmed["nodes"])
    scrub_slack_and_subworkflow(trimmed["nodes"])
    trimmed = scrub_strings(trimmed)
    return trimmed


def main():
    if not RAW_DIR.exists() or not any(RAW_DIR.glob("*.json")):
        print(f"No exports found in {RAW_DIR}. Download the 5 workflow JSONs there first.")
        sys.exit(1)
    for f in sorted(RAW_DIR.glob("*.json")):
        doc = json.loads(f.read_text())
        clean = sanitize(doc)
        fname = NAME_TO_FILE.get(clean["name"].strip().lower(),
                                 re.sub(r"[^a-z0-9]+", "-", clean["name"].lower()).strip("-") + ".json")
        out = OUT_DIR / fname
        out.write_text(json.dumps(clean, indent=2, ensure_ascii=False))
        print(f"  {f.name}  ->  {fname}   ({len(clean['nodes'])} nodes)")
    print("Done. Review workflows/*.json, then commit.")


if __name__ == "__main__":
    main()
