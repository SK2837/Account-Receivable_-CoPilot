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

# Draft follow-up emails via Groq (needs GROQ_API_KEY in .env)
python src/draft.py --limit 3     # test on a few rows, print only
python src/draft.py --all         # draft every overdue invoice -> data/review_queue.csv

# Phase 5: classify mock payer replies and update the tracker
python src/parse_replies.py

# Launch the dashboard (aging table, KPIs/chart, review & approve, replies, tracker)
streamlit run app.py
```

## Status

Day 1 + Day 2 morning done: mock data, ingestion + aging/risk scoring, Groq drafting with tone-escalation tiers, a Streamlit dashboard (aging table, KPI/chart panel, review & approve panel wired to `data/review_queue.csv`, simulated send updating `data/tracker.csv`), and Phase 5 response parsing (mock payer replies classified by Groq — payment promised / dispute / extension requested / unclear / no response — shown in the replies panel and the full tracker table). End-to-end dry run passed. Next: Day 2 afternoon — polish, video, writeup under the DEFINE/TRAIN/DEPLOY/MONITOR structure.
