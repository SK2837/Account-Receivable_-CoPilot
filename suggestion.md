# Amigo Fast Track — AR Prototype: Idea Review & Recommendation

## Is your idea okay?

Directionally, yes. "Someone checks a spreadsheet, figures out what's overdue, writes follow-up emails one by one, updates a tracker, repeats daily" is a real, painful, entirely-killable manual workflow — that's exactly what the prompt is asking for.

The gap: as stated, it's the *generic* version of this pitch. Every applicant who reads "Accounts Receivable" is going to land on "chase overdue invoices with AI emails." To stand out you need one twist that only someone who's actually thought about *Amigo* would add. That twist is the point of the recommendation below.

## The twist: whose AR is this?

The Fast Track prompt says "a **generic AR process"** — but the JD buckets AR under internal ops (AP/AR, People Ops, compliance) reporting to the Chief of Staff, not under Amigo's clinical/patient product. Amigo is a B2B healthcare AI vendor — its own receivables are invoices to **hospital systems and health-system customers**, not insurance claims or patient balances. Those are also live customer relationships, not delinquent debtors, so the follow-up tone matters a lot more than in typical collections.

Building an insurance-claims or patient-billing bot is the "textbook healthcare RCM" answer — solid, but it solves a problem Amigo itself doesn't have. Building a **B2B collections copilot with healthcare-flavored sample data** shows you understood who Amigo actually bills.

One more thing worth stealing from the JD directly: *"Do the work by hand first so you actually understand it, then build the system."* Almost nobody submitting this Fast Track will bother to actually do a manual pass before automating. Doing it — and saying so in the video/writeup — is a cheap, high-leverage differentiator.

## Ranked ideas

### #1 — AR Collections Copilot (Recommended)

Mock B2B invoice data (health-system customers owing Amigo for contracted AI services) → aging/risk scoring → Groq-drafted, tone-escalating follow-ups → human-in-the-loop review before "send" → tracker update → weekly aging summary.

**Why it wins:** matches "generic AR" literally, matches Amigo's actual business model, buildable solo in a weekend in pure Python + Groq API, demos cleanly in a short video, and leaves an obvious "here's what I'd build next" story.

### #2 — Claims / patient-pay variant

Same engine, re-skinned for insurance denial codes or patient statements. More recognizable as "healthcare RCM," but it's not Amigo's own AR problem. Worth one sentence in the writeup as "this generalizes to claims AR too" — not worth building as the primary.

### #3 — Multi-agent orchestrated version

Separate Triage / Drafting / Compliance-tone-guardrail agents. This is the strongest signal of "how Amigo actually builds" (multi-agent, guardrails) — but too much scope for a weekend. Put it in the writeup as the v2 roadmap instead of building it; describing it well gets you most of the credit without the build risk.

### #4 — Full web dashboard

A Streamlit/Next.js "AR command center" with a live approve/send UI. Highest demo polish, lowest time-efficiency. Only worth a thin Streamlit layer on top of #1 if the core pipeline finishes early on Day 2 — don't start here.

## Building #1 in a weekend

**Mock data schema (CSV):**
```
invoice_id, customer_name, contact_name, contact_email, amount_due, invoice_date, due_date, days_overdue, prior_contacts
```

**Day 1**
- Manually triage 5-10 invoices by hand first: bucket by age, decide who to follow up with and how, draft one email yourself. Note what's tedious/error-prone — this becomes the opening beat of the writeup and video.
- Build ingestion + aging/risk scoring (pandas): bucket into 0-30/31-60/61-90/90+ days, compute a priority score (days overdue × $ amount).

**Day 2**
- Groq API drafting step with three escalation tiers (friendly nudge → firm reminder → final notice), calibrated for a customer relationship, not a delinquent debtor.
- Human-in-the-loop review/approve gate before anything is marked "sent" (simulated send is fine — log it, don't imply live wiring you don't have).
- Tracker update (CSV or Google Sheet) + a one-page AR summary (total outstanding, a DSO-style metric, top-5 at-risk accounts) — the artifact a Chief of Staff would actually want weekly.
- Polish, record video.

**Video outline (60-90 sec):** manual pain (5-10s) → run the system live → show generated emails + updated aging report → close with "what I'd build next" (multi-agent, live send, Slack/CRM integration).

**Writeup structure:** structured under Amigo's own DEFINE → TRAIN → DEPLOY → MONITOR pipeline (see [amigo_alignment.md](amigo_alignment.md) for the full component-by-component mapping and core-values tie-ins) instead of a generic problem/architecture/tools outline.

## Architecture diagram

