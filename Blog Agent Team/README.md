# 🤖 AI Blog Automation — Multi-Agent n8n Pipeline

A production-grade, **mostly-free** multi-agent content pipeline built in [n8n](https://n8n.io). It researches live SEO signals, ideates on-brand blog concepts, writes a full draft, self-edits against a rubric, and routes everything through human approval gates on Slack — all on a schedule.

Built for a social-media-management agency serving local businesses, but the architecture is **niche-agnostic**: swap the brand voice spec and it works for any content operation.

> **Sanitized template.** All API keys, credentials, spreadsheet IDs, channel/user IDs, and client-specific data have been stripped and replaced with `YOUR_...` placeholders. See [Setup](#setup).

---

## ✨ What it does

Every run (scheduled twice a week) the system:

1. **Researches** the live Google SERP (organic results, People-Also-Ask, related searches, autocomplete, news) via SerpApi.
2. **Extracts SEO keywords** from that data with a free, deterministic algorithm (TF + cross-source co-occurrence + phrase-length) — no embeddings, no paid API. Builds a growing, de-duplicated keyword database.
3. **Ideates** 3 distinct, SEO-grounded blog concepts that follow a strict brand-voice spec.
4. **Human gate #1** — the 3 ideas are posted to Slack; a human picks one (or rejects).
5. **Drafts** a full 1,300–1,600 word article in the brand voice.
6. **Edits** the draft against a 10-point rubric; auto-revises once if it fails.
7. Uploads the draft as a Markdown file to Slack and logs everything to Google Sheets.
8. **Human gate #2** — approve to mark it ready for the dev/publishing team, or kill it.

---

## 🧭 Architecture

A **Master Orchestrator** calls five independent sub-workflows in sequence, passing JSON between them. Keeping them separate means one failing stage never nukes the whole run, and each can be tested in isolation.

```
Schedule (cron)
   │
   ├─▶ 1. Research Agent      SerpApi ×3 → SEO Extractor → keyword DB + seo_params
   │
   ├─▶ 2. Ideation Agent      AI Agent → 3 concepts → 🛑 Slack pick (human gate #1)
   │
   ├─ IF approved ─▶ 3. Final Draft Agent   AI Agent → full markdown blog
   │
   └─▶ 4. Reviewer & Publisher   Editor (rubric) → revise-if-needed → Slack file
                                  upload → logs → 🛑 Slack approve (human gate #2)
```

| Sub-workflow | Role | Key nodes |
|---|---|---|
| **Research Agent** | Pull live SERP signals, derive SEO keywords | SerpApi (Search/Autocomplete/News), SEO Extractor (Code), Sheets |
| **Ideation Agent** | 3 DNA-compliant concepts + human pick | AI Agent, Structured Output Parser, Slack send-and-wait |
| **Final Draft Agent** | Write the full article | AI Agent (plain markdown output) |
| **Reviewer & Publisher** | Grade → revise → save → approval | AI Agent (rubric), Code (build binary), Slack file upload, Sheets |
| **Master Orchestrator** | Schedule + call sub-workflows + branch | Schedule Trigger, Execute Sub-workflow, IF |

### Model strategy
Each AI Agent uses a **primary + fallback** model pair with retry-on-fail:
- **Groq** (`llama-3.3-70b-versatile`) and **Google Gemini** (`gemini-2.5-flash`) — both free tiers.
- Swap primary/fallback freely; the free tiers are ample for a 2×/week cadence.

### The free SEO engine
The **SEO Extractor** is a pure-JavaScript Code node — no paid SEO API, no embeddings. It treats *"a term Google surfaces across organic results + PAA + related + autocomplete simultaneously"* as the relevance signal (co-occurrence), which is more faithful to "what actually ranks" than cosine-similarity on embeddings would be — and it's free and deterministic.

---

## 🛠 Setup

### Prerequisites
- A running n8n instance (self-hosted or cloud)
- Free API accounts: [SerpApi](https://serpapi.com), [Groq](https://console.groq.com), [Google AI Studio](https://aistudio.google.com) (Gemini)
- A Google account (Sheets + optional Docs), a Slack workspace + bot

### Steps
1. **Import** the workflows from `/workflows` into n8n (each `*.json`).
2. **Create credentials** in n8n and attach them where nodes show placeholders:
   - SerpApi, Groq, Google Gemini (PaLM/Generative Language), Google Sheets OAuth, Slack OAuth
3. **Replace placeholders** (search the JSON for `YOUR_`):
   - `YOUR_SHEET_ID` → your Google Sheet ID
   - `YOUR_SLACK_USER_ID` / `YOUR_SLACK_CHANNEL` → your approver / channel
4. **Create the Google Sheet tabs** (headers matter — the nodes map by exact column name):
   - `Ideation` → `Title | Slug | Niche | Meta Description | Primary Keyword | Date | Status`
   - `Research Log` (keyword DB) → `Keyword | Type | Search Intent | Seed Query | First Seen`
   - `Execution Log` → `Timestamp | Title | Niche | Word Count | Editor Score | Revised | Editor Issues | Draft File URL | Status`
5. **Write your brand-voice spec** into the Ideation + Drafter system prompts (replace the placeholder DNA).
6. **Test each sub-workflow in isolation**, then activate the Master Orchestrator.

---

## 🎓 The Journey & Challenges

This wasn't a clean one-shot build — it was ~a dozen rounds of real debugging. Documenting it because these are the traps *anyone* wiring LLMs into n8n will hit.

### 1. "No-code tool, then why so much code?"
Early drafts leaned on HTTP + Code nodes out of habit. The right instinct in n8n is **native nodes first** (SerpApi Official node, AI Agent node, Structured Output Parser) — Code nodes only where a specific problem genuinely needs code (the SEO extractor, binary file building).

### 2. Gemini "thinking" models silently return empty
`gemini-2.5`/`3.x` are **thinking models** — reasoning tokens count against `maxOutputTokens`. With a small budget they'd burn it all thinking and return **no content parts** → `Cannot read properties of undefined (reading 'parts')`. Fix: high `maxOutputTokens` (8192) + a slim prompt. Also, on some keys `gemini-2.0-flash`/`3-pro` return `limit: 0` (no free quota) while `2.5-flash` works — **verify per model**.

### 3. Structured Output Parser hates nested arrays-of-objects
Complex schemas made Groq's function-calling emit malformed JSON (`tool_use_failed`). Fix: **flatten the schema** — e.g. `macro_stats: [{number, description}]` → three flat string fields. Keep arrays-of-strings only. Also: drop hard `enum`s (the model returns `"pet grooming"` instead of `"pet"` and the whole parse fails).

### 4. Free-tier rate limits are brutal *under testing*
Groq free tier: **12,000 tokens/minute + 100,000/day**. Gemini free: **~20 requests/minute**. Rapid test runs exhaust these fast (a 2×/week production cadence never does). Fixes that helped:
- **Slim the prompt** — never dump raw `JSON.stringify(serpApiResponse)` into a model; map to title+snippet bullets (cut ~5,000 → ~1,200 tokens).
- **Collapse items** — a Sheets read returning 12 rows made the agent run **12 times** (12 LLM calls). Collapse to one item first.
- **Retry-on-fail + Wait cooldowns** to space calls into fresh rate-limit windows.
- **Primary + fallback across two providers** so one being capped doesn't stop the run.

### 5. A sub-workflow returns its *last node's* output
Adding a Slack "announcement" node after the return node meant the sub-workflow returned the **Slack API response** (bot avatar image URLs and all) instead of the `{approved, idea}` payload — so the orchestrator's IF always went false. Fix: a final Set node ("Return to Master") that re-emits the real payload as the terminal node.

### 6. Empty Google Sheet halts the whole pipeline
A Sheets *read* returning 0 rows makes n8n **skip every downstream node** → the sub-workflow returns nothing → the orchestrator dies silently. Fix: enable **"Always Output Data"** so it emits one empty item and the flow continues (this also makes the very first run work).

### 7. Google Sheets "Map Automatically" dumps junk
Auto-map writes *every* incoming field as its own column — so the raw Slack/SerpApi response scattered across dozens of junk columns. Fix: **Map Each Column Manually**, or feed a Code node that outputs a **flat object whose keys are exactly the sheet headers** and let auto-map land them 1:1.

### 8. One row per run vs. one row per item
n8n's Sheets append writes **one row per input item** — no Loop/Split-in-Batches needed. To build a keyword *database* (many rows/run), the Code node just **returns N items**. De-dupe with **Append-or-Update keyed on a unique column** (a Remove-Duplicates node in the main path would delete items and break the flow).

### 9. Publishing target reality-check
The target site was a hardcoded React app with no CMS/API — so "auto-publish" isn't possible. The pipeline routes finished drafts to **Slack (as a Markdown file) + a human approval gate** for the dev team to pick up, until a real publishing endpoint exists. Design around where the content can *actually* go.

---

## 📁 Repo structure

```
.
├── README.md
└── workflows/
    ├── 1-research-agent.json
    ├── 2-ideation-agent.json
    ├── 3-final-draft-agent.json
    ├── 4-reviewer-publisher.json
    └── 5-master-orchestrator.json
```

---

## ⚖️ License & disclaimer

Provided as-is, as a reference architecture. Bring your own API keys and comply with each provider's terms. No credentials or client data are included in this repository.
