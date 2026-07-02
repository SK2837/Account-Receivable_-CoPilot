"""AR Collections Copilot — Streamlit dashboard shell.

Aging table, KPI/chart panel, review & approve panel. The replies tab
lands with Phase 5.

Run with: streamlit run app.py
"""

from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

from src.aging import compute_aging, load_invoices, summarize
from src.tracker import load_tracker, mark_sent

STATUS_BADGE = {
    "payment_promised": ("green", "Payment promised"),
    "dispute": ("red", "Dispute"),
    "extension_requested": ("orange", "Extension requested"),
    "unclear": ("gray", "Unclear"),
    "no_response": ("gray", "No response"),
    "sent": ("blue", "Sent — awaiting reply"),
}

st.set_page_config(page_title="AR Collections Copilot", page_icon="\U0001F4CA", layout="wide")

DATA_PATH = "data/mock_invoices.csv"
REVIEW_QUEUE_PATH = "data/review_queue.csv"

BUCKET_ORDER = ["0-30", "31-60", "61-90", "90+"]
BUCKET_LABEL = {
    "0-30": "\U0001F7E2 0-30",
    "31-60": "\U0001F7E1 31-60",
    "61-90": "\U0001F7E0 61-90",
    "90+": "\U0001F534 90+",
}
BUCKET_COLOR = {
    "0-30": "#0ca30c",
    "31-60": "#fab219",
    "61-90": "#ec835a",
    "90+": "#d03b3b",
}


@st.cache_data
def get_aging_snapshot():
    invoices = load_invoices(DATA_PATH)
    return compute_aging(invoices, date.today())


def load_review_queue():
    try:
        return pd.read_csv(REVIEW_QUEUE_PATH)
    except FileNotFoundError:
        return None


def save_review_queue(df: pd.DataFrame):
    df.to_csv(REVIEW_QUEUE_PATH, index=False)


st.title("AR Collections Copilot")
st.caption("Static-data prototype, recomputed fresh on every run — no fabricated deltas.")

aged = get_aging_snapshot()
stats = summarize(aged)

kpi = st.columns(4)
kpi[0].metric("Total outstanding", f"${stats['total_outstanding']:,.0f}")
kpi[1].metric("DSO (weighted, days)", f"{stats['dso']}")
kpi[2].metric("Overdue invoices", f"{stats['overdue_count']}")
kpi[3].metric("Top-5 at-risk $", f"${stats['top5_at_risk']:,.0f}")

st.divider()

col_left, col_right = st.columns([1.15, 0.85], gap="large")

with col_left:
    st.subheader("Aging table")
    st.caption("Priority sorted — days overdue × amount due")

    display_df = aged[["customer_name", "bucket", "amount_due", "days_overdue", "priority_score"]].copy()
    display_df["bucket"] = display_df["bucket"].map(BUCKET_LABEL)
    display_df = display_df.rename(columns={
        "customer_name": "Customer",
        "bucket": "Bucket",
        "amount_due": "Amount due",
        "days_overdue": "Days overdue",
        "priority_score": "Priority",
    })
    st.dataframe(
        display_df,
        width='stretch',
        hide_index=True,
        column_config={
            "Amount due": st.column_config.NumberColumn(format="$%,.0f"),
            "Priority": st.column_config.NumberColumn(format="%,.0f"),
        },
    )
    st.download_button(
        "⬇ Export pending AR (.csv)",
        data=aged.to_csv(index=False),
        file_name="pending_ar.csv",
        mime="text/csv",
    )

    st.subheader("Outstanding $ by aging bucket")
    bucket_totals = stats["by_bucket"].reset_index()
    bucket_totals.columns = ["bucket", "amount_due"]

    bar = (
        alt.Chart(bucket_totals)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, size=48)
        .encode(
            x=alt.X("bucket:N", sort=BUCKET_ORDER, title=None),
            y=alt.Y("amount_due:Q", title="Amount due ($)"),
            color=alt.Color(
                "bucket:N",
                scale=alt.Scale(domain=BUCKET_ORDER, range=[BUCKET_COLOR[b] for b in BUCKET_ORDER]),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("bucket:N", title="Bucket"),
                alt.Tooltip("amount_due:Q", title="Amount due", format="$,.0f"),
            ],
        )
        .properties(height=220)
    )
    st.altair_chart(bar, width='stretch')

with col_right:
    st.subheader("Review & approve")
    st.caption("Nothing sends without a pass here — High Standards, High Care")

    queue = load_review_queue()

    if queue is None:
        st.info(
            "No drafts yet. Set `GROQ_API_KEY` in `.env`, then run:\n\n"
            "`python src/draft.py --all`\n\nto generate the review queue."
        )
    else:
        pending = queue[queue["status"] == "pending_review"]
        if pending.empty:
            st.success("Review queue is empty — every draft has been approved or skipped.")
        else:
            for idx, row in pending.iterrows():
                with st.container(border=True):
                    top = st.columns([3, 1])
                    top[0].markdown(f"**{row['customer_name']}** · {row['days_overdue']} days overdue · `{row['tier']}`")
                    top[1].markdown(f"**${row['amount_due']:,.0f}**")

                    edited_text = st.text_area(
                        "Draft",
                        value=row["draft_text"],
                        key=f"draft_{idx}",
                        height=150,
                        label_visibility="collapsed",
                    )

                    b1, b2, b3 = st.columns(3)
                    if b1.button("Approve & send", key=f"approve_{idx}", type="primary"):
                        queue.loc[idx, "status"] = "approved"
                        queue.loc[idx, "draft_text"] = edited_text
                        save_review_queue(queue)
                        mark_sent(queue.loc[idx])
                        st.rerun()
                    if b2.button("Save edit", key=f"save_{idx}"):
                        queue.loc[idx, "draft_text"] = edited_text
                        save_review_queue(queue)
                        st.rerun()
                    if b3.button("Skip", key=f"skip_{idx}"):
                        queue.loc[idx, "status"] = "skipped"
                        save_review_queue(queue)
                        st.rerun()

    st.subheader("Replies")
    st.caption("Classified by Groq, folded back into the tracker")

    tracker = load_tracker()
    replied = tracker[tracker["status"].isin(["payment_promised", "dispute", "extension_requested", "unclear", "no_response"])]

    if replied.empty:
        st.caption("No replies parsed yet. Run `python src/parse_replies.py` to classify the mock replies.")
    else:
        for _, row in replied.iterrows():
            color, label = STATUS_BADGE.get(row["status"], ("gray", row["status"]))
            r1, r2 = st.columns([3, 1])
            note = row["notes"] if row["notes"] else "No reply on file"
            r1.markdown(f"**{row['customer_name']}** — {note}")
            r2.badge(label, color=color)

st.divider()
st.subheader("Tracker — system of record")
st.caption("The CSV every cycle reads before deciding what to do next. Every send, reply, and status change lands here.")

tracker = load_tracker()
if tracker.empty:
    st.caption("Tracker is empty — approve a draft or run `python src/parse_replies.py` to populate it.")
else:
    st.dataframe(tracker, width='stretch', hide_index=True)
    st.download_button(
        "⬇ Download tracker.csv",
        data=tracker.to_csv(index=False),
        file_name="tracker.csv",
        mime="text/csv",
    )
