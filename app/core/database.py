import sqlite3
from contextlib import contextmanager

from app.core.config import DB_PATH


SCHEMA = """
CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    phone TEXT,
    intent TEXT,
    budget INTEGER,
    preferred_location TEXT,
    property_type TEXT,
    bedrooms INTEGER,
    timeline TEXT,
    site_visit_requested INTEGER DEFAULT 0,
    callback_requested INTEGER DEFAULT 0,
    summary TEXT,
    priority TEXT,
    lead_score INTEGER DEFAULT 0,
    urgency TEXT DEFAULT 'low',
    status TEXT DEFAULT 'new',
    assigned_to TEXT DEFAULT '',
    follow_up_notes TEXT DEFAULT '',
    last_contacted_at TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lead_id INTEGER NOT NULL,
    property_id TEXT,
    date TEXT,
    time TEXT,
    status TEXT DEFAULT 'requested',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (lead_id) REFERENCES leads(id)
);

CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lead_id INTEGER,
    role TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (lead_id) REFERENCES leads(id)
);
"""


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_connection() as conn:
        conn.executescript(SCHEMA)
        _run_migrations(conn)


def _run_migrations(conn):
    _ensure_column(conn, "leads", "status", "TEXT DEFAULT 'new'")
    _ensure_column(conn, "leads", "assigned_to", "TEXT DEFAULT ''")
    _ensure_column(conn, "leads", "follow_up_notes", "TEXT DEFAULT ''")
    _ensure_column(conn, "leads", "last_contacted_at", "TEXT")
    _ensure_column(conn, "leads", "lead_score", "INTEGER DEFAULT 0")
    _ensure_column(conn, "leads", "urgency", "TEXT DEFAULT 'low'")


def _ensure_column(conn, table_name: str, column_name: str, column_definition: str):
    existing = {
        row["name"]
        for row in conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    }
    if column_name not in existing:
        conn.execute(
            f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_definition}"
        )
