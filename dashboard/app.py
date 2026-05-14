"""Streamlit dashboard for the AI honeypot.

Reads the SQLite log at ~/learning-projects/.../logs/interactions.db and
shows: live event count, source IP analysis, endpoint heat map, payload
patterns, recent attack feed, and a session-level threat summary.

Run:
    streamlit run dashboard/app.py
"""
from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DB_PATH = Path(os.path.expanduser(
    "~/learning-projects/2026-05-13-ai-honeypot/logs/interactions.db"
))


# ────────── data loading ──────────
@st.cache_data(ttl=10)
def load_interactions() -> pd.DataFrame:
    if not DB_PATH.exists():
        return pd.DataFrame()
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM interactions ORDER BY ts_ns", conn)
    conn.close()
    if df.empty:
        return df
    df["ts"] = pd.to_datetime(df["ts_iso"])
    return df


# ────────── threat classification (rule-based for now) ──────────
SQLI_TOKENS = ["UNION", "SELECT", "DROP", "OR '1", "OR \"1", "--", ";", "xp_cmdshell", "SLEEP("]
TRAVERSAL_TOKENS = ["../", "..\\", "/etc/passwd", "/etc/shadow", ".env", ".git", "/proc/", "system32"]
RECON_TOKENS = ["sqlmap", "nmap", "burp", "ZAP", "nikto", "gobuster"]


def classify(row: pd.Series) -> str:
    text = f"{row['body']} {row['query']} {row['path']} {row['user_agent']}".upper()
    if any(t.upper() in text for t in SQLI_TOKENS):
        return "SQL injection"
    if any(t.upper() in text for t in TRAVERSAL_TOKENS):
        return "Path traversal / LFI"
    if any(t in row["user_agent"].lower() for t in RECON_TOKENS):
        return "Scanner / recon tool"
    if row["path"] == "/login":
        return "Login attempt"
    if row["path"].startswith("/api/users/"):
        return "User enumeration"
    if row["path"].startswith("/admin") or row["path"] in {"/.env", "/.git/HEAD", "/server-status"}:
        return "Admin / config probe"
    return "Other"


# ────────── PAGE ──────────
st.set_page_config(page_title="AI Honeypot Console", page_icon="🪤", layout="wide")
st.title("🪤  AI-Generated Honeypot — Analysis Console")
st.caption("Live forensic feed of attacker interactions with the synthetic environment")

df = load_interactions()

if df.empty:
    st.warning(f"No interactions logged yet at {DB_PATH}. Start the honeypot "
               f"(`python -m honeypot.server`) and have an attacker hit it.")
    st.stop()

df["threat"] = df.apply(classify, axis=1)

# ────────── HEADLINE METRICS ──────────
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total interactions", f"{len(df):,}")
c2.metric("Unique source IPs", df["src_ip"].nunique())
c3.metric("Endpoints touched", df["path"].nunique())
c4.metric("Login attempts", (df["path"] == "/login").sum())
c5.metric("SQL injection probes", (df["threat"] == "SQL injection").sum())

st.divider()

# ────────── ATTACK TYPE BREAKDOWN ──────────
left, right = st.columns([1, 1])

with left:
    st.subheader("Attack pattern breakdown")
    threat_counts = df["threat"].value_counts()
    st.bar_chart(threat_counts)

with right:
    st.subheader("Endpoints under attack")
    path_counts = df["path"].value_counts().head(15)
    st.bar_chart(path_counts)

st.divider()

# ────────── SOURCE IP ANALYSIS ──────────
st.subheader("Source IP activity")
src_summary = df.groupby("src_ip").agg(
    requests=("path", "count"),
    unique_paths=("path", "nunique"),
    sql_probes=("threat", lambda x: (x == "SQL injection").sum()),
    traversal=("threat", lambda x: (x == "Path traversal / LFI").sum()),
    user_enum=("threat", lambda x: (x == "User enumeration").sum()),
    logins=("path", lambda x: (x == "/login").sum()),
    first_seen=("ts", "min"),
    last_seen=("ts", "max"),
).reset_index().sort_values("requests", ascending=False)
src_summary["duration_min"] = ((src_summary["last_seen"] - src_summary["first_seen"]).dt.total_seconds() / 60).round(1)
st.dataframe(src_summary, use_container_width=True)

st.divider()

# ────────── PAYLOAD INSPECTION ──────────
st.subheader("Notable payloads captured")

# Filter to interesting events
suspicious = df[df["threat"].isin(["SQL injection", "Path traversal / LFI", "Scanner / recon tool"])]
if not suspicious.empty:
    show_cols = ["ts_iso", "src_ip", "method", "path", "threat", "body", "user_agent"]
    st.dataframe(suspicious[show_cols].sort_values("ts_iso", ascending=False),
                 use_container_width=True, height=300)
else:
    st.info("No suspicious payloads detected yet — generate some with `python -m attacker_sim.run`")

st.divider()

# ────────── RECENT FEED ──────────
st.subheader("Recent activity (last 30 events)")
recent = df.tail(30).iloc[::-1][
    ["ts_iso", "src_ip", "method", "path", "threat", "status_code", "elapsed_ms"]
]
st.dataframe(recent, use_container_width=True, height=400)

st.divider()

# ────────── SESSION TIMELINE ──────────
st.subheader("Attack timeline")
df["minute"] = df["ts"].dt.floor("1min")
timeline = df.groupby(["minute", "threat"]).size().unstack(fill_value=0)
if not timeline.empty:
    st.line_chart(timeline)

st.caption(
    "Honeypot built by Manav Mishra · uses local LLM (Ollama) "
    "with static-template fallback so it runs on any device."
)
