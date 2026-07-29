import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path

DB_DIR = Path(__file__).parent / "data"
DB_PATH = DB_DIR / "dashboard.db"


def get_db() -> sqlite3.Connection:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS opencode_sessions (
            session_id TEXT PRIMARY KEY,
            message_count INTEGER DEFAULT 0,
            first_message INTEGER DEFAULT 0,
            last_message INTEGER DEFAULT 0,
            models TEXT DEFAULT '{}',
            providers TEXT DEFAULT '[]',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS opencode_messages (
            id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL,
            role TEXT DEFAULT '',
            provider TEXT DEFAULT '',
            model TEXT DEFAULT '',
            timestamp INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES opencode_sessions(session_id)
        );

        CREATE TABLE IF NOT EXISTS openrouter_usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usage REAL DEFAULT 0,
            usage_daily REAL DEFAULT 0,
            usage_weekly REAL DEFAULT 0,
            usage_monthly REAL DEFAULT 0,
            limit_val REAL,
            limit_remaining REAL,
            label TEXT DEFAULT '',
            is_free_tier INTEGER DEFAULT 0,
            fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS model_usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            provider TEXT NOT NULL,
            model TEXT NOT NULL,
            message_count INTEGER DEFAULT 0,
            date TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_messages_session ON opencode_messages(session_id);
        CREATE INDEX IF NOT EXISTS idx_messages_timestamp ON opencode_messages(timestamp);
        CREATE INDEX IF NOT EXISTS idx_model_usage_date ON model_usage(date);
    """)

    conn.commit()
    conn.close()


# ─── OpenCode data operations ─────────────────────────────────────────────────

def store_opencode_data(data: dict) -> tuple[int, int]:
    """Returns (sessions_stored, messages_stored)."""
    conn = get_db()
    cursor = conn.cursor()
    sessions_stored = 0
    messages_stored = 0

    for session in data.get("sessions", []):
        session_id = session.get("session_id", "")
        if not session_id:
            continue

        cursor.execute("""
            INSERT OR REPLACE INTO opencode_sessions
                (session_id, message_count, first_message, last_message, models, providers)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            session_id,
            session.get("message_count", 0),
            session.get("first_message", 0),
            session.get("last_message", 0),
            json.dumps(session.get("models", {})),
            json.dumps(session.get("providers", [])),
        ))
        sessions_stored += 1

        for msg in session.get("messages", []):
            msg_id = msg.get("msg_id", "")
            if not msg_id:
                continue
            try:
                cursor.execute("""
                    INSERT OR IGNORE INTO opencode_messages
                        (id, session_id, role, provider, model, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    msg_id,
                    session_id,
                    msg.get("role", ""),
                    msg.get("provider", ""),
                    msg.get("model", ""),
                    msg.get("timestamp", 0),
                ))
                messages_stored += 1
            except sqlite3.IntegrityError:
                pass

    conn.commit()
    conn.close()
    return sessions_stored, messages_stored


def get_opencode_stats() -> dict:
    conn = get_db()
    cursor = conn.cursor()

    # Total sessions
    cursor.execute("SELECT COUNT(*) FROM opencode_sessions")
    total_sessions = cursor.fetchone()[0]

    # Total messages
    cursor.execute("SELECT COUNT(*) FROM opencode_messages")
    total_messages = cursor.fetchone()[0]

    # Models breakdown
    cursor.execute("SELECT provider, model, COUNT(*) as c FROM opencode_messages GROUP BY provider, model")
    models = {}
    for row in cursor.fetchall():
        key = f"{row['provider']}/{row['model']}" if row['provider'] else row['model']
        models[key] = row['c']

    # Providers breakdown
    cursor.execute("SELECT provider, COUNT(*) as c FROM opencode_messages GROUP BY provider")
    providers = {row['provider']: row['c'] for row in cursor.fetchall()}

    # Recent sessions
    cursor.execute("""
        SELECT session_id, message_count, first_message, last_message, models, providers
        FROM opencode_sessions
        ORDER BY last_message DESC
        LIMIT 50
    """)
    recent = []
    for row in cursor.fetchall():
        recent.append({
            "session_id": row["session_id"],
            "message_count": row["message_count"],
            "first_message": row["first_message"],
            "last_message": row["last_message"],
            "models": json.loads(row["models"]) if row["models"] else {},
            "providers": json.loads(row["providers"]) if row["providers"] else [],
        })

    conn.close()
    return {
        "total_sessions": total_sessions,
        "total_messages": total_messages,
        "models": models,
        "providers": providers,
        "recent_sessions": recent,
    }


# ─── OpenRouter data operations ───────────────────────────────────────────────

def store_openrouter_usage(data: dict):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO openrouter_usage (usage, usage_daily, usage_weekly, usage_monthly, limit_val, limit_remaining, label, is_free_tier)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("usage", 0),
        data.get("usage_daily", 0),
        data.get("usage_weekly", 0),
        data.get("usage_monthly", 0),
        data.get("limit"),
        data.get("limit_remaining"),
        data.get("label", ""),
        1 if data.get("is_free_tier") else 0,
    ))
    conn.commit()
    conn.close()


def get_latest_openrouter_usage() -> dict | None:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM openrouter_usage ORDER BY id DESC LIMIT 1")
    row = cursor.fetchone()
    conn.close()
    if row is None:
        return None
    return {
        "usage": row["usage"],
        "usage_daily": row["usage_daily"],
        "usage_weekly": row["usage_weekly"],
        "usage_monthly": row["usage_monthly"],
        "limit": row["limit_val"],
        "limit_remaining": row["limit_remaining"],
        "label": row["label"],
        "is_free_tier": bool(row["is_free_tier"]),
        "fetched_at": row["fetched_at"],
    }
