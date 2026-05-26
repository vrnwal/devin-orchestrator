import os
import pandas as pd
import streamlit as st
from sqlmodel import Session, create_engine, select
from dotenv import load_dotenv

load_dotenv()

DB_PATH = os.environ.get("DATABASE_URL", "sqlite:////data/orchestrator.db")

st.set_page_config(page_title="Devin Orchestrator", layout="wide")
st.title("Devin Orchestrator Dashboard")

if st.button("Refresh"):
    st.rerun()

try:
    engine = create_engine(DB_PATH, echo=False)
    with Session(engine) as db:
        from sqlmodel import text
        rows = db.exec(text(
            "SELECT id, issue_number, issue_title, repo, status, started_at, "
            "completed_at, pr_url FROM session ORDER BY started_at DESC"
        )).all()
except Exception as e:
    st.error(f"Could not connect to database: {e}")
    st.stop()

if not rows:
    st.info("No sessions yet. Trigger a webhook to get started.")
    st.stop()

df = pd.DataFrame(rows, columns=[
    "id", "issue_number", "issue_title", "repo", "status",
    "started_at", "completed_at", "pr_url"
])
df["started_at"] = pd.to_datetime(df["started_at"])
df["completed_at"] = pd.to_datetime(df["completed_at"])

# --- Metrics ---
total = len(df)
active = (df["status"] == "running").sum()
completed = (df["status"] != "running").sum()
with_pr = df["pr_url"].notna().sum()
success_rate = (with_pr / total * 100) if total else 0

df["seconds_to_pr"] = (df["completed_at"] - df["started_at"]).dt.total_seconds()
median_ttp = df.loc[df["pr_url"].notna(), "seconds_to_pr"].median()
median_ttp_str = f"{median_ttp / 60:.1f} min" if not pd.isna(median_ttp) else "—"

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Sessions", total)
col2.metric("Active", active)
col3.metric("Completed", completed)
col4.metric("Success Rate", f"{success_rate:.0f}%")

st.metric("Median Time-to-PR", median_ttp_str)

st.divider()

# --- Table ---
st.subheader("Recent Sessions")

display = df[["id", "issue_number", "issue_title", "status", "started_at", "pr_url"]].copy()
display["devin_url"] = display["id"].apply(
    lambda sid: f"https://app.devin.ai/sessions/{sid}"
)

st.dataframe(
    display,
    use_container_width=True,
    column_config={
        "id": st.column_config.TextColumn("Session ID", width="medium"),
        "issue_number": st.column_config.NumberColumn("Issue #", width="small"),
        "issue_title": st.column_config.TextColumn("Title", width="large"),
        "status": st.column_config.TextColumn("Status", width="small"),
        "started_at": st.column_config.DatetimeColumn("Started", width="medium"),
        "pr_url": st.column_config.LinkColumn("PR URL", width="medium"),
        "devin_url": st.column_config.LinkColumn("Devin Session", width="medium"),
    },
    hide_index=True,
)
