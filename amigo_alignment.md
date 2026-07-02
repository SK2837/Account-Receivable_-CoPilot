# Mapping the AR Collections Copilot to Amigo's own methodology

Amigo builds every agent through a 4-stage pipeline, laid out on [amigo.ai/platform](https://www.amigo.ai/platform) as **01 DEFINE → 02 TRAIN → 03 DEPLOY → 04 MONITOR**. This project already follows that shape — it just hadn't been named that way. Using Amigo's own framing to talk about the build (in the writeup and video) is the point of this doc: it's the same language they use to talk about their own agents.

## Lifecycle mapping

### 01 DEFINE
Amigo's own words: *"architect the core components of your agent's 'brain': how it thinks, behaves, and navigates patient interactions"* — Core Persona, Dynamic Behaviors, Actions, Context Graph, Memory System.

The AR Collections Copilot's brain, using those same five components:
- **Core Persona** — a relationship-preserving collections voice. This isn't a generic dunning bot; the customer on the other end is a health-system finance contact Amigo also has to work with next quarter.
- **Dynamic Behaviors** — tone escalates by aging tier (friendly nudge → firm reminder → final notice), not a flat template blasted at every overdue account.
- **Actions** — draft follow-up, classify a reply, update the ledger, generate the weekly summary.
- **Context Graph** — invoice + customer + contact + prior-contact history, joined per row before anything gets drafted.
- **Memory System** — the tracker CSV. Every cycle reads what happened last cycle before deciding what to do this cycle.

### 02 TRAIN
Amigo's own words: *"stress-test your agent against millions of scenarios... We guarantee safe performance before ever seeing a real patient"* — Virtual Patients, Simulated Conversations, Supervised Evaluations.

Same shape, ops scale instead of clinical scale:
- **Understand it by hand first** — before writing a line of automation, manually triaging 8-10 invoices and drafting one follow-up by hand (Day 1 of `plan.md`) is what "seeing what real usage looks like" means at this scope.
- **Virtual Patients → mock payer replies** — five scripted reply scenarios (payment promised, dispute, extension request, no response, one deliberately ambiguous one) stand in for the range of real replies the classifier needs to handle correctly before it touches a real inbox.
- **Supervised Evaluations → the human-review CLI gate** — nothing is marked "sent" without a human approve/edit pass. This is the guarantee-safe-performance step, just done by a person instead of an eval harness, because the volume here doesn't need more than that.

### 03 DEPLOY
Amigo's own words: *"seamless integration with your EHR and existing workflows"*.

The equivalent here is integrating with the existing system of record — the CSV/Sheet an ops team already uses — rather than standing up new infrastructure. Deploy is scoped honestly: the "send" step is simulated and logged, not live-wired to a real inbox. That's said outright in the writeup rather than implied, the same way Amigo would never claim a launch does more than it does.

### 04 MONITOR
Amigo's own words: *"Your agents learn from every patient interaction, with gains measured in real time... advanced dashboards, interaction logs, and proactive alerts."*

- **Dashboards → the weekly AR summary** — total outstanding, a DSO-style metric, top-5 at-risk accounts. The artifact a Chief of Staff would actually pull up.
- **Learns from every interaction → the Phase 5 response-parsing loop** — a payer reply isn't just logged, it's classified and folded back into the ledger, so the system's state changes because a real interaction happened, not just because a cron job ran.
- **Continuously improve → the explicit roadmap** — Option A (detect chronically-late payers, auto-adjust their cadence) and Option C (forecast which invoices are about to cross into the next aging bucket) are the named next steps, scoped out of this weekend on purpose, not forgotten.

## Core values mapping

| Value | Where it shows up in this build |
|---|---|
| **Patients Win, We Win** (read as: the relationship wins, Amigo wins) | Tone escalates gradually instead of firing a collections-style email on day one — the goal is recovering the invoice *without* damaging a health-system relationship Amigo needs next quarter. |
| **High Standards, High Care** | The human-in-the-loop review gate: every draft gets approved or edited by a person before it's marked sent. Automation drafts; a human still decides. |
| **Thoughtful Urgency** | The scope cuts made on purpose, not by accident: CSV instead of a database, simulated instead of live send, Options A/C deferred to roadmap. Fast on what's reversible (a script, a CSV schema), careful on what isn't (what actually goes out under Amigo's name). |
| **Intensely Measured** | The priority score and weekly summary aren't just reporting for its own sake — the Phase 5 loop means a measured signal (a payer's reply) actually triggers a ledger update, not a number that sits on a dashboard nobody acts on. |

## How to use this

Structure the final writeup and the video script under the same four headers — DEFINE, TRAIN, DEPLOY, MONITOR — instead of a generic "problem / architecture / tools" outline. It's a small framing choice that shows the project was built the way Amigo builds, not just built to solve the assignment.
