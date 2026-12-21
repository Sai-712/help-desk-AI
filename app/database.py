"""SQLite persistence for human escalation support tickets."""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "tickets.db"


def _connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path if db_path is not None else DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path | None = None) -> None:
    """Create the tickets table if it does not already exist."""
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                college_id TEXT NOT NULL,
                student_id TEXT NOT NULL,
                question TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def create_ticket(
    college_id: str,
    student_id: str,
    question: str,
    db_path: Path | None = None,
) -> int:
    """Insert a new human-escalation ticket and return its ID."""
    init_db(db_path)
    timestamp = datetime.now(timezone.utc).isoformat()
    with _connect(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO tickets (college_id, student_id, question, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (college_id.strip().upper(), student_id.strip().upper(), question.strip(), timestamp),
        )
        conn.commit()
        return int(cursor.lastrowid)


def list_tickets(db_path: Path | None = None) -> list[dict[str, Any]]:
    """Return all saved tickets ordered newest first."""
    init_db(db_path)
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, college_id, student_id, question, created_at
            FROM tickets
            ORDER BY created_at DESC, id DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]
