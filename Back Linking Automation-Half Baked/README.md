# BLA – Backlink Automation Template

A multi-workflow **n8n template** for automating the full backlink
lifecycle — monitoring, indexing, reporting, and (WIP) prospecting/outreach.

Built for self-hosted n8n. **Free-stack-first** — no paid SEO APIs
required to run the current workflows.

---

## What's Inside

| # | Workflow | Purpose | Schedule |
|---|---|---|---|
| 1 | Backlink Health Checker | Reads your known backlinks from a Google Sheet, checks if each is still live, updates the Status column, sends daily Slack summary | Daily 12 PM |
| 2 | Google Indexing Auto-Submitter | Reads your sitemap, submits each URL to Google Indexing API for faster re-crawl, logs results to sheet | Daily 1 PM |
| 3 | Weekly Backlink Report | Aggregates the week's Live/Lost changes, top-DR gains, portfolio snapshot, posts to Slack | Mondays 5 PM |
| 4 | DR Threshold Alert | Watches the Backlinks sheet in real-time; whenever a high-DR (≥ 50) backlink is added, sends instant Slack DM | Real-time (1-min poll) |

---

## Architecture

```
Backlinks Tracker (Google Sheet)
   ├── Backlinks tab      ← human-added rows, monitored by W1
   ├── Indexing Log tab   ← auto-written by W2
   └── HARO Pitches tab   ← (future) prospecting pipeline
        ↑
n8n Workflows (self-hosted)
        ↓
Slack DM notifications
        ↓
You (or your SEO team) — actioning results
```

---

## Placeholders to Fill In

Before importing, do a global find-and-replace across `workflows/*.json`:

| Placeholder | Where to get it | Example |
|---|---|---|
| `SPREADSHEET_ID_HERE` | From your Google Sheet URL: `docs.google.com/spreadsheets/d/<ID>/edit` | `1ABC...xyz` |
| `SLACK_USER_ID_HERE` | Slack profile → 3-dot menu → Copy member ID | `U01ABC234DE` |
| `NOTIFICATION_EMAIL_HERE` | Your ops email | `you@example.com` |
| `YOUR_DOMAIN_HERE` | The domain you're building backlinks for | `mysite.com` |

---

## Setup

1. **Google Sheet setup** — Create a spreadsheet titled `Backlinks Tracker` with three tabs:
   - **Backlinks** — columns: `Backlink URL | Target URL | Anchor Text | DR | Status | Last Checked | Date Added`
   - **Indexing Log** — columns: `Page URL | Submitted At | HTTP Status | Result | Response`
   - **HARO Pitches** — (used by a future workflow, structure TBD)

2. **Credentials in n8n** — you'll need:
   - Google Sheets OAuth
   - Slack OAuth
   - Google OAuth2 (with `https://www.googleapis.com/auth/indexing` scope) for Workflow 2

3. **Import workflows** — In n8n → Workflows → Import from File → select each JSON.

4. **Fill placeholders** — Open each workflow's Config node and replace placeholder values.

5. **Attach credentials** — Each Google Sheets, Slack, and HTTP node needs its credential re-connected after import.

6. **Activate** — Toggle each workflow on.

---

## Known Limitations

- **Workflow 2 (Google Indexing)** requires **Owner-level access** on the GSC property for the target domain. Lower access levels (Full user, Restricted) will hit `Permission denied / URL ownership` errors. Verify GSC access before activating.
- The pipeline is currently one-way: manually-added backlinks are monitored, but automatic discovery of new backlinks (via GSC harvesting) is not yet included — planned for a future workflow.

---

## Roadmap

- [ ] **Phase 1** – GSC Backlink Harvester (auto-populate the Backlinks tab)
- [ ] **Phase 1** – Directory Submission Bot (auto-submit to 100+ free directories)
- [ ] **Phase 2** – HARO Pitch Drafter (AI-filtered journalist queries)
- [ ] **Phase 2** – Guest Post Target Finder
- [ ] **Phase 2** – Broken Link Scanner
- [ ] **Phase 3** – AI Pitch Generator, Email Sequencer, Reply Classifier

---

## License

MIT — do whatever you want with it. Attribution appreciated but not required.
