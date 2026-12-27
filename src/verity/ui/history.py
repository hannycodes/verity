"""Optional local history store for the Verity Streamlit interface (Day 6).

Privacy design:
- Off by default. Nothing is written unless the user opts in.
- Stores metadata only: time, language, mode, predicted label, risk category,
  risk display, model key, and review flag.
- Never stores the message text or model evidence text.
- The database file is created only on the first opted-in save.
"""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from pathlib import Path

from verity.config import PROJECT_ROOT

DEFAULT_HISTORY_DB = PROJECT_ROOT / "data" / "ui_history" / "verity_history.sqlite3"

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS analysis_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    language TEXT NOT NULL,
    mode TEXT NOT NULL,
    label TEXT NOT NULL,
    label_display TEXT NOT NULL,
    risk_category TEXT NOT NULL,
    risk_display TEXT NOT NULL,
    review_recommended INTEGER NOT NULL,
    model_key TEXT NOT NULL
)
"""

_COLUMNS = (
    "created_at, language, mode, label, label_display, "
    "risk_category, risk_display, review_recommended, model_key"
)


def history_db_path() -> Path:
    """Return the history database path. Tests may override it with an env var."""
    override = os.environ.get("VERITY_HISTORY_DB")
    if override:
        return Path(override)
    return DEFAULT_HISTORY_DB


class HistoryStore:
    """Small SQLite store for opt-in, metadata-only analysis history."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else history_db_path()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path)

    def _ensure_schema(self, connection: sqlite3.Connection) -> None:
        connection.execute(_CREATE_TABLE)

    def add_result(self, result: dict, created_at: str | None = None) -> int:
        """Save metadata for one result. Message text is never accepted here."""
        timestamp = created_at or datetime.now().astimezone().isoformat(timespec="seconds")
        classification = result.get("classification", {})
        risk = result.get("risk", {})
        model = result.get("model", {})
        # Create the parent folder only when the user opts in and saves.
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = self._connect()
        try:
            self._ensure_schema(connection)
            cursor = connection.execute(
                "INSERT INTO analysis_history (created_at, language, mode, label, label_display, "
                "risk_category, risk_display, review_recommended, model_key) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    timestamp,
                    str(result.get("language", "")),
                    str(result.get("mode", "")),
                    str(classification.get("label", "")),
                    str(classification.get("display", "")),
                    str(risk.get("category", "")),
                    str(risk.get("display", "")),
                    1 if risk.get("review_recommended") else 0,
                    str(model.get("key", "")),
                ),
            )
            connection.commit()
            return int(cursor.lastrowid or 0)
        finally:
            connection.close()

    def list_recent(self, limit: int = 10) -> list[dict]:
        """Return newest saved entries first. Missing DB returns an empty list."""
        if not self.path.is_file():
            return []
        connection = self._connect()
        try:
            cursor = connection.execute(
                f"SELECT {_COLUMNS} FROM analysis_history ORDER BY id DESC LIMIT ?",
                (max(1, int(limit)),),
            )
            rows = cursor.fetchall()
        except sqlite3.Error:
            return []
        finally:
            connection.close()
        keys = [name.strip() for name in _COLUMNS.split(",")]
        entries: list[dict] = []
        for row in rows:
            entry = dict(zip(keys, row))
            entry["review_recommended"] = bool(entry["review_recommended"])
            entries.append(entry)
        return entries

    def count(self) -> int:
        """Return the number of saved entries without creating a DB file."""
        if not self.path.is_file():
            return 0
        connection = self._connect()
        try:
            row = connection.execute("SELECT COUNT(*) FROM analysis_history").fetchone()
            return int(row[0]) if row else 0
        except sqlite3.Error:
            return 0
        finally:
            connection.close()

    def clear(self) -> int:
        """Delete all saved history rows. Does not create a DB file."""
        if not self.path.is_file():
            return 0
        connection = self._connect()
        try:
            cursor = connection.execute("DELETE FROM analysis_history")
            connection.commit()
            return int(cursor.rowcount or 0)
        except sqlite3.Error:
            return 0
        finally:
            connection.close()
