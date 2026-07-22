# 📋 Standard Operating Procedure — AI Blog Automation

**Version:** 1.0 (baseline — pre-humanizer)
**Platform:** self-hosted n8n
**Cadence:** Mondays & Thursdays, 12:00 (instance timezone) — cron `0 12 * * 1,4`

This SOP describes how to run, monitor, approve, and maintain the pipeline **as it exists today**. Keep it updated as the system changes.

---

## 1. Purpose & scope
Automatically produce one on-brand, SEO-grounded blog draft per scheduled run, with **two human approval gates** (idea selection + publish sign-off). The system researches, ideates, drafts, self-edits, and hands a finished Markdown draft to the team via Slack. It does **not** auto-publish (the target site has no CMS API yet).

---

## 2. System at a glance

| # | Sub-workflow | What it does | LLM |
|---|---|---|---|
| 1 | **Research Agent** | SerpApi (Search + Autocomplete + News) → SEO Extractor → keyword DB + `seo_params` | none (code only) |
| 2 | **Ideation Agent** | 3 SEO-grounded concepts → Slack pick | Groq primary, Gemini fallback |
| 3 | **Final Draft Agent** | Full 1,300–1,600 word article | Gemini primary, Groq fallback |
| 4 | **Reviewer & Publisher** | Rubric edit → revise-if-needed → Slack file + logs → publish gate | Gemini primary, Groq fallback |
| 5 | **Master Orchestrator** | Schedule + calls 1→2→(IF)→3→4 | — |

Data flows Research → Ideation → (if approved) → Draft → Review, one JSON payload passed between each.

---

## 3. Running a cycle (the operator's view)

A run is **mostly hands-off** with two decision points in Slack:

1. **Trigger** — fires automatically on schedule. (Manual: open **Master Orchestrator** → **Execute workflow**.)
2. **🛑 Gate 1 — Idea selection.** A Slack message lists **3 blog concepts**. Reply with `1`, `2`, or `3` to pick, or `reject` to cancel the run. *(Waits up to 6 hours.)*
3. The system drafts and self-edits (may auto-revise once).
4. **🛑 Gate 2 — Publish sign-off.** A Slack message posts the **draft `.md` file** + editor score. Approve → marked **ready for the dev/publishing team**. Reject → killed (file retained).

**Approver:** the designated reviewer (set in the Slack nodes). Only they need to act.

---

## 4. Where outputs land
- **Draft file:** uploaded as `<slug>.md` to the configured Slack channel/DM.
- **Google Sheet — `Ideation` tab:** every chosen idea (dedup by Title). Feeds future dedup.
- **Google Sheet — `Research Log` tab:** the **keyword database** — one row per SEO keyword (Keyword / Type / Search Intent / Seed Query / First Seen), dedup by Keyword.
- **Google Sheet — `Execution Log` tab:** one row per finished run (title, niche, word count, editor score, revised?, file URL, status).

---

## 5. Monitoring
- **n8n → Executions** tab (per workflow) shows every run, green/red, with timing.
- A healthy run: Research green → Ideation green (after your pick) → Draft green → Review green → Slack sign-off.
- The **Execution Log** sheet is the business-level record; the **n8n Executions** view is the technical one.

---

## 6. Troubleshooting (most common → rarest)

| Symptom | Cause | Fix |
|---|---|---|
| **"too many requests" / 429** | Free-tier rate limit (Groq 12k/min·100k/day; Gemini ~20/min) — usually from rapid testing | Wait for the window to reset; production cadence never hits this. Fallback provider usually covers it. |
| **Flow stops after Ideation** | Sub-workflow returned 0 items (e.g. empty dedup sheet, or a node after the return node hijacked output) | Ensure `Read Last 60 Titles` has **Always Output Data** on; the return payload must be the **last** node. |
| **"Model output doesn't fit required format"** | Structured Output Parser too strict (enum / nested arrays) | Relax schema (no hard enums; flatten nested arrays-of-objects). |
| **`Cannot read ... 'parts'`** | Gemini thinking model starved its token budget | Raise `maxOutputTokens` (8192) + slim the prompt. |
| **Sheet columns empty / junk columns** | Google Sheets set to "Map Automatically" | Use manual mapping, or a code node emitting a flat object whose keys equal the exact headers. |
| **IF always routes to reject** | Slack reply path mismatch | Confirm the IF reads the actual reply field (`$json.data.text`). |

Always read the **actual execution log** (n8n → Executions → open the red one) before changing anything.

---

## 7. Maintenance
- **Quotas:** free tiers are ample for 2×/week. If testing heavily, space runs out or add a 3rd free provider as tertiary fallback.
- **Keyword DB:** grows over time; Append-or-Update keeps it de-duplicated. Periodically review for the best long-tail terms.
- **Credential rotation:** if any API key is rotated, update the single n8n credential — all nodes referencing it update automatically.
- **Model swap:** to change primary/fallback, reorder the model connections on the AI Agent (index 0 = primary, 1 = fallback).
- **Brand voice:** edit the system prompts in Ideation + Final Draft to evolve the DNA.

---

## 8. Configuration reference
**Credentials required:** SerpApi · Groq · Google Gemini · Google Sheets OAuth · Slack OAuth *(+ any additional model provider you add).*

**Google Sheet tabs & headers (exact — nodes map by name):**
- `Ideation`: `Title | Slug | Niche | Meta Description | Primary Keyword | Date | Status`
- `Research Log`: `Keyword | Type | Search Intent | Seed Query | First Seen`
- `Execution Log`: `Timestamp | Title | Niche | Word Count | Editor Score | Revised | Editor Issues | Draft File URL | Status`

**Activation:** the **Master Orchestrator** must be **Active** for the schedule to fire. Sub-workflows run whether active or not (they're called, not scheduled).

---

## 9. Change log
| Version | Date | Change |
|---|---|---|
| 1.0 | baseline | Full 5-workflow pipeline; SEO keyword engine; dual-provider fallback; 2 approval gates; Slack file delivery |
| _next_ | _tbd_ | Humanizer pass (Nemotron) added after the Drafter, Error Notification Set Up for Dev Team, SEO Injections |
