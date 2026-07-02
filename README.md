# AR Collections Copilot

A prototype for Amigo's Fast Track: automating a generic Accounts Receivable process. Built as a B2B collections copilot — health-system customers owing Amigo for contracted AI services, not insurance claims or patient balances (see [suggestion.md](suggestion.md) for why).

Full docs:
- [suggestion.md](suggestion.md) — idea review, ranked alternatives, architecture diagram, tech stack
- [plan.md](plan.md) — the weekend day-by-day build checklist this repo follows
- [amigo_alignment.md](amigo_alignment.md) — how the build maps to Amigo's own DEFINE → TRAIN → DEPLOY → MONITOR methodology and core values
- [dashboard_mockup.html](dashboard_mockup.html) — visual target for the Streamlit UI

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in GROQ_API_KEY
```

## Running it

```bash
# Aging + risk scoring snapshot
python src/aging.py

# Override "today" for a reproducible demo run
python src/aging.py --as-of 2026-07-02
```

## Status

Day 1 (in progress): mock data, ingestion + aging/risk scoring — done. Groq-drafted follow-ups, Streamlit dashboard shell, and the review/approve gate are next.
