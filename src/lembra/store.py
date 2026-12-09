# SPDX-License-Identifier: GPL-3.0-only
"""SQLite local; tombstones e revisões preservam exclusões pendentes de sincronização."""
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
import json
import os
import sqlite3
import sys

from .core import Birthday


def data_dir() -> Path:
    if os.environ.get("LEMBRA_DATA_DIR"):
        return Path(os.environ["LEMBRA_DATA_DIR"])
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Lembra"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Lembra"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "lembra"


class Store:
    def __init__(self, path=None):
        self.path = Path(path) if path else data_dir() / "birthdays.sqlite3"
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS birthdays (
              id TEXT PRIMARY KEY, name TEXT NOT NULL, day INTEGER NOT NULL,
              month INTEGER NOT NULL, revision INTEGER NOT NULL DEFAULT 0,
              deleted INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS notifications (
              person TEXT NOT NULL, occurrence TEXT NOT NULL, channel TEXT NOT NULL,
              PRIMARY KEY(person, occurrence, channel));
            """)
        if os.name != "nt":
            self.path.chmod(0o600)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=15)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def all(self, include_deleted=False):
        with self.connect() as db:
            sql = "SELECT * FROM birthdays" + ("" if include_deleted else " WHERE deleted=0")
            return [Birthday(**dict(row)) for row in db.execute(sql)]

    def save(self, person: Birthday):
        with self.connect() as db:
            db.execute("""INSERT INTO birthdays VALUES (?,?,?,?,?,?)
              ON CONFLICT(id) DO UPDATE SET name=excluded.name, day=excluded.day,
              month=excluded.month, revision=birthdays.revision+1, deleted=0""",
                       (person.id, person.name, person.day, person.month,
                        person.revision, int(person.deleted)))

    def delete(self, person_id):
        with self.connect() as db:
            db.execute("UPDATE birthdays SET deleted=1, revision=revision+1 WHERE id=?",
                       (person_id,))

    def get(self, key, default=None):
        with self.connect() as db:
            row = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
            return json.loads(row[0]) if row else default

    def set(self, key, value):
        with self.connect() as db:
            db.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", (key, json.dumps(value)))

    def claim(self, person, occurrence, channel):
        with self.connect() as db:
            return bool(db.execute("INSERT OR IGNORE INTO notifications VALUES (?,?,?)",
                                   (person, str(occurrence), channel)).rowcount)

    def unclaim(self, person, occurrence, channel):
        with self.connect() as db:
            db.execute("DELETE FROM notifications WHERE person=? AND occurrence=? AND channel=?",
                       (person, str(occurrence), channel))

    def backup(self, destination):
        # Backup é portável e não inclui tokens, configurações ou credenciais.
        Path(destination).write_text(json.dumps({"version": 1, "birthdays": [
            asdict(p) for p in self.all()]}, ensure_ascii=False, indent=2), encoding="utf-8")

    def restore(self, source):
        data = json.loads(Path(source).read_text(encoding="utf-8"))
        if data.get("version") != 1:
            raise ValueError("Versão de backup não suportada.")
        people = [Birthday(**item) for item in data["birthdays"]]
        for person in people:
            self.save(person)
        return len(people)

