# GA4 Daily Analytics Digest (n8n)

Every morning this workflow pulls your Google Analytics numbers, compares them to yesterday, asks Gemini what it means, and posts the whole thing to Slack — as a message **and** as a PDF with charts.

No one has to open GA4 and dig through dashboards.

**Status:** Production
**Runs:** Daily at 9:00 AM
**Stack:** n8n · Google Analytics 4 API · Google Gemini · QuickChart · Slack

---

## The problem

Checking GA4 daily is a 10–15 minute chore: open the dashboard, note the numbers, compare to yesterday, work out what changed, then tell the team. Most days it just gets skipped — so traffic drops go unnoticed for a week.

This runs it automatically and drops the answer where the team already is.

---

## How it works

```
Daily Trigger (9:00 AM)
       │
       ▼
6 × GA4 queries  ──►  Format Report  ──►  Gemini Insights
(today, yesterday,        (JS code)         (what changed & why)
 pages, channels,               │                   │
 countries, devices)            └─────────┬─────────┘
                                          ▼
                              Compose Final Message
                                          │
                                          ▼
                              📩 Post to Slack
                                          │
                                          ▼
                    HTML Builder ──► HTML to PDF ──► 📎 Upload PDF
                    (4 QuickChart images)              to Slack
```

---

## What the digest contains

**📈 Top Metrics** — each with a 🟢▲ / 🔴▼ arrow vs yesterday:
Total Users · Sessions · Page Views · Events · Engagement Time · Sessions per User

**📄 Top Pages** — top 5 by views (URLs get cleaned into readable names, so `/blog/my-post` becomes `Blog/My Post`)

**🌐 Top Channels** — top 5 traffic sources by sessions

**🗺️ Top Countries** — top 5 by users

**📱 Devices** — mobile / desktop / tablet split

**🧠 AI Insights & Next Actions** — Gemini reads the raw numbers and writes 3–5 bullets: what changed, why it matters, and one concrete action. Capped at 130 words so it stays readable.

**📎 PDF attachment** — the same report with 4 charts: a bar chart of today's metrics, sessions by channel, a device doughnut, and top pages.

---

## Setup

1. **Import** the JSON into n8n: **Workflows → Import from File**

2. **Replace the placeholders** — search the file for these:

   | Find | Replace with |
   |---|---|
   | `YOUR_GA4_PROPERTY_ID` | Your GA4 property ID (**6 places** — every GA node) |
   | `YOUR_SLACK_CHANNEL` | Channel name for the message, e.g. `#analytics` |
   | `YOUR_SLACK_CHANNEL_ID` | Channel **ID** for the PDF upload, e.g. `C01ABC23DEF` |
   | `yourwebsite.com` | Your domain (inside the Format Report node's Gemini prompt) |

3. **Connect credentials** — Google Analytics (OAuth2), Google Gemini, Slack

4. **Install the PDF node** — this uses the community node `@custom-js/n8n-nodes-pdf-toolkit-v2`. Install it via **Settings → Community Nodes**, or delete the `HTML to PDF` and `Upload PDF` nodes if you only want the Slack message.

5. **Activate** the workflow. It runs daily at 9:00 AM — change the cron in the Daily Trigger node if you want a different time.

---

## Design notes

- **Why 9 AM, not earlier.** The report compares *today so far* against *yesterday*. Running it too early means "today" has barely any data and every metric reads as a huge drop. 9 AM gives enough of a signal to be useful while still landing before the workday starts. If you want full-day comparisons instead, switch the two totals nodes to custom date ranges (yesterday vs. the day before) — the GA4 node's built-in dropdown doesn't offer "2 days ago".

- **Slack needs two different values.** The message post wants a channel *name*; the PDF upload wants a channel *ID*. They're not interchangeable.

- **Charts are built by QuickChart**, a free external service. Chart data travels inside the image URL, so if your analytics numbers are sensitive, self-host QuickChart instead.

- **Slack nodes retry 3 times** with a backoff, so a brief Slack outage won't kill the run.

- **Empty data is handled** — if a section has no rows yet, it prints `_no data yet_` instead of breaking.

- **Metric aggregation is defensive** — every value is parsed with a `|| 0` fallback, and percentage change against a zero baseline shows `🆕 new` instead of dividing by zero.

- **No credentials in this file** — you supply your own.

---

**Mukul Pratap Singh** — AI Automation Engineer
[LinkedIn](https://www.linkedin.com/in/mukul-pratap-singh-b5a98030a) · mukulpratapsingh1610@gmail.com

