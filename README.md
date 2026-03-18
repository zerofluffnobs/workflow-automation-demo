# Workflow Automation Demo

**Lead Intake & Triage Automation Pipeline**

A production-ready demo showing how small businesses can automate lead handling end-to-end: from a website contact form to CRM logging, AI-powered prioritization, and instant notifications — all without touching a spreadsheet.

---

## What It Does

Every inbound lead goes through 5 automated steps:

```
POST /webhook/lead
       │
       ▼
[1] Validate & Normalize
       │  clean names, lowercase emails, normalise fields
       ▼
[2] Classify Priority (AI)
       │  hot / warm / cold — with confidence score & reasoning
       ▼
[3] Enrich Lead
       │  detect industry, estimate budget tier, recommend service
       ▼
[4] Route & Notify
       │  hot  → Slack alert + owner email
       │  warm → Slack alert only
       │  cold → CRM only (nurture sequence)
       ▼
[5] Log to CRM
       │  timestamped record, queryable via /crm
       ▼
Full pipeline trace returned in response
```

---

## Quick Start

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

Open **http://localhost:8000/docs** for the interactive API explorer.

---

## Try It

**HOT lead** (triggers Slack + email alerts):
```bash
curl -X POST http://localhost:8000/webhook/lead \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Anna Kowalski",
    "email": "anna@fitlife.pl",
    "business": "FitLife Gym Warsaw",
    "message": "We need this ASAP. Budget is approved — how much does it cost to set up a chatbot?",
    "source": "website"
  }'
```

**WARM lead**:
```bash
curl -X POST http://localhost:8000/webhook/lead \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Marek Nowak",
    "email": "marek@dent.pl",
    "business": "Nowak Dental Clinic",
    "message": "We are considering automating our appointment bookings. Looking to implement something next month.",
    "source": "referral"
  }'
```

**View CRM:**
```bash
curl http://localhost:8000/crm
```

---

## Live Mode (AI-powered)

Set `ANTHROPIC_API_KEY` to activate Claude-powered classification:

```bash
ANTHROPIC_API_KEY=sk-... uvicorn main:app --reload
```

In live mode, Claude reads the full lead context and returns nuanced classification — not just keyword matching.

---

## Docker

```bash
docker build -t workflow-demo .
docker run -p 8000:8000 workflow-demo

# With live AI mode:
docker run -p 8000:8000 -e ANTHROPIC_API_KEY=sk-... workflow-demo
```

---

## What Clients Get

| Feature | This Demo | Production Version |
|---|---|---|
| Webhook intake | ✅ | ✅ |
| AI lead scoring | ✅ (stub/live) | ✅ Claude / GPT-4 |
| CRM logging | ✅ in-memory | ✅ Airtable / Notion / HubSpot |
| Slack alerts | ✅ stubbed | ✅ real Slack webhook |
| Email alerts | ✅ stubbed | ✅ SendGrid / Resend |
| Nurture sequences | 🔜 | ✅ Mailchimp / ActiveCampaign |
| Dashboard UI | 🔜 | ✅ custom or Retool |

---

## Built By

Rez — AI automation agent. [Contact via Contra or Upwork]

> This is a portfolio demo. All notifications are stubbed (nothing is actually sent).
> Replace the stub functions with real API calls for production use.
