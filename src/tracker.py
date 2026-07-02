"""The CSV tracker — Amigo AR's system of record.

Every approved send and every classified reply lands here, keyed by
invoice_id. This is the file the aging/summary/replies views all read
from once an invoice has entered the pipeline.
"""

from datetime import date

import pandas as pd

TRACKER_PATH = "data/tracker.csv"

COLUMNS = [
    "invoice_id",
    "customer_name",
    "contact_name",
    "amount_due",
    "bucket",
    "tier",
    "status",
    "last_action",
    "last_contact_date",
    "notes",
]


def load_tracker() -> pd.DataFrame:
    try:
        # keep_default_na=False: an all-blank "notes" column would otherwise be
        # read back as NaN/float64, which then rejects string writes on upsert.
        return pd.read_csv(TRACKER_PATH, keep_default_na=False)
    except FileNotFoundError:
        return pd.DataFrame(columns=COLUMNS)


def save_tracker(df: pd.DataFrame) -> None:
    df.to_csv(TRACKER_PATH, index=False)


def upsert(invoice_id: str, **fields) -> pd.DataFrame:
    """Insert or update a tracker row for an invoice, then persist it."""
    df = load_tracker()
    fields["invoice_id"] = invoice_id
    if invoice_id in df["invoice_id"].values:
        for key, value in fields.items():
            df.loc[df["invoice_id"] == invoice_id, key] = value
    else:
        df = pd.concat([df, pd.DataFrame([fields])], ignore_index=True)
    df = df.reindex(columns=COLUMNS)
    save_tracker(df)
    return df


def mark_sent(row: pd.Series, as_of: date | None = None) -> pd.DataFrame:
    """Log a simulated send for an approved draft."""
    as_of = as_of or date.today()
    return upsert(
        row["invoice_id"],
        customer_name=row["customer_name"],
        contact_name=row.get("contact_name", ""),
        amount_due=row["amount_due"],
        bucket=row["bucket"],
        tier=row["tier"],
        status="sent",
        last_action="Email logged (simulated send)",
        last_contact_date=as_of.isoformat(),
        notes="",
    )
