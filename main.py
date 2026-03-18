"""
Workflow Automation Demo — FastAPI
Portfolio piece demonstrating a production-ready lead intake & triage pipeline.

Pipeline: Webhook → Validate → Classify → Enrich → Route → Audit Log

Works in stub mode (no API key needed) or live mode (set ANTHROPIC_API_KEY).
"""

import os
import uuid
import json
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr

# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Workflow Automation Demo",
    description=(
        "Portfolio demo: Lead Intake & Triage Automation Pipeline.\n\n"
        "Simulates a real-world automation: receive a lead via webhook, "
        "classify priority, enrich with business context, route to CRM + notifications."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── In-memory CRM log (replace with Airtable/Notion/HubSpot in production) ───

crm_log: list[dict] = []

# ── Schemas ───────────────────────────────────────────────────────────────────


class LeadInput(BaseModel):
    name: str
    email: str
    business: str
    message: str
    source: Optional[str] = "website"


class PipelineStep(BaseModel):
    step: int
    name: str
    status: str  # "ok" | "skipped" | "error"
    output: dict


class LeadResult(BaseModel):
    run_id: str
    received_at: str
    mode: str  # "stub" | "live"
    lead: dict
    pipeline: list[PipelineStep]
    final_action: str
    crm_entry_id: str


class CRMEntry(BaseModel):
    entry_id: str
    received_at: str
    name: str
    email: str
    business: str
    priority: str
    budget_tier: str
    industry: str
    routed_to: list[str]
    source: str


# ── Stub classification logic ─────────────────────────────────────────────────

HOT_KEYWORDS = [
    "urgent", "asap", "immediately", "ready to start", "this week",
    "budget approved", "quote", "price", "how much", "cost",
]
WARM_KEYWORDS = [
    "interested", "looking into", "considering", "exploring", "next month",
    "soon", "few weeks", "demo", "learn more",
]

INDUSTRY_HINTS = {
    "clinic": "healthcare", "medical": "healthcare", "doctor": "healthcare",
    "dental": "healthcare", "physio": "healthcare",
    "gym": "fitness", "fitness": "fitness", "yoga": "fitness", "trainer": "fitness",
    "plumber": "trades", "electrician": "trades", "builder": "trades",
    "contractor": "trades", "roofer": "trades", "hvac": "trades",
    "restaurant": "hospitality", "cafe": "hospitality", "hotel": "hospitality",
    "estate": "real_estate", "property": "real_estate", "realtor": "real_estate",
    "law": "legal", "attorney": "legal", "solicitor": "legal",
    "software": "tech", "saas": "tech", "startup": "tech", "tech": "tech",
    "shop": "retail", "store": "retail", "boutique": "retail",
}

BUDGET_BY_INDUSTRY = {
    "healthcare": "€2k–5k",
    "fitness": "€500–2k",
    "trades": "€500–1.5k",
    "hospitality": "€1k–3k",
    "real_estate": "€1.5k–4k",
    "legal": "€2k–6k",
    "tech": "€3k–10k",
    "retail": "€800–2.5k",
    "unknown": "€500–3k",
}


def stub_classify(message: str) -> dict:
    text = message.lower()
    hot_hits = [kw for kw in HOT_KEYWORDS if kw in text]
    warm_hits = [kw for kw in WARM_KEYWORDS if kw in text]

    if hot_hits:
        priority = "hot"
        confidence = min(0.95, 0.70 + len(hot_hits) * 0.05)
        reasoning = f"Contains high-intent signals: {', '.join(hot_hits[:3])}"
    elif warm_hits:
        priority = "warm"
        confidence = min(0.85, 0.60 + len(warm_hits) * 0.05)
        reasoning = f"Contains moderate-intent signals: {', '.join(warm_hits[:3])}"
    else:
        priority = "cold"
        confidence = 0.65
        reasoning = "No strong buying signals detected. Nurture sequence recommended."

    return {"priority": priority, "confidence": confidence, "reasoning": reasoning}


def stub_enrich(business: str, message: str) -> dict:
    combined = (business + " " + message).lower()
    industry = "unknown"
    for keyword, ind in INDUSTRY_HINTS.items():
        if keyword in combined:
            industry = ind
            break
    budget_tier = BUDGET_BY_INDUSTRY.get(industry, BUDGET_BY_INDUSTRY["unknown"])
    return {
        "industry": industry,
        "estimated_budget": budget_tier,
        "recommended_service": _recommend_service(industry),
    }


def _recommend_service(industry: str) -> str:
    mapping = {
        "healthcare": "AI appointment booking + patient FAQ chatbot",
        "fitness": "Lead capture chatbot + class booking automation",
        "trades": "Quote request automation + follow-up sequences",
        "hospitality": "Reservation chatbot + review response automation",
        "real_estate": "Listing inquiry chatbot + lead scoring pipeline",
        "legal": "Intake form automation + consultation scheduler",
        "tech": "Custom AI agent development + workflow automation",
        "retail": "Customer service chatbot + order status automation",
        "unknown": "Consultation required — general automation audit",
    }
    return mapping.get(industry, mapping["unknown"])


# ── Live classification (Claude-powered) ──────────────────────────────────────


async def live_classify_and_enrich(lead: LeadInput) -> dict:
    """Uses Claude to classify and enrich the lead intelligently."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("No API key")

    try:
        import anthropic

        client = anthropic.Anthropic(api_key=api_key)

        prompt = f"""You are a sales triage AI. Analyse this inbound lead and return JSON only.

Lead:
- Name: {lead.name}
- Business: {lead.business}
- Message: {lead.message}
- Source: {lead.source}

Return this exact JSON structure (no markdown, no explanation):
{{
  "priority": "hot|warm|cold",
  "confidence": 0.0-1.0,
  "reasoning": "one sentence",
  "industry": "detected industry or unknown",
  "estimated_budget": "e.g. €1k-3k",
  "recommended_service": "most relevant service to pitch"
}}"""

        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=256,
            messages=[{"role": "user", "content": prompt}],
        )
        return json.loads(response.content[0].text)

    except Exception:
        return None  # caller falls back to stub


# ── Notification stubs ────────────────────────────────────────────────────────


def stub_notify_slack(lead_name: str, priority: str, run_id: str) -> dict:
    """In production: POST to Slack webhook URL."""
    return {
        "channel": "#leads",
        "message": f"🔥 New {priority.upper()} lead: {lead_name} (run: {run_id[:8]})",
        "status": "sent (stub)",
    }


def stub_notify_email(to: str, lead_name: str, priority: str) -> dict:
    """In production: call SendGrid / Resend / AWS SES."""
    return {
        "to": to,
        "subject": f"[{priority.upper()}] New lead: {lead_name}",
        "status": "sent (stub)",
    }


# ── Pipeline runner ───────────────────────────────────────────────────────────


async def run_pipeline(lead: LeadInput) -> LeadResult:
    run_id = str(uuid.uuid4())
    received_at = datetime.utcnow().isoformat() + "Z"
    mode = "live" if os.getenv("ANTHROPIC_API_KEY") else "stub"
    steps: list[PipelineStep] = []

    # Step 1: Validate & normalise
    normalized = {
        "name": lead.name.strip().title(),
        "email": lead.email.strip().lower(),
        "business": lead.business.strip(),
        "message": lead.message.strip(),
        "source": lead.source or "website",
    }
    steps.append(PipelineStep(
        step=1,
        name="validate_and_normalize",
        status="ok",
        output={"normalized_fields": list(normalized.keys()), "data": normalized},
    ))

    # Step 2: Classify priority
    classification = None
    if mode == "live":
        raw = await live_classify_and_enrich(lead)
        if raw:
            classification = {k: raw[k] for k in ("priority", "confidence", "reasoning") if k in raw}
            enrichment_from_live = {k: raw[k] for k in ("industry", "estimated_budget", "recommended_service") if k in raw}

    if not classification:
        classification = stub_classify(lead.message)

    steps.append(PipelineStep(
        step=2,
        name="classify_priority",
        status="ok",
        output={"engine": mode, **classification},
    ))

    # Step 3: Enrich
    if mode == "live" and 'enrichment_from_live' in dir():
        enrichment = enrichment_from_live  # type: ignore[name-defined]
    else:
        enrichment = stub_enrich(lead.business, lead.message)

    steps.append(PipelineStep(
        step=3,
        name="enrich_lead",
        status="ok",
        output=enrichment,
    ))

    # Step 4: Route
    priority = classification["priority"]
    routed_to = ["crm_log"]
    notifications = []

    if priority == "hot":
        slack_result = stub_notify_slack(normalized["name"], priority, run_id)
        email_result = stub_notify_email(
            "owner@yourbusiness.com", normalized["name"], priority
        )
        notifications.extend([
            {"channel": "slack", **slack_result},
            {"channel": "email", **email_result},
        ])
        routed_to.extend(["slack_alert", "email_alert"])

    elif priority == "warm":
        slack_result = stub_notify_slack(normalized["name"], priority, run_id)
        notifications.append({"channel": "slack", **slack_result})
        routed_to.append("slack_alert")

    # cold → CRM only, no immediate notification

    steps.append(PipelineStep(
        step=4,
        name="route_and_notify",
        status="ok",
        output={"routed_to": routed_to, "notifications_sent": notifications},
    ))

    # Step 5: Log to CRM
    crm_entry_id = f"CRM-{run_id[:8].upper()}"
    crm_record = {
        "entry_id": crm_entry_id,
        "received_at": received_at,
        "name": normalized["name"],
        "email": normalized["email"],
        "business": normalized["business"],
        "priority": priority,
        "budget_tier": enrichment.get("estimated_budget", "unknown"),
        "industry": enrichment.get("industry", "unknown"),
        "routed_to": routed_to,
        "source": normalized["source"],
    }
    crm_log.append(crm_record)

    steps.append(PipelineStep(
        step=5,
        name="log_to_crm",
        status="ok",
        output={"entry_id": crm_entry_id, "crm_size": len(crm_log)},
    ))

    final_action = {
        "hot": "Logged to CRM + Slack alert + Owner email sent. Follow up within 1 hour.",
        "warm": "Logged to CRM + Slack alert. Follow up within 24 hours.",
        "cold": "Logged to CRM. Added to 5-step nurture email sequence.",
    }[priority]

    return LeadResult(
        run_id=run_id,
        received_at=received_at,
        mode=mode,
        lead=normalized,
        pipeline=steps,
        final_action=final_action,
        crm_entry_id=crm_entry_id,
    )


# ── Routes ────────────────────────────────────────────────────────────────────


@app.get("/")
def root():
    mode = "live" if os.getenv("ANTHROPIC_API_KEY") else "stub"
    return {
        "service": "Workflow Automation Demo",
        "description": "Lead Intake & Triage Pipeline",
        "version": "1.0.0",
        "mode": mode,
        "pipeline_steps": [
            "1. validate_and_normalize",
            "2. classify_priority",
            "3. enrich_lead",
            "4. route_and_notify",
            "5. log_to_crm",
        ],
        "docs": "/docs",
    }


@app.post("/webhook/lead", response_model=LeadResult)
async def ingest_lead(lead: LeadInput):
    """
    Main webhook endpoint. Submit a lead and receive the full pipeline trace.

    Try these example messages to see different priority levels:
    - HOT:  "I need this ASAP, budget is approved, how much does it cost?"
    - WARM: "We're interested and looking to implement something next month."
    - COLD: "Just browsing to see what's out there."
    """
    return await run_pipeline(lead)


@app.get("/crm", response_model=list[dict])
def get_crm():
    """View all leads currently in the CRM log (in-memory, resets on restart)."""
    return crm_log


@app.get("/crm/{entry_id}")
def get_crm_entry(entry_id: str):
    entry = next((e for e in crm_log if e["entry_id"] == entry_id), None)
    if not entry:
        raise HTTPException(status_code=404, detail="CRM entry not found")
    return entry


@app.delete("/crm")
def clear_crm():
    crm_log.clear()
    return {"cleared": True, "crm_size": 0}


@app.get("/health")
def health():
    mode = "live" if os.getenv("ANTHROPIC_API_KEY") else "stub"
    return {"status": "ok", "mode": mode, "crm_entries": len(crm_log)}
