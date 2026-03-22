"""PRIZM Database Models — SQLite session persistence."""

import sqlite3
import json
import os
import time
from typing import Optional
from pathlib import Path

DB_PATH = Path(__file__).parent.parent.parent / "prizm.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    """Initialize database tables."""
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            created_at REAL NOT NULL,
            updated_at REAL NOT NULL,
            filename TEXT,
            row_count INTEGER,
            col_count INTEGER,
            status TEXT DEFAULT 'created',
            profile_json TEXT,
            pipeline_result_json TEXT,
            total_cost REAL DEFAULT 0,
            total_time REAL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS agent_outputs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            agent_name TEXT NOT NULL,
            output_json TEXT NOT NULL,
            created_at REAL NOT NULL,
            input_tokens INTEGER DEFAULT 0,
            output_tokens INTEGER DEFAULT 0,
            cost REAL DEFAULT 0,
            elapsed_seconds REAL DEFAULT 0,
            FOREIGN KEY (session_id) REFERENCES sessions(id)
        );

        CREATE INDEX IF NOT EXISTS idx_agent_outputs_session
            ON agent_outputs(session_id);
    """)
    conn.commit()
    conn.close()


class SessionStore:
    """CRUD operations for analysis sessions."""

    @staticmethod
    def create(session_id: str, filename: str, row_count: int, col_count: int) -> dict:
        conn = get_connection()
        now = time.time()
        conn.execute(
            "INSERT INTO sessions (id, created_at, updated_at, filename, row_count, col_count, status) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (session_id, now, now, filename, row_count, col_count, "created")
        )
        conn.commit()
        conn.close()
        return {"id": session_id, "status": "created"}

    @staticmethod
    def update_status(session_id: str, status: str):
        conn = get_connection()
        conn.execute(
            "UPDATE sessions SET status = ?, updated_at = ? WHERE id = ?",
            (status, time.time(), session_id)
        )
        conn.commit()
        conn.close()

    @staticmethod
    def save_profile(session_id: str, profile_json: str):
        conn = get_connection()
        conn.execute(
            "UPDATE sessions SET profile_json = ?, status = 'profiled', updated_at = ? WHERE id = ?",
            (profile_json, time.time(), session_id)
        )
        conn.commit()
        conn.close()

    @staticmethod
    def save_pipeline_result(session_id: str, result_json: str, total_cost: float, total_time: float):
        conn = get_connection()
        conn.execute(
            "UPDATE sessions SET pipeline_result_json = ?, total_cost = ?, total_time = ?, status = 'complete', updated_at = ? WHERE id = ?",
            (result_json, total_cost, total_time, time.time(), session_id)
        )
        conn.commit()
        conn.close()

    @staticmethod
    def save_agent_output(session_id: str, agent_name: str, output: dict):
        conn = get_connection()
        meta = output.get("_agent_meta", {})
        conn.execute(
            "INSERT INTO agent_outputs (session_id, agent_name, output_json, created_at, input_tokens, output_tokens, cost, elapsed_seconds) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (session_id, agent_name, json.dumps(output, default=str), time.time(),
             meta.get("input_tokens", 0), meta.get("output_tokens", 0),
             meta.get("cost_estimate", 0), meta.get("elapsed_seconds", 0))
        )
        conn.commit()
        conn.close()

    @staticmethod
    def get(session_id: str) -> Optional[dict]:
        conn = get_connection()
        row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        conn.close()
        if row:
            return dict(row)
        return None

    @staticmethod
    def list_sessions(limit: int = 20) -> list:
        conn = get_connection()
        rows = conn.execute(
            "SELECT id, created_at, filename, row_count, col_count, status, total_cost, total_time FROM sessions ORDER BY created_at DESC LIMIT ?",
            (limit,)
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]
