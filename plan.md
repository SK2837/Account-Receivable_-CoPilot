# AR Collections Copilot — Weekend Build Plan

Locked decisions going into this build (see [suggestion.md](suggestion.md) for the full reasoning):
- **Idea:** #1 — AR Collections Copilot, B2B framing (health-system customers owing Amigo, not insurance claims or patient balances)
- **Phase 5 addition:** Option B — response parsing (Groq classifies payer replies and updates the ledger)
- **Tech stack:** Python + pandas + Groq API (`groq` SDK), **CSV as the tracker/system of record** (no database), **Streamlit as the UI layer** (aging table, review & approve panel, metrics/charts, replies tab — see [dashboard_mockup.html](dashboard_mockup.html) for what it looks like), simulated/logged send, Mermaid diagram, Loom/QuickTime for the video
- **Timebox:** one weekend (~14-16 focused hours across two days — bumped from ~12-13 to account for the Streamlit UI layer)

---

## Day 1 — Manual pass, data, and the outbound pipeline (~6.5-7 hrs)

### Morning: understand it by hand, then set up (~2.5 hrs)
- [ ] **(30 min) Do it manually first.** Pick 8-10 fake invoices, triage by age/amount by hand, decide who to follow up with and how, draft one follow-up email yourself. Write down what's tedious/error-prone — this is the opening beat of the video and writeup.
- [ ] **(30 min) Design the mock data.** CSV schema: `invoice_id, customer_name, contact_name, contact_email, amount_due, invoice_date, due_date, days_overdue, prior_contacts`. Populate 15-20 rows of health-system customers with varied ages/amounts.
- [ ] **(45 min) Project setup.** `git init`, folder structure, venv, install `pandas` + `groq`, `.env` for `GROQ_API_KEY`, `.gitignore`.
- [ ] **(45 min) Ingestion + aging logic.** Load CSV with pandas, compute `days_overdue`, bucket into 0-30 / 31-60 / 61-90 / 90+, compute `priority_score = days_overdue * amount_due`, sort descending.

### Afternoon: Groq drafting + review gate (~4.25 hrs)
- [ ] **(1 hr) Drafting prompt.** Write the tone-escalation prompt template (tier 1 friendly nudge → tier 2 firm reminder → tier 3 final notice, calibrated for a live customer relationship, not a delinquent debtor). Test on 2-3 rows.
- [ ] **(45 min) Batch generation.** Loop over all overdue invoices, generate drafts, write to a review file with `status = pending_review`.
- [ ] **(2 hr) Streamlit dashboard shell.** Aging table (priority sorted, severity-badged by bucket) + the review & approve panel (show each draft, edit textbox, approve/skip buttons, persist the decision) — see [dashboard_mockup.html](dashboard_mockup.html) for the target look.
- [ ] **(30 min) Wrap up.** Commit, jot down what's left for Day 2.

**End of Day 1 checkpoint:** you can run one command and get a stack of reviewed, tone-appropriate follow-up drafts from a raw invoice CSV.

---

## Day 2 — Close the loop, Phase 5, polish, video (~6.5-7 hrs)

### Morning: finish the core loop + Phase 5 (~4.25 hrs)
- [ ] **(45 min) Simulated send + tracker update.** Mark approved drafts as sent (logged, not live-wired), append to the CSV tracker with timestamp.
- [ ] **(1 hr) Metrics + charts panel.** KPI stat tiles (total outstanding, DSO, overdue count, top-5 at-risk $) and the $-by-aging-bucket bar chart in Streamlit, matching [dashboard_mockup.html](dashboard_mockup.html).
- [ ] **(1.5 hr) Phase 5 — response parsing (Option B).** Write 4-5 mock payer reply emails (payment promised, dispute, extension request, no response, one ambiguous one). Groq classifies intent + extracts key facts (e.g. promised date), updates the ledger's status/notes column, and shows the classified replies in the Streamlit replies tab. Re-run the summary to show it reflects the new state.
- [ ] **(1 hr) End-to-end dry run.** Run the full pipeline start to finish on the whole mock dataset, fix whatever breaks.

### Afternoon: polish + deliverables (~2.5-3 hrs)
- [ ] **(45 min) Polish.** Clean console/table output, confirm the Mermaid diagram in suggestion.md still matches what the code actually does, write a short README with setup steps.
- [ ] **(45 min) Record video (60-90 sec).** Beats: manual pain (5-10s) → run the pipeline live → show generated emails + updated tracker + summary → show a reply getting parsed → close with the roadmap line (Options A/C, multi-agent v2).
- [ ] **(45 min) Write the final writeup.** Structure it under Amigo's own DEFINE → TRAIN → DEPLOY → MONITOR headers instead of a generic problem/architecture/tools outline — see [amigo_alignment.md](amigo_alignment.md) for the full mapping and the core-values tie-ins to fold in under each section.
- [ ] **(30 min) Buffer.** Final review, push to GitHub, gather links for submission.

**End of Day 2 checkpoint:** working end-to-end demo, video recorded, writeup done, repo pushed.

---

## Explicitly out of scope this weekend
- Live email sending (SMTP/Gmail API) — simulated/logged only, call this out in the writeup
- Option A (late-payer pattern detection) and Option C (aging forecast) — mentioned as roadmap, not built
- Multi-agent orchestration (idea #3) and Plotly-based charts — mentioned as "what's next," not built
- Any database — CSV is the tracker by design, see [suggestion.md](suggestion.md) for why that's the right call for this role/timebox
