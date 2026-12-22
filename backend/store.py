import sqlite3
import os
from contextlib import contextmanager

class Store:
    def __init__(self, path=None):
        self.path = path or os.getenv("TOCHI_DB", "tochi.db")
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, title TEXT NOT NULL, due TEXT, kind TEXT, done INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, role TEXT, content TEXT);
            CREATE TABLE IF NOT EXISTS moods(id INTEGER PRIMARY KEY, mood TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
            """)
    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()
    def rows(self, sql, args=()):
        with self.connect() as db:
            return [dict(r) for r in db.execute(sql, args)]
    def write(self, sql, args=()):
        with self.connect() as db:
            return db.execute(sql, args).lastrowid
    def tasks(self):
        return self.rows("SELECT * FROM tasks ORDER BY done, due IS NULL, due")
    def history(self):
        return list(reversed(self.rows("SELECT role, content FROM messages ORDER BY id DESC LIMIT 20")))
