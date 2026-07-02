"""Phase 5 — classify payer replies via Groq and fold them back into the tracker.

Simulates the second half of the loop: a payer replied to a follow-up
that was already sent. Classifies intent, extracts a short detail, and
upserts the tracker. Invoices that were "sent" but have no reply on file
are marked no_response — that's a rule (absence of a reply), not
something an LLM classifies from empty text.

Usage:
    python src/parse_replies.py
"""

import json
import os
from datetime import date

import pandas as pd
from dotenv import load_dotenv
from groq import Groq

from aging import compute_aging, load_invoices
from tracker import load_tracker, upsert

MODEL = "llama-3.3-70b-versatile"
REPLIES_PATH = "data/mock_replies.csv"
INVOICES_PATH = "data/mock_invoices.csv"

# The 5th "already sent, no reply" scenario for the no_response case.
NO_RESPONSE_INVOICE_ID = "INV-1005"

VALID_INTENTS = {"payment_promised", "dispute", "extension_requested", "unclear"}

SYSTEM_PROMPT = """You classify a healthcare customer's reply to an AR follow-up email. \
Read the reply and return ONLY a JSON object with two keys:
"intent": one of "payment_promised", "dispute", "extension_requested", or "unclear"
"detail": a short (<15 word) factual summary an ops person could scan in a table \
(e.g. a promised date, the dispute reason, the requested extension length). \
If the reply doesn't clearly fit one of the three named intents, use "unclear" rather \
than guessing. No other text, no markdown, just the JSON object."""


def seed_as_sent(invoice_id: str, invoices: pd.DataFrame, aged: pd.DataFrame, as_of: date) -> None:
    """Ensure an invoice already has a 'sent' tracker row before a reply can be parsed."""
    tracker = load_tracker()
    if not tracker.empty and invoice_id in tracker["invoice_id"].values:
        return
    row = aged[aged["invoice_id"] == invoice_id]
    if row.empty:
        return
    row = row.iloc[0]
    upsert(
        invoice_id,
        customer_name=row["customer_name"],
        contact_name=invoices.loc[invoices["invoice_id"] == invoice_id, "contact_name"].iloc[0],
        amount_due=row["amount_due"],
        bucket=row["bucket"],
        tier="firm_reminder",
        status="sent",
        last_action="Email logged (simulated send)",
        last_contact_date=as_of.isoformat(),
        notes="",
    )


def classify_reply(client: Groq, reply_text: str) -> dict:
    response = client.chat.completions.create(
        model=MODEL,
        temperature=0.1,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": reply_text},
        ],
    )
    raw = response.choices[0].message.content
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return {"intent": "unclear", "detail": "Could not parse model output"}
    if parsed.get("intent") not in VALID_INTENTS:
        parsed["intent"] = "unclear"
    return parsed


def main():
    load_dotenv()
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise SystemExit("GROQ_API_KEY not set. Copy .env.example to .env and fill it in.")
    client = Groq(api_key=api_key)

    as_of = date.today()
    invoices = load_invoices(INVOICES_PATH)
    aged = compute_aging(invoices, as_of)
    replies = pd.read_csv(REPLIES_PATH)

    reply_invoice_ids = set(replies["invoice_id"]) | {NO_RESPONSE_INVOICE_ID}
    for invoice_id in reply_invoice_ids:
        seed_as_sent(invoice_id, invoices, aged, as_of)

    for _, row in replies.iterrows():
        result = classify_reply(client, row["reply_text"])
        upsert(
            row["invoice_id"],
            status=result["intent"],
            last_action="Reply parsed & logged",
            last_contact_date=as_of.isoformat(),
            notes=result["detail"],
        )
        print(f"{row['invoice_id']}: {result['intent']} — {result['detail']}")

    upsert(
        NO_RESPONSE_INVOICE_ID,
        status="no_response",
        last_action="No reply since last send",
        last_contact_date=as_of.isoformat(),
        notes="",
    )
    print(f"{NO_RESPONSE_INVOICE_ID}: no_response — no reply on file since last send")

    print("\nTracker updated -> data/tracker.csv")


if __name__ == "__main__":
    main()
