import json
import sqlite3

from shop.storage.base import Repository


class SqliteRepository(Repository):
    def __init__(self, path=":memory:"):
        self._conn = sqlite3.connect(path)
        self._conn.execute("CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT)")

    def get(self, key):
        row = self._conn.execute("SELECT v FROM kv WHERE k=?", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def put(self, key, value):
        self._conn.execute("REPLACE INTO kv VALUES (?, ?)", (key, json.dumps(value)))
