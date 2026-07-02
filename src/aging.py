"""Ingest the mock invoice CSV and compute aging buckets + priority score.

Usage:
    python src/aging.py [--data data/mock_invoices.csv] [--as-of YYYY-MM-DD]
"""

import argparse
from datetime import date

import pandas as pd

BUCKETS = [
    (0, 30, "0-30"),
    (31, 60, "31-60"),
    (61, 90, "61-90"),
    (91, float("inf"), "90+"),
]


def bucket_for(days_overdue: int) -> str:
    for lo, hi, label in BUCKETS:
        if lo <= days_overdue <= hi:
            return label
    return "90+"


def load_invoices(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["invoice_date", "due_date"])
    return df


def compute_aging(df: pd.DataFrame, as_of: date) -> pd.DataFrame:
    df = df.copy()
    as_of_ts = pd.Timestamp(as_of)
    df["days_overdue"] = (as_of_ts - df["due_date"]).dt.days
    df = df[df["days_overdue"] > 0].copy()  # only invoices actually past due
    df["bucket"] = df["days_overdue"].apply(bucket_for)
    df["priority_score"] = df["days_overdue"] * df["amount_due"]
    df = df.sort_values("priority_score", ascending=False).reset_index(drop=True)
    return df


def summarize(df: pd.DataFrame) -> dict:
    total_outstanding = df["amount_due"].sum()
    dso = (df["days_overdue"] * df["amount_due"]).sum() / total_outstanding if total_outstanding else 0
    by_bucket = df.groupby("bucket")["amount_due"].sum().reindex(
        [label for _, _, label in BUCKETS], fill_value=0
    )
    top5 = df.head(5)
    return {
        "total_outstanding": total_outstanding,
        "dso": round(dso, 1),
        "overdue_count": len(df),
        "by_bucket": by_bucket,
        "top5_at_risk": top5["amount_due"].sum(),
        "top5": top5,
    }


def main():
    parser = argparse.ArgumentParser(description="AR aging + risk scoring")
    parser.add_argument("--data", default="data/mock_invoices.csv")
    parser.add_argument("--as-of", default=None, help="Override 'today' as YYYY-MM-DD")
    args = parser.parse_args()

    as_of = date.fromisoformat(args.as_of) if args.as_of else date.today()

    invoices = load_invoices(args.data)
    aged = compute_aging(invoices, as_of)
    stats = summarize(aged)

    print(f"\nAR aging snapshot as of {as_of.isoformat()}")
    print("=" * 60)
    print(f"Total outstanding:   ${stats['total_outstanding']:,.0f}")
    print(f"DSO (weighted):      {stats['dso']} days")
    print(f"Overdue invoices:    {stats['overdue_count']}")
    print(f"Top-5 at-risk $:     ${stats['top5_at_risk']:,.0f}")
    print("\nOutstanding $ by bucket")
    for label, amount in stats["by_bucket"].items():
        print(f"  {label:>6}: ${amount:,.0f}")

    print("\nPriority-sorted aging table")
    print("-" * 60)
    cols = ["invoice_id", "customer_name", "amount_due", "days_overdue", "bucket", "priority_score"]
    print(aged[cols].to_string(index=False))

    aged.to_csv("data/aging_snapshot.csv", index=False)
    print("\nSaved -> data/aging_snapshot.csv")


if __name__ == "__main__":
    main()
