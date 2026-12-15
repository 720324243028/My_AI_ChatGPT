"""Every SQL query in the project lives here.

Security rules followed in this file:
* Values are always passed with ? placeholders (prevents SQL injection).
* Every chat and message query checks the owner's user_id.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    theme         TEXT NOT NULL DEFAULT 'dark' CHECK (theme IN ('dark', 'light')),
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chats (
    chat_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    title      TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    message_id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id    INTEGER NOT NULL REFERENCES chats(chat_id) ON DELETE CASCADE,
    role       TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content    TEXT NOT NULL,
    file_name  TEXT,
    file_type  TEXT,
    file_data  BLOB,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS failed_logins (
    attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
    identifier TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_chats_user ON chats(user_id, updated_at);
CREATE INDEX IF NOT EXISTS idx_messages_chat ON messages(chat_id, message_id);
"""


class DuplicateUserError(Exception):
    """Raised when the username or email is already registered."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _ago(**kwargs) -> str:
    moment = datetime.now(timezone.utc) - timedelta(**kwargs)
    return moment.isoformat(timespec="microseconds")


@contextmanager
def connect():
    """Open a connection, commit on success, roll back on error, then close."""
    Path(config.DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(config.DATABASE_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db() -> None:
    """Create the tables if they do not exist. Safe to run many times."""
    with connect() as db:
        db.executescript(SCHEMA)


# --- Users ------------------------------------------------------------------
def create_user(username: str, email: str, password_hash: str) -> int:
    try:
        with connect() as db:
            cursor = db.execute(
                "INSERT INTO users (username, email, password_hash, created_at) "
                "VALUES (?, ?, ?, ?)",
                (username, email, password_hash, _now()),
            )
            return cursor.lastrowid
    except sqlite3.IntegrityError as error:
        raise DuplicateUserError from error


def get_user_by_login(identifier: str) -> dict | None:
    """Find a user by username or email."""
    with connect() as db:
        row = db.execute(
            "SELECT * FROM users WHERE username = ? OR email = ?",
            (identifier, identifier),
        ).fetchone()
    return dict(row) if row else None


def get_user(user_id: int) -> dict | None:
    with connect() as db:
        row = db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


def update_password(user_id: int, password_hash: str) -> None:
    with connect() as db:
        db.execute(
            "UPDATE users SET password_hash = ? WHERE user_id = ?",
            (password_hash, user_id),
        )


def set_theme(user_id: int, theme: str) -> None:
    with connect() as db:
        db.execute("UPDATE users SET theme = ? WHERE user_id = ?", (theme, user_id))


def delete_user(user_id: int) -> None:
    """Delete an account. Chats and messages are removed by CASCADE."""
    with connect() as db:
        db.execute("DELETE FROM users WHERE user_id = ?", (user_id,))


# --- Chats ------------------------------------------------------------------
def create_chat(user_id: int, title: str = "New chat") -> int:
    with connect() as db:
        now = _now()
        cursor = db.execute(
            "INSERT INTO chats (user_id, title, created_at, updated_at) "
            "VALUES (?, ?, ?, ?)",
            (user_id, title, now, now),
        )
        return cursor.lastrowid


def list_chats(user_id: int) -> list[dict]:
    with connect() as db:
        rows = db.execute(
            "SELECT * FROM chats WHERE user_id = ? "
            "ORDER BY updated_at DESC, chat_id DESC",
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_chat(user_id: int, chat_id: int) -> dict | None:
    with connect() as db:
        row = db.execute(
            "SELECT * FROM chats WHERE chat_id = ? AND user_id = ?",
            (chat_id, user_id),
        ).fetchone()
    return dict(row) if row else None


def rename_chat(user_id: int, chat_id: int, title: str) -> bool:
    title = " ".join(title.split())[:60]
    if not title:
        return False
    with connect() as db:
        cursor = db.execute(
            "UPDATE chats SET title = ? WHERE chat_id = ? AND user_id = ?",
            (title, chat_id, user_id),
        )
        return cursor.rowcount == 1


def delete_chat(user_id: int, chat_id: int) -> bool:
    with connect() as db:
        cursor = db.execute(
            "DELETE FROM chats WHERE chat_id = ? AND user_id = ?", (chat_id, user_id)
        )
        return cursor.rowcount == 1


def delete_all_chats(user_id: int) -> None:
    with connect() as db:
        db.execute("DELETE FROM chats WHERE user_id = ?", (user_id,))


def clear_messages(user_id: int, chat_id: int) -> None:
    """Empty one conversation but keep it in the sidebar."""
    with connect() as db:
        db.execute(
            "DELETE FROM messages WHERE chat_id IN "
            "(SELECT chat_id FROM chats WHERE chat_id = ? AND user_id = ?)",
            (chat_id, user_id),
        )


# --- Messages ---------------------------------------------------------------
def add_message(
    user_id: int, chat_id: int, role: str, content: str, file: dict | None = None
) -> int:
    """Save a message. `file` is {"name": str, "type": str, "data": bytes}."""
    file = file or {}
    with connect() as db:
        owned = db.execute(
            "SELECT 1 FROM chats WHERE chat_id = ? AND user_id = ?", (chat_id, user_id)
        ).fetchone()
        if not owned:
            raise PermissionError("This conversation does not belong to you.")
        now = _now()
        cursor = db.execute(
            "INSERT INTO messages "
            "(chat_id, role, content, file_name, file_type, file_data, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (chat_id, role, content, file.get("name"), file.get("type"),
             file.get("data"), now),
        )
        db.execute("UPDATE chats SET updated_at = ? WHERE chat_id = ?", (now, chat_id))
        return cursor.lastrowid


def get_messages(user_id: int, chat_id: int) -> list[dict]:
    with connect() as db:
        rows = db.execute(
            "SELECT m.* FROM messages m JOIN chats c ON c.chat_id = m.chat_id "
            "WHERE m.chat_id = ? AND c.user_id = ? ORDER BY m.message_id",
            (chat_id, user_id),
        ).fetchall()
    return [dict(row) for row in rows]


def update_reply(user_id: int, message_id: int, content: str) -> bool:
    """Replace an AI reply (used by Regenerate)."""
    with connect() as db:
        cursor = db.execute(
            "UPDATE messages SET content = ?, created_at = ? "
            "WHERE message_id = ? AND role = 'assistant' AND chat_id IN "
            "(SELECT chat_id FROM chats WHERE user_id = ?)",
            (content, _now(), message_id, user_id),
        )
        return cursor.rowcount == 1


# --- Failed logins ----------------------------------------------------------
def record_failed_login(identifier: str) -> None:
    with connect() as db:
        db.execute(
            "INSERT INTO failed_logins (identifier, created_at) VALUES (?, ?)",
            (identifier.lower(), _now()),
        )


def count_failed_logins(identifier: str) -> int:
    with connect() as db:
        db.execute(
            "DELETE FROM failed_logins WHERE created_at < ?",
            (_ago(minutes=config.LOCKOUT_MINUTES),),
        )
        return db.execute(
            "SELECT COUNT(*) FROM failed_logins WHERE identifier = ?",
            (identifier.lower(),),
        ).fetchone()[0]


def clear_failed_logins(identifier: str) -> None:
    with connect() as db:
        db.execute(
            "DELETE FROM failed_logins WHERE identifier = ?", (identifier.lower(),)
        )


if __name__ == "__main__":
    init_db()
    print(f"Database ready at {config.DATABASE_PATH}")
