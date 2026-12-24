from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class MemoryStore:
    def __init__(self, data_dir: str | Path) -> None:
        self.data_dir = Path(data_dir)
        self.database_dir = self.data_dir / "database"
        self.database_dir.mkdir(parents=True, exist_ok=True)
        self.path = self.database_dir / "jarvis.db"
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'general',
                    pinned INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS reminders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    remind_at TEXT NOT NULL,
                    completed INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS activity (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    level TEXT NOT NULL DEFAULT 'info',
                    message TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    @staticmethod
    def _row(row: sqlite3.Row) -> dict[str, Any]:
        result = dict(row)
        for key in ("pinned", "completed"):
            if key in result:
                result[key] = bool(result[key])
        return result

    def log(self, message: str, level: str = "info") -> None:
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO activity(level, message, created_at) VALUES (?, ?, ?)",
                (level, message, utc_now()),
            )

    def activity(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM activity ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [self._row(row) for row in rows]

    def add_memory(self, content: str, category: str = "general", pinned: bool = False) -> dict[str, Any]:
        now = utc_now()
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO memories(content, category, pinned, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (content, category, int(pinned), now, now),
            )
            row = connection.execute("SELECT * FROM memories WHERE id = ?", (cursor.lastrowid,)).fetchone()
        self.log(f"Memory saved in {category}")
        return self._row(row)

    def list_memories(self, query: str = "", category: str = "") -> list[dict[str, Any]]:
        clauses: list[str] = []
        parameters: list[Any] = []
        if query:
            clauses.append("(content LIKE ? OR category LIKE ?)")
            parameters.extend([f"%{query}%", f"%{query}%"])
        if category:
            clauses.append("category = ?")
            parameters.append(category)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._connect() as connection:
            rows = connection.execute(
                f"SELECT * FROM memories{where} ORDER BY pinned DESC, id DESC", parameters
            ).fetchall()
        return [self._row(row) for row in rows]

    def update_memory(self, memory_id: int, content: str, category: str, pinned: bool) -> dict[str, Any] | None:
        with self._connect() as connection:
            connection.execute(
                "UPDATE memories SET content = ?, category = ?, pinned = ?, updated_at = ? WHERE id = ?",
                (content, category, int(pinned), utc_now(), memory_id),
            )
            row = connection.execute("SELECT * FROM memories WHERE id = ?", (memory_id,)).fetchone()
        return self._row(row) if row else None

    def delete_memory(self, memory_id: int) -> bool:
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        return cursor.rowcount > 0

    def clear_memories(self) -> int:
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM memories")
        self.log("Personal memory cleared", "warning")
        return cursor.rowcount

    def add_reminder(self, content: str, remind_at: str) -> dict[str, Any]:
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO reminders(content, remind_at, created_at) VALUES (?, ?, ?)",
                (content, remind_at, utc_now()),
            )
            row = connection.execute("SELECT * FROM reminders WHERE id = ?", (cursor.lastrowid,)).fetchone()
        self.log("Reminder created")
        return self._row(row)

    def list_reminders(self, include_completed: bool = True) -> list[dict[str, Any]]:
        query = "SELECT * FROM reminders"
        if not include_completed:
            query += " WHERE completed = 0"
        query += " ORDER BY remind_at"
        with self._connect() as connection:
            rows = connection.execute(query).fetchall()
        return [self._row(row) for row in rows]

    def complete_reminder(self, reminder_id: int) -> bool:
        with self._connect() as connection:
            cursor = connection.execute("UPDATE reminders SET completed = 1 WHERE id = ?", (reminder_id,))
        return cursor.rowcount > 0

    def delete_reminder(self, reminder_id: int) -> bool:
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
        return cursor.rowcount > 0

    def add_note(self, title: str, content: str) -> dict[str, Any]:
        now = utc_now()
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO notes(title, content, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (title, content, now, now),
            )
            row = connection.execute("SELECT * FROM notes WHERE id = ?", (cursor.lastrowid,)).fetchone()
        self.log(f"Note created: {title}")
        return self._row(row)

    def list_notes(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute("SELECT * FROM notes ORDER BY id DESC").fetchall()
        return [self._row(row) for row in rows]

    def delete_note(self, note_id: int) -> bool:
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        return cursor.rowcount > 0

    def add_conversation(self, role: str, content: str) -> None:
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO conversations(role, content, created_at) VALUES (?, ?, ?)",
                (role, content, utc_now()),
            )

    def conversation_history(self, limit: int = 30) -> list[dict[str, str]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT role, content FROM conversations ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [{"role": row["role"], "content": row["content"]} for row in reversed(rows)]

    def export_data(self) -> str:
        with self._connect() as connection:
            tables = ("memories", "reminders", "notes")
            data = {
                table: [self._row(row) for row in connection.execute(f"SELECT * FROM {table}").fetchall()]
                for table in tables
            }
        return json.dumps(data, indent=2)

    def import_data(self, payload: str) -> dict[str, int]:
        data = json.loads(payload)
        counts = {"memories": 0, "reminders": 0, "notes": 0}
        with self._connect() as connection:
            for item in data.get("memories", []):
                connection.execute(
                    "INSERT INTO memories(content, category, pinned, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                    (item["content"], item.get("category", "general"), int(item.get("pinned", 0)), item.get("created_at", utc_now()), utc_now()),
                )
                counts["memories"] += 1
            for item in data.get("reminders", []):
                connection.execute(
                    "INSERT INTO reminders(content, remind_at, created_at) VALUES (?, ?, ?)",
                    (item["content"], item["remind_at"], item.get("created_at", utc_now())),
                )
                counts["reminders"] += 1
            for item in data.get("notes", []):
                connection.execute(
                    "INSERT INTO notes(title, content, created_at, updated_at) VALUES (?, ?, ?, ?)",
                    (item["title"], item["content"], item.get("created_at", utc_now()), utc_now()),
                )
                counts["notes"] += 1
        return counts