Core pipeline plus the recommended Phase 5 addition (Option B — response parsing), which closes the loop back into the tracker instead of only pushing emails out. Options A and C are shown as future extensions, not part of the weekend build.

```mermaid
flowchart TD
    A["Mock invoice data (CSV)<br/>customer, amount, due date, contact, prior_contacts"] --> B["Ingestion & aging<br/>src/aging.py — pandas, bucket by days overdue"]
    B --> C["Risk scoring<br/>priority = days_overdue x amount_due"]

    subgraph UI["Streamlit dashboard (app.py)"]
        T1["Aging table<br/>priority sorted, severity badges"]
        T2["Review & approve panel<br/>edit draft, approve / skip"]
        T3["KPI tiles + bucket chart<br/>total outstanding, DSO, top-5 at risk"]
        T4["Replies + tracker table<br/>classified intents, full ledger, CSV export"]
    end

    C --> T1
    C --> T3
    T1 --> D["Groq API: draft follow-up<br/>src/draft.py — tone tier by bucket + payer history"]
    D --> T2
    T2 -->|approved or edited| F["Simulated send<br/>logged, not live-wired"]
    F --> G["Tracker update<br/>src/tracker.py — data/tracker.csv, system of record"]
    T2 -.->|skip| S["Stays in review queue<br/>no tracker write"]
    G --> T4

    I["Payer reply email<br/>data/mock_replies.csv"] --> J["Groq API: classify intent<br/>src/parse_replies.py — promised / dispute / extension / unclear"]
    J --> G
    N["No reply on file<br/>rule, not an LLM guess"] --> G

    G -.feeds next cycle.-> B

    G -.stretch / roadmap.-> K["Option A: late-payer pattern detection<br/>auto-adjust cadence"]
    T3 -.stretch / roadmap.-> L["Option C: aging forecast<br/>predict bucket crossings"]
```

**Reading it:** invoices flow left-to-right through scoring and drafting, everything the person actually sees and touches lives inside the Streamlit dashboard box (the aging table, the review/approve panel, the KPI/chart panel, the replies + tracker view), nothing goes out without a human approving or editing it in that panel — skipping a draft leaves it in the queue and never touches the tracker, only an approved send does. Any payer reply is classified by Groq and folded back into that same tracker; an invoice that was sent but never got a reply is marked `no_response` by a plain rule, not a model guessing at an empty string. The ledger stays current whether the update came from an outbound email or an inbound reply. The two dotted boxes are the ideas that got cut for scope, kept visible so the video/writeup can point at them as "here's what's next."

## Tech stack

Kept deliberately lean for a weekend build — no framework you'd need to learn, nothing that needs infra to run.

| Layer | Tool | Why |
|---|---|---|
| Language | Python | Fastest path from script to working demo; matches the weekend time budget. |
| Data wrangling | pandas | Ingest the mock invoice CSV, compute aging buckets and the priority score. |
| Drafting + classification | Groq API (`groq` Python SDK, e.g. Llama 3.3 70B) | Writes the tone-tiered follow-ups and, for the Phase 5 addition, classifies payer reply intent — Groq's inference speed keeps the batch-drafting step fast even over 15-20 invoices. |
| UI / dashboard | Streamlit | Aging table, review & approve panel, metrics/charts, and replies tab in one visual, navigable app instead of terminal output — promoted from stretch idea #4 to the core UI layer, see [dashboard_mockup.html](dashboard_mockup.html) for what it looks like. |
| System of record / tracker | CSV, or Google Sheets via `gspread` if you want a "live sheet" demo moment | Mirrors what a real ops team already uses on day one — no database needed. |
| Human review gate | The Streamlit review & approve panel | Keeps a human approving/editing before anything is marked "sent" — the same gate, now visual instead of a CLI prompt. |
| Send step | Logged as simulated (optionally real via SMTP/Gmail API if you want a live send moment in the video) | Avoids implying production wiring you don't have; call this out explicitly in the writeup. |
| Diagram | Mermaid (in this file) | Renders natively on GitHub/VS Code, no extra tooling. |
| Video | Loom or QuickTime screen recording | Just needs to show the run, not be produced. |

**Stretch only, not core:** a multi-agent orchestration framework on top of the Groq API (e.g. LangGraph/CrewAI, idea #3) and Plotly for richer interactive charts inside Streamlit — both mentioned in the writeup as "what's next," not built this weekend.

## Non-goals

- No real EHR/billing system integration or live email send needed — mock data plus a clearly labeled "simulated send" is expected and appropriate for a weekend take-home. Say this explicitly rather than implying it's production-wired.
