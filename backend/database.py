"""
database.py — SQLite schema, async connection lifecycle managers.
Using contextlib.asynccontextmanager to ensure connections are cleanly opened,
configured, and closed without triggering duplicate thread activation.
"""

import aiosqlite
import uuid
import json
from datetime import datetime
from pathlib import Path
from contextlib import asynccontextmanager

DB_PATH = Path(__file__).parent / "resolvpulse.db"

# ── Schema ─────────────────────────────────────────────────────────────────────

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id           TEXT PRIMARY KEY,
    email        TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    display_name  TEXT NOT NULL,
    role         TEXT NOT NULL DEFAULT 'store_manager',
    store_id     TEXT,
    created_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS uploads (
    id          TEXT PRIMARY KEY,
    user_id     TEXT NOT NULL,
    filename    TEXT NOT NULL,
    file_path   TEXT NOT NULL,
    file_type   TEXT,
    file_size   INTEGER,
    status      TEXT NOT NULL DEFAULT 'pending',
    report_id   TEXT,
    created_at  TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS reports (
    id            TEXT PRIMARY KEY,
    user_id       TEXT NOT NULL,
    upload_id     TEXT,
    filename      TEXT,
    original_text TEXT,
    analysis_json TEXT NOT NULL,
    created_at    TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (upload_id) REFERENCES uploads(id)
);
"""

# ── Connection Manager ────────────────────────────────────────────────────────

@asynccontextmanager
async def get_db():
    """Context manager producing a configured SQLite connection and closing it on exit."""
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    try:
        yield db
    finally:
        await db.close()

async def init_db() -> None:
    """Create all tables if they do not exist."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript(SCHEMA)
        await db.commit()

# ── Helpers ───────────────────────────────────────────────────────────────────

def new_id() -> str:
    return str(uuid.uuid4())

def now_iso() -> str:
    return datetime.utcnow().isoformat() + "Z"
