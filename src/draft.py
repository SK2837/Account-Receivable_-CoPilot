"""Draft tone-escalating follow-up emails for overdue invoices via Groq.

Usage:
    python src/draft.py --limit 3        # test on a few rows, print only
    python src/draft.py --all            # draft every overdue invoice,
                                          # write data/review_queue.csv
"""

import argparse
import os

import pandas as pd
from dotenv import load_dotenv
from groq import Groq

from aging import compute_aging, load_invoices

MODEL = "llama-3.3-70b-versatile"

TIER_BY_BUCKET = {
    "0-30": "nudge",
    "31-60": "firm_reminder",
    "61-90": "firm_reminder",
    "90+": "final_notice",
}

TONE_GUIDANCE = {
    "nudge": (
        "Friendly, low-pressure check-in. Assume this is just an oversight. "
        "One short paragraph. No urgency language."
    ),
    "firm_reminder": (
        "Firm and direct, but still warm. Name the invoice and days overdue plainly. "
        "Ask for a specific payment date or a call to unblock whatever is holding it up."
    ),
    "final_notice": (
        "Serious and direct, but still relationship-preserving — this is a live customer, "
        "not a delinquent debtor. Ask explicitly for a payment commitment this week, or an "
        "escalation contact if something is blocking it. No threats, no legal language."
    ),
}

SYSTEM_PROMPT = """You are the AR Collections Copilot for Amigo, a healthcare AI vendor. \
You draft follow-up emails to finance/AP contacts at hospital and health-system customers \
who owe Amigo money on a contracted invoice. These are live, ongoing customer relationships \
Amigo needs next quarter too — the goal is to recover the invoice without damaging the \
relationship. Never use collections-agency language (no threats, no legal escalation, no \
guilt-tripping). Write ONE email: a greeting, 2-4 sentences, a clear ask, and a sign-off as \
"Amigo Billing". No subject line, no placeholders, no markdown."""


def tier_for_bucket(bucket: str) -> str:
    return TIER_BY_BUCKET.get(bucket, "firm_reminder")


def build_user_prompt(row: pd.Series, tier: str) -> str:
    return (
        f"Customer: {row['customer_name']}\n"
        f"Contact: {row['contact_name']}\n"
        f"Invoice: {row['invoice_id']}\n"
        f"Amount due: ${row['amount_due']:,.0f}\n"
        f"Days overdue: {row['days_overdue']}\n"
        f"Prior follow-ups sent: {row['prior_contacts']}\n\n"
        f"Tone for this email: {tier}. {TONE_GUIDANCE[tier]}"
    )


def draft_followup(client: Groq, row: pd.Series) -> str:
    tier = tier_for_bucket(row["bucket"])
    response = client.chat.completions.create(
        model=MODEL,
        temperature=0.4,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(row, tier)},
        ],
    )
    return response.choices[0].message.content.strip()


def main():
    parser = argparse.ArgumentParser(description="Draft AR follow-up emails via Groq")
    parser.add_argument("--data", default="data/mock_invoices.csv")
    parser.add_argument("--limit", type=int, default=3, help="Draft only the top N rows (test mode)")
    parser.add_argument("--all", action="store_true", help="Draft every overdue invoice and write the review queue")
    args = parser.parse_args()

    load_dotenv()
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise SystemExit("GROQ_API_KEY not set. Copy .env.example to .env and fill it in.")
    client = Groq(api_key=api_key)

    from datetime import date

    invoices = load_invoices(args.data)
    aged = compute_aging(invoices, date.today())

    rows = aged if args.all else aged.head(args.limit)

    drafts = []
    for _, row in rows.iterrows():
        tier = tier_for_bucket(row["bucket"])
        draft_text = draft_followup(client, row)
        drafts.append({
            "invoice_id": row["invoice_id"],
            "customer_name": row["customer_name"],
            "contact_name": row["contact_name"],
            "amount_due": row["amount_due"],
            "days_overdue": row["days_overdue"],
            "bucket": row["bucket"],
            "tier": tier,
            "draft_text": draft_text,
            "status": "pending_review",
        })
        print(f"\n{'=' * 60}\n{row['customer_name']} — {row['invoice_id']} ({tier})\n{'-' * 60}")
        print(draft_text)

    if args.all:
        out = pd.DataFrame(drafts)
        out.to_csv("data/review_queue.csv", index=False)
        print(f"\nSaved {len(out)} drafts -> data/review_queue.csv")


if __name__ == "__main__":
    main()
