"""Forensic logger — captures every honeypot interaction to SQLite + JSONL.

JSONL is append-only, human-greppable, never lost.
SQLite is queryable for the dashboard.
"""
from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any

LOG_DIR = Path(os.path.expanduser("~/learning-projects/2026-05-13-ai-honeypot/logs"))
LOG_DIR.mkdir(parents=True, exist_ok=True)

JSONL_PATH = LOG_DIR / "interactions.jsonl"
DB_PATH = LOG_DIR / "interactions.db"

_db_lock = threading.Lock()


def _init_db():
    with _db_lock:
        conn = sqlite3.connect(DB_PATH)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS interactions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                ts_ns       INTEGER NOT NULL,
                ts_iso      TEXT NOT NULL,
                src_ip      TEXT,
                method      TEXT,
                path        TEXT,
                query       TEXT,
                user_agent  TEXT,
                headers     TEXT,
                body        TEXT,
                response    TEXT,
                status_code INTEGER,
                elapsed_ms  INTEGER
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_path ON interactions(path)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_src ON interactions(src_ip)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ts  ON interactions(ts_ns)")
        conn.commit()
        conn.close()


_init_db()


def log_interaction(
    src_ip: str | None,
    method: str,
    path: str,
    query: str,
    headers: dict[str, str],
    body: str,
    response: str,
    status_code: int,
    elapsed_ms: int,
) -> None:
    """Append one record to both JSONL and SQLite. Never raise on logging failures."""
    now_ns = time.time_ns()
    now_iso = datetime.utcfromtimestamp(now_ns / 1e9).isoformat() + "Z"
    record: dict[str, Any] = {
        "ts_ns": now_ns,
        "ts_iso": now_iso,
        "src_ip": src_ip,
        "method": method,
        "path": path,
        "query": query,
        "user_agent": headers.get("user-agent", "")[:200],
        "headers": {k: v for k, v in headers.items() if k.lower() not in {"cookie"}},
        "body": body[:2000],          # cap body size
        "response": response[:2000],  # cap response size
        "status_code": status_code,
        "elapsed_ms": elapsed_ms,
    }

    # JSONL — append-only, never blocks DB writes
    try:
        with open(JSONL_PATH, "a") as f:
            f.write(json.dumps(record, default=str) + "\n")
    except Exception:
        pass

    # SQLite — queryable for dashboard
    try:
        with _db_lock:
            conn = sqlite3.connect(DB_PATH)
            conn.execute(
                """INSERT INTO interactions
                   (ts_ns, ts_iso, src_ip, method, path, query, user_agent,
                    headers, body, response, status_code, elapsed_ms)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (record["ts_ns"], record["ts_iso"], src_ip, method, path, query,
                 record["user_agent"], json.dumps(record["headers"]),
                 record["body"], record["response"],
                 status_code, elapsed_ms),
            )
            conn.commit()
            conn.close()
    except Exception:
        pass


def stats() -> dict:
    """Quick stats for sanity checks / dashboard."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM interactions")
    total = cur.fetchone()[0]
    cur.execute("SELECT COUNT(DISTINCT src_ip) FROM interactions")
    sources = cur.fetchone()[0]
    cur.execute("SELECT path, COUNT(*) c FROM interactions GROUP BY path ORDER BY c DESC LIMIT 10")
    top_paths = cur.fetchall()
    conn.close()
    return {
        "total_interactions": total,
        "unique_sources": sources,
        "top_paths": top_paths,
        "jsonl_path": str(JSONL_PATH),
        "db_path": str(DB_PATH),
    }
