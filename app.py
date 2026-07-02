"""AR Collections Copilot — Streamlit dashboard shell.

Day 1 scope: aging table + review & approve panel.
Metrics/charts and the replies tab are built out on Day 2.

Run with: streamlit run app.py
"""

from datetime import date

import pandas as pd
import streamlit as st

from src.aging import compute_aging, load_invoices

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
st.caption("Static-data prototype — Day 1 shell: aging table + review & approve panel.")

aged = get_aging_snapshot()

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
        use_container_width=True,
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
                        st.rerun()
                    if b2.button("Save edit", key=f"save_{idx}"):
                        queue.loc[idx, "draft_text"] = edited_text
                        save_review_queue(queue)
                        st.rerun()
                    if b3.button("Skip", key=f"skip_{idx}"):
                        queue.loc[idx, "status"] = "skipped"
                        save_review_queue(queue)
                        st.rerun()

st.caption("Metrics, charts, the tracker view, and the replies tab land on Day 2.")
