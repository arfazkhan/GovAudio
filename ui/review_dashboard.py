import streamlit as st
import sqlite3
import pandas as pd
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.models import ChunkState
from database.db import DB_PATH

st.set_page_config(page_title="Govt Audiobook QA", layout="wide")
st.title("Audiobook Production QA Dashboard")
st.markdown("Operator Dashboard for reviewing LLM extractions that failed the strict confidence gate.")

def load_pending_reviews():
    conn = sqlite3.connect(DB_PATH)
    query = f"SELECT chunk_id, chapter_id, retry_count, updated_at FROM chunks WHERE state = '{ChunkState.MANUAL_REVIEW_REQUIRED.value}'"
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

st.header("Manual Review Queue")
df = load_pending_reviews()

if df.empty:
    st.success("Queue is empty! The pipeline is operating autonomously.")
else:
    st.warning(f"Found {len(df)} chunks requiring manual validation.")
    st.dataframe(df)
    st.write("*(In production, operators will see dual-panes to compare raw OCR text against the LLM-cleaned text and approve/edit.)*")
    
    st.button("Force Refresh Tracker")
