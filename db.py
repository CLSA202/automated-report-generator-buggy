import sqlite3
import os

# BUG: DB_PATH ignores environment variable, always uses hardcoded path
DB_PATH = "reports.db"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    db = get_db()
    db.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id TEXT UNIQUE NOT NULL,
            query TEXT NOT NULL,
            format TEXT NOT NULL DEFAULT 'excel',
            recipients TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    # BUG: audit_log table never created — any audit insert will crash
    db.commit()
    db.close()
