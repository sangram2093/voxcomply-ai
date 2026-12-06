"""A check, its cases and its audit share one transactional workspace."""

import json
import sqlite3
from collections.abc import Callable
from contextlib import closing
from pathlib import Path
from typing import Protocol

Document = dict
Mutation = Callable[[Document], None]


class Store(Protocol):
    def read(self, key: str) -> Document | None: ...
    def create(self, key: str, state: Document) -> None: ...
    def change(self, key: str, mutate: Mutation) -> Document: ...


class SQLiteStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("PRAGMA journal_mode = WAL")
            db.execute("CREATE TABLE IF NOT EXISTS workspaces (id TEXT PRIMARY KEY, state TEXT NOT NULL)")

    def read(self, key: str) -> Document | None:
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT state FROM workspaces WHERE id = ?", (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def create(self, key: str, state: Document) -> None:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO workspaces VALUES (?, ?)", (key, json.dumps(state)))

    def change(self, key: str, mutate: Mutation) -> Document:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT state FROM workspaces WHERE id = ?", (key,)).fetchone()
            if row is None:
                raise KeyError(key)
            state = json.loads(row[0])
            mutate(state)
            db.execute("UPDATE workspaces SET state = ? WHERE id = ?", (json.dumps(state), key))
        return state


class FirestoreStore:
    def __init__(self, project: str, database: str):
        from google.cloud import firestore

        self.db = firestore.Client(project=project, database=database)
        self.collection = self.db.collection("voxcomply_workspaces")

    def reserve_demo_use(self, counter: str, limit: int) -> bool:
        """Reserve a slot across all public demo instances and restarts."""
        from google.cloud import firestore

        reference = self.db.collection("voxcomply_limits").document("public_demo")

        @firestore.transactional
        def reserve(transaction):
            counters = reference.get(transaction=transaction).to_dict() or {}
            used = counters.get(counter, 0)
            if used >= limit:
                return False
            transaction.set(reference, {counter: used + 1}, merge=True)
            return True

        return reserve(self.db.transaction())

    def read(self, key: str) -> Document | None:
        return self.collection.document(key).get().to_dict()

    def create(self, key: str, state: Document) -> None:
        self.collection.document(key).create(state)

    def change(self, key: str, mutate: Mutation) -> Document:
        from google.cloud import firestore

        reference = self.collection.document(key)

        @firestore.transactional
        def update(transaction):
            state = reference.get(transaction=transaction).to_dict()
            if state is None:
                raise KeyError(key)
            mutate(state)
            transaction.set(reference, state)
            return state

        return update(self.db.transaction())
