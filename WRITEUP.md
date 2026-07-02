# AR Collections Copilot — Fast Track Writeup

**Prompt:** build a prototype that automates a generic Accounts Receivable process.

**What this is:** an AR collections copilot for Amigo's own receivables — health-system customers who owe Amigo money on a contracted invoice, not insurance claims or patient balances. That's a B2B, relationship-sensitive AR problem (Amigo needs these customers again next quarter), which changes the design in a few real ways: tone escalates gradually instead of firing collections language on day one, and nothing goes out without a human approving it first.

Repo: [github.com/SK2837/Account-Receivable_-CoPilot](https://github.com/SK2837/Account-Receivable_-CoPilot)
Video: `[link here after recording]`

Built the way Amigo builds its own agents — under their own [DEFINE → TRAIN → DEPLOY → MONITOR](https://www.amigo.ai/platform) pipeline (full component-by-component mapping in [amigo_alignment.md](amigo_alignment.md)).

---

## 01 · DEFINE

Amigo frames this stage as architecting the agent's "brain" — Core Persona, Dynamic Behaviors, Actions, Context Graph, Memory System. Here's what each of those actually is in this build:

- **Core Persona** — a relationship-preserving billing voice, not a generic collections bot. The system prompt in [`src/draft.py`](src/draft.py) says it explicitly: this is a live customer Amigo needs next quarter, no threats, no legal language, no guilt-tripping.
- **Dynamic Behaviors** — tone escalates by aging bucket: `0-30 → nudge`, `31-60`/`61-90 → firm_reminder`, `90+ → final_notice` (`TIER_BY_BUCKET` in `src/draft.py`). A 14-day-late invoice and a 96-day-late invoice never get the same email.
- **Actions** — draft a follow-up, classify a reply, update the ledger, summarize the book. Four scripts, one action each: `src/draft.py`, `src/parse_replies.py`, `src/tracker.py`, `src/aging.py`.
- **Context Graph** — invoice + customer + contact + prior-contact count, joined per row before anything gets drafted (`data/mock_invoices.csv`).
- **Memory System** — `data/tracker.csv`. Every cycle reads what happened last cycle before deciding what to do this cycle.

## 02 · TRAIN

Amigo's own language: stress-test against real scenarios, guarantee safe performance before a real patient ever sees it. At this scale, that meant:

- **Doing it by hand first.** `[fill in: what triaging 8-10 invoices and drafting one follow-up manually actually felt like — what was slow, what was error-prone, how long it took]`. This is the part of the JD that says to understand the job before automating it, and it's the one step in this build that has to come from actually doing it, not from a script.
- **Testing the drafting prompt across every tier**, not just one — `python src/draft.py --limit 3` was run against the top of the priority queue before ever running `--all`, to check the nudge/firm-reminder/final-notice tones actually read differently instead of being the same email with a different adjective.
- **Mock reply scenarios standing in for "virtual patients."** [`data/mock_replies.csv`](data/mock_replies.csv) has four scripted replies — a payment promised, a billing dispute, an extension request, and one deliberately ambiguous reply ("we're reviewing this internally") to see whether the classifier would force it into a category or correctly call it `unclear`. It called it `unclear`. A fifth invoice gets no reply at all, and is marked `no_response` by a plain rule — not an LLM guessing at an empty string, because there's nothing there to guess from.
- **Supervised evaluation, done by a person.** Every draft lands in the Streamlit review & approve panel with edit / approve / skip. Nothing is marked sent without that pass. That's the guarantee-safe-performance step, just sized for this scale.

## 03 · DEPLOY

Amigo frames deploy as integrating with the customer's existing EHR and workflows, not standing up new infrastructure. The equivalent choice here: `data/tracker.csv` as the system of record, the same file format an ops team is already using on day one, instead of a database nobody asked for.

Deploy is scoped honestly, not oversold: "send" is simulated and logged (`src/tracker.py`'s `mark_sent`), not wired to a live inbox. The dashboard (`app.py`) is the deploy surface — the aging table, the review panel, the KPI/chart row, and the tracker view all live there, matching [`dashboard_mockup.html`](dashboard_mockup.html).

## 04 · MONITOR

Amigo's own words: agents learn from every interaction, gains measured in real time, dashboards and proactive alerts.

- **Dashboards → the KPI row and bucket chart** in `app.py`: total outstanding, weighted DSO, overdue count, top-5-at-risk dollars, and a severity-colored bar chart by aging bucket — recomputed fresh on every run, no fabricated deltas.
- **Learns from every interaction → the reply-parsing loop.** A payer's reply doesn't just get logged, it gets classified by Groq and folded back into the tracker, changing that invoice's status from `sent` to `payment_promised` / `dispute` / `extension_requested` / `unclear`. Watched this happen in an end-to-end dry run: `INV-1002` went in as `sent`, came back out as `payment_promised` once its mock reply was parsed.
- **Continuously improve → the named roadmap**, not a vague "more AI later":
  - **Option A** — detect customers who consistently pay late and auto-adjust their starting cadence, instead of treating every account as a first offender.
  - **Option C** — a lightweight forecast of which currently-0-30 invoices are on track to cross into 31-60 before the next weekly sweep, so they can be flagged before they're actually overdue.
  - A proper multi-agent split (triage / drafting / compliance-tone-guardrail agents) instead of one script doing all three jobs — the version of this Amigo would actually build at scale.

---

## Core values, in the build itself

| Value | Where it actually shows up |
|---|---|
| **Patients Win, We Win** (read as: the relationship wins, Amigo wins) | Tone escalates gradually instead of a collections-style email on day one — the goal is recovering the invoice without burning a health-system relationship Amigo needs next quarter. |
| **High Standards, High Care** | The review & approve panel. Every draft gets a human pass — approve, edit, or skip — before it's ever marked sent. |
| **Thoughtful Urgency** | Scope cuts made on purpose: CSV over a database, simulated over live send, Options A/C named but not built. Fast on what's reversible, careful on what customers actually see. |
| **Intensely Measured** | The reply-parsing loop means a measured signal — an actual reply — changes the ledger. Not a metric that sits on a dashboard and gets admired. |

## Tech stack

Python, pandas, Groq API (`llama-3.3-70b-versatile`) for drafting and classification, Streamlit for the dashboard (KPI tiles, Altair bar chart, review/approve, replies, tracker view with CSV export), CSV as the system of record. Full reasoning for each choice in [suggestion.md](suggestion.md).

## Try it

```bash
git clone https://github.com/SK2837/Account-Receivable_-CoPilot.git
cd Account-Receivable_-CoPilot
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your own GROQ_API_KEY

python src/aging.py            # aging + risk scoring snapshot
python src/draft.py --all      # Groq drafts every overdue invoice
python src/parse_replies.py    # Phase 5 — classify mock payer replies
streamlit run app.py           # the dashboard itself
```
