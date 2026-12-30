"""SQLite database helpers: one connection per request, schema creation and demo data."""

import sqlite3
from pathlib import Path

from flask import current_app, g

SCHEMA_FILE = Path(__file__).with_name("schema.sql")


def get_db():
    """Return the database connection for the current request, opening it if needed."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"], timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exception=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db(seed=False):
    """Create the tables if they do not exist, and add demo data to an empty database."""
    conn = get_db()
    conn.executescript(SCHEMA_FILE.read_text(encoding="utf-8"))
    is_empty = conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0] == 0
    if seed and is_empty:
        _seed_demo_data(conn)
    conn.commit()


def _seed_demo_data(conn):
    """Sample data so a fresh deployment has something to show. Names are placeholders."""
    members = [("Demo Developer", "Developer"), ("Demo Tester", "QA"), ("Demo Lead", "Team lead")]
    conn.executemany("INSERT INTO members (name, role) VALUES (?, ?)", members)
    conn.execute(
        "INSERT INTO projects (name, description) VALUES (?, ?)",
        ("Website launch", "Example project created on first start."),
    )
    tasks = [
        (1, 1, "Set up the repository", "done"),
        (1, 2, "Write test cases", "in_progress"),
        (1, 3, "Plan the release", "todo"),
    ]
    conn.executemany(
        "INSERT INTO tasks (project_id, member_id, title, status) VALUES (?, ?, ?, ?)", tasks
    )


def init_app(app):
    app.teardown_appcontext(close_db)
