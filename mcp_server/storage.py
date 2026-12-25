"""SQLite persistence for NEXUS missions, tasks and research findings."""
from __future__ import annotations

import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_DB = Path(os.getenv("NEXUS_DB_PATH", "./data/nexus.db"))
VALID_STATUSES = {"CREATED", "PLANNING", "RESEARCHING", "PAUSED", "COMPLETED", "CANCELLED", "FAILED"}
VALID_TASK_STATUSES = {"PENDING", "IN_PROGRESS", "BLOCKED", "COMPLETED", "CANCELLED"}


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
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            mission_id TEXT NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL,
            priority INTEGER NOT NULL,
            position INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_tasks_mission ON tasks(mission_id, position, created_at);
        CREATE TABLE IF NOT EXISTS task_dependencies (
            task_id TEXT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
            depends_on_task_id TEXT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
            PRIMARY KEY(task_id, depends_on_task_id),
            CHECK(task_id != depends_on_task_id)
        );
        CREATE INDEX IF NOT EXISTS idx_task_dependencies_task ON task_dependencies(task_id);
        CREATE TABLE IF NOT EXISTS findings (
            id TEXT PRIMARY KEY,
            mission_id TEXT NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
            task_id TEXT REFERENCES tasks(id) ON DELETE SET NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            source_url TEXT,
            evidence_type TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_findings_mission ON findings(mission_id, created_at);
        CREATE TABLE IF NOT EXISTS source_inspections (
            id TEXT PRIMARY KEY,
            mission_id TEXT NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
            finding_id TEXT NOT NULL REFERENCES findings(id) ON DELETE CASCADE,
            source_url TEXT NOT NULL,
            final_url TEXT NOT NULL,
            provider TEXT NOT NULL,
            page_title TEXT NOT NULL,
            content TEXT NOT NULL,
            inspection_status TEXT NOT NULL,
            verification_note TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_inspections_mission ON source_inspections(mission_id, created_at);
        CREATE INDEX IF NOT EXISTS idx_inspections_finding ON source_inspections(finding_id, created_at);
        CREATE TABLE IF NOT EXISTS audit_events (
            id TEXT PRIMARY KEY,
            mission_id TEXT NOT NULL REFERENCES missions(id) ON DELETE CASCADE,
            event_type TEXT NOT NULL,
            details TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_audit_mission ON audit_events(mission_id, created_at);
        """)
        finding_columns = {row["name"] for row in db.execute("PRAGMA table_info(findings)")}
        if "task_id" not in finding_columns:
            db.execute("ALTER TABLE findings ADD COLUMN task_id TEXT REFERENCES tasks(id) ON DELETE SET NULL")
        db.execute("CREATE INDEX IF NOT EXISTS idx_findings_task ON findings(task_id, created_at)")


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
        cursor = db.execute("UPDATE missions SET status=?, updated_at=? WHERE id=?", (status, now, mission_id))
        if cursor.rowcount == 0:
            return None
        _event(db, mission_id, "STATUS_CHANGED", f"{status}: {note[:1000]}")
        row = db.execute("SELECT * FROM missions WHERE id=?", (mission_id,)).fetchone()
    return dict(row)


def create_task(
    mission_id: str, title: str, description: str = "", priority: int = 3, position: int | None = None
) -> dict[str, Any] | None:
    task_id, now = str(uuid.uuid4()), _now()
    with _connect() as db:
        if not db.execute("SELECT 1 FROM missions WHERE id=?", (mission_id,)).fetchone():
            return None
        if position is None:
            position = db.execute(
                "SELECT COALESCE(MAX(position), 0) + 1 FROM tasks WHERE mission_id=?", (mission_id,)
            ).fetchone()[0]
        db.execute(
            """INSERT INTO tasks(id,mission_id,title,description,status,priority,position,created_at,updated_at)
               VALUES(?,?,?,?,?,?,?,?,?)""",
            (task_id, mission_id, title, description, "PENDING", priority, position, now, now),
        )
        _event(db, mission_id, "TASK_CREATED", title)
        row = db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    return dict(row)


def list_tasks(mission_id: str, limit: int = 100) -> list[dict[str, Any]]:
    with _connect() as db:
        rows = db.execute(
            "SELECT * FROM tasks WHERE mission_id=? ORDER BY position ASC, created_at ASC LIMIT ?",
            (mission_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def set_task_status(task_id: str, status: str, note: str = "") -> dict[str, Any] | None:
    status = status.upper()
    if status not in VALID_TASK_STATUSES:
        raise ValueError(f"Invalid task status. Choose one of: {', '.join(sorted(VALID_TASK_STATUSES))}")
    now = _now()
    with _connect() as db:
        row = db.execute("SELECT mission_id FROM tasks WHERE id=?", (task_id,)).fetchone()
        if not row:
            return None
        db.execute("UPDATE tasks SET status=?, updated_at=? WHERE id=?", (status, now, task_id))
        _event(db, row["mission_id"], "TASK_STATUS_CHANGED", f"{task_id} {status}: {note[:1000]}")
        updated = db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    return dict(updated)


def add_finding(
    mission_id: str, title: str, content: str, source_url: str | None, evidence_type: str,
    task_id: str | None = None,
) -> dict[str, Any] | None:
    finding_id, now = str(uuid.uuid4()), _now()
    with _connect() as db:
        if not db.execute("SELECT 1 FROM missions WHERE id=?", (mission_id,)).fetchone():
            return None
        if task_id:
            task = db.execute(
                "SELECT mission_id FROM tasks WHERE id=?", (task_id,)
            ).fetchone()
            if not task or task["mission_id"] != mission_id:
                raise ValueError("Finding task must belong to the same mission")
        db.execute(
            """INSERT INTO findings(id,mission_id,task_id,title,content,source_url,evidence_type,created_at)
               VALUES(?,?,?,?,?,?,?,?)""",
            (finding_id, mission_id, task_id, title, content, source_url, evidence_type, now),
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



def set_task_dependencies(task_id: str, dependency_ids: list[str]) -> list[str] | None:
    """Replace a task's dependencies after enforcing same-mission and acyclic links."""
    unique_ids = list(dict.fromkeys(dependency_ids))
    with _connect() as db:
        task = db.execute("SELECT mission_id FROM tasks WHERE id=?", (task_id,)).fetchone()
        if not task:
            return None
        for dependency_id in unique_ids:
            dependency = db.execute(
                "SELECT mission_id FROM tasks WHERE id=?", (dependency_id,)
            ).fetchone()
            if not dependency or dependency["mission_id"] != task["mission_id"]:
                raise ValueError("Dependencies must reference tasks in the same mission")
            if dependency_id == task_id:
                raise ValueError("A task cannot depend on itself")
            reachable = db.execute(
                """WITH RECURSIVE ancestors(id) AS (
                       SELECT depends_on_task_id FROM task_dependencies WHERE task_id=?
                       UNION
                       SELECT td.depends_on_task_id FROM task_dependencies td
                       JOIN ancestors a ON td.task_id=a.id
                   )
                   SELECT 1 FROM ancestors WHERE id=? LIMIT 1""",
                (dependency_id, task_id),
            ).fetchone()
            if reachable:
                raise ValueError("Dependency would create a cycle")
        db.execute("DELETE FROM task_dependencies WHERE task_id=?", (task_id,))
        db.executemany(
            "INSERT INTO task_dependencies(task_id, depends_on_task_id) VALUES(?,?)",
            [(task_id, dependency_id) for dependency_id in unique_ids],
        )
        _event(db, task["mission_id"], "TASK_DEPENDENCIES_SET", f"{task_id}: {unique_ids}")
    return unique_ids


def list_task_dependencies(task_id: str) -> list[str]:
    with _connect() as db:
        rows = db.execute(
            "SELECT depends_on_task_id FROM task_dependencies WHERE task_id=? ORDER BY depends_on_task_id",
            (task_id,),
        ).fetchall()
    return [row["depends_on_task_id"] for row in rows]



def get_finding(finding_id: str) -> dict[str, Any] | None:
    """Return a finding and its mission context."""
    with _connect() as db:
        row = db.execute(
            """SELECT f.*, m.title AS mission_title
               FROM findings f JOIN missions m ON m.id=f.mission_id
               WHERE f.id=?""",
            (finding_id,),
        ).fetchone()
    return dict(row) if row else None


def add_source_inspection(
    mission_id: str, finding_id: str, source_url: str, final_url: str,
    provider: str, page_title: str, content: str, inspection_status: str,
    verification_note: str,
) -> dict[str, Any] | None:
    """Persist retrieved page content without upgrading its factual verification status."""
    if inspection_status not in {"INSPECTED", "FAILED"}:
        raise ValueError("inspection_status must be INSPECTED or FAILED")
    inspection_id, now = str(uuid.uuid4()), _now()
    with _connect() as db:
        finding = db.execute(
            "SELECT mission_id FROM findings WHERE id=?", (finding_id,)
        ).fetchone()
        if not finding or finding["mission_id"] != mission_id:
            raise ValueError("Inspection finding must belong to the same mission")
        db.execute(
            """INSERT INTO source_inspections(
                id, mission_id, finding_id, source_url, final_url, provider,
                page_title, content, inspection_status, verification_note, created_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
            (
                inspection_id, mission_id, finding_id, source_url, final_url,
                provider, page_title, content, inspection_status, verification_note, now,
            ),
        )
        _event(
            db, mission_id, "SOURCE_INSPECTED",
            f"{finding_id} {inspection_status} via {provider}",
        )
        row = db.execute(
            "SELECT * FROM source_inspections WHERE id=?", (inspection_id,)
        ).fetchone()
    return dict(row)


def list_source_inspections(mission_id: str, limit: int = 50) -> list[dict[str, Any]]:
    with _connect() as db:
        rows = db.execute(
            "SELECT * FROM source_inspections WHERE mission_id=? ORDER BY created_at DESC LIMIT ?",
            (mission_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]



def list_inspected_finding_ids(mission_id: str) -> set[str]:
    """Return finding IDs with at least one successful page retrieval."""
    with _connect() as db:
        rows = db.execute(
            """SELECT DISTINCT finding_id FROM source_inspections
               WHERE mission_id=? AND inspection_status='INSPECTED'""",
            (mission_id,),
        ).fetchall()
    return {row["finding_id"] for row in rows}
