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

# Launch the dashboard (aging table + review & approve panel)
streamlit run app.py
```

## Status

Day 1 done: mock data, ingestion + aging/risk scoring, Groq drafting prompt with tone-escalation tiers, and a Streamlit dashboard shell (aging table + review & approve panel, edit/approve/skip wired to `data/review_queue.csv`). Day 2 next: simulated send + tracker, metrics/charts panel, Phase 5 response parsing, replies tab, polish, video, writeup.
