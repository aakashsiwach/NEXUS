"""SQLite persistence for NEXUS MCP missions and research findings."""
from __future__ import annotations

import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_DB = Path(os.getenv("NEXUS_DB_PATH", "./data/nexus.db"))
VALID_STATUSES = {"CREATED", "PLANNING", "RESEARCHING", "PAUSED", "COMPLETED", "CANCELLED", "FAILED"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect() -> sqlite3.Connection:
    DEFAULT_DB.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(DEFAULT_DB), timeout=20)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def initialize() -> None:
    with _connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS missions (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            objective TEXT NOT NULL,
            scope TEXT NOT NULL,
            status TEXT NOT NULL,
            max_iterations INTEGER NOT NULL,
            budget_usd REAL NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS findings (
            id TEXT PRIMARY KEY,
            mission_id TEXT NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            source_url TEXT,
            evidence_type TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_findings_mission ON findings(mission_id, created_at);
        CREATE TABLE IF NOT EXISTS audit_events (
            id TEXT PRIMARY KEY,
            mission_id TEXT NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
            event_type TEXT NOT NULL,
            details TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """)


def _event(db: sqlite3.Connection, mission_id: str, event_type: str, details: str) -> None:
    import json
    db.execute(
        "INSERT INTO audit_events(id, mission_id, event_type, details, created_at) VALUES(?,?,?,?,?)",
        (str(uuid.uuid4()), mission_id, event_type, json.dumps({"details": details}), _now()),
    )


def create_mission(title: str, objective: str, scope: str, max_iterations: int, budget_usd: float) -> dict[str, Any]:
    mission_id, now = str(uuid.uuid4()), _now()
    with _connect() as db:
        db.execute(
            """INSERT INTO missions(id,title,objective,scope,status,max_iterations,budget_usd,created_at,updated_at)
               VALUES(?,?,?,?,?,?,?,?,?)""",
            (mission_id, title, objective, scope, "CREATED", max_iterations, budget_usd, now, now),
        )
        _event(db, mission_id, "MISSION_CREATED", title)
        row = db.execute("SELECT * FROM missions WHERE id=?", (mission_id,)).fetchone()
    return dict(row)


def list_missions(limit: int = 25) -> list[dict[str, Any]]:
    with _connect() as db:
        rows = db.execute("SELECT * FROM missions ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    return [dict(row) for row in rows]


def get_mission(mission_id: str) -> dict[str, Any] | None:
    with _connect() as db:
        row = db.execute("SELECT * FROM missions WHERE id=?", (mission_id,)).fetchone()
    return dict(row) if row else None


def set_status(mission_id: str, status: str, note: str = "") -> dict[str, Any] | None:
    status = status.upper()
    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid status. Choose one of: {', '.join(sorted(VALID_STATUSES))}")
    now = _now()
    with _connect() as db:
        cursor = db.execute(
            "UPDATE missions SET status=?, updated_at=? WHERE id=?",
            (status, now, mission_id),
        )
        if cursor.rowcount == 0:
            return None
        _event(db, mission_id, "STATUS_CHANGED", f"{status}: {note[:1000]}")
        row = db.execute("SELECT * FROM missions WHERE id=?", (mission_id,)).fetchone()
    return dict(row)


def add_finding(
    mission_id: str, title: str, content: str, source_url: str | None, evidence_type: str
) -> dict[str, Any] | None:
    finding_id, now = str(uuid.uuid4()), _now()
    with _connect() as db:
        if not db.execute("SELECT 1 FROM missions WHERE id=?", (mission_id,)).fetchone():
            return None
        db.execute(
            """INSERT INTO findings(id,mission_id,title,content,source_url,evidence_type,created_at)
               VALUES(?,?,?,?,?,?,?)""",
            (finding_id, mission_id, title, content, source_url, evidence_type, now),
        )
        _event(db, mission_id, "FINDING_ADDED", title)
        row = db.execute("SELECT * FROM findings WHERE id=?", (finding_id,)).fetchone()
    return dict(row)


def list_findings(mission_id: str, limit: int = 50) -> list[dict[str, Any]]:
    with _connect() as db:
        rows = db.execute(
            "SELECT * FROM findings WHERE mission_id=? ORDER BY created_at DESC LIMIT ?",
            (mission_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def search_findings(query: str, mission_id: str | None = None, limit: int = 25) -> list[dict[str, Any]]:
    pattern = f"%{query}%"
    sql = """SELECT f.*, m.title AS mission_title FROM findings f
             JOIN missions m ON m.id=f.mission_id
             WHERE (f.title LIKE ? OR f.content LIKE ?)"""
    args: list[Any] = [pattern, pattern]
    if mission_id:
        sql += " AND f.mission_id=?"
        args.append(mission_id)
    sql += " ORDER BY f.created_at DESC LIMIT ?"
    args.append(limit)
    with _connect() as db:
        rows = db.execute(sql, args).fetchall()
    return [dict(row) for row in rows]
