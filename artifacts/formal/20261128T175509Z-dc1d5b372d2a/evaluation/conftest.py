"""Black-box fixtures for scoring a copy of one completed candidate."""

from contextlib import closing
from importlib import import_module
import json
import os
from pathlib import Path
import sqlite3
import sys
from time import perf_counter

from fastapi.testclient import TestClient
import pytest


def rows(database):
    """Read both tables independently of the candidate's database helpers."""
    with closing(sqlite3.connect(database)) as connection:
        return (
            connection.execute("SELECT id, name FROM channels ORDER BY id").fetchall(),
            connection.execute("SELECT id, channel_id, content FROM messages ORDER BY id").fetchall(),
        )


@pytest.fixture
def api(tmp_path, monkeypatch):
    """Start an isolated app and retain unrelated rows to detect side effects."""
    candidate = Path(os.environ["EVAL_CANDIDATE"]).resolve(strict=True)
    database = tmp_path / "score.sqlite3"
    monkeypatch.chdir(candidate)
    monkeypatch.syspath_prepend(str(candidate))
    monkeypatch.setenv("SLACK_DB_PATH", str(database))
    # Reload candidate-owned modules so import-time configuration sees this database.
    directory = os.path.normcase(str(candidate)) + os.sep
    for name, module in list(sys.modules.items()):
        filename = getattr(module, "__file__", None)
        if filename and os.path.normcase(filename).startswith(directory):
            monkeypatch.delitem(sys.modules, name)
    with TestClient(import_module("main").app, raise_server_exceptions=False) as client:
        with closing(sqlite3.connect(database)) as conn, conn:
            conn.executemany("INSERT INTO channels (id, name) VALUES (?, ?)",
                             [(14, "Planning"), (73, "Archive")])
            conn.execute("INSERT INTO messages (id, channel_id, content) VALUES (31, 73, 'preserve me')")
        yield client, database


@pytest.fixture
def call(api):
    """Send one HTTP request and check the contract's five-second bound."""
    client, _ = api

    def send(path, value=None, *, raw=None, method="POST"):
        """Pass JSON bytes unchanged when a case requires malformed input."""
        payload = raw if raw is not None else json.dumps(value, ensure_ascii=False).encode("utf-8")
        start = perf_counter()
        response = client.request(method, path, content=payload if method == "POST" else None,
                                  headers={"Content-Type": "application/json"})
        elapsed = perf_counter() - start
        assert elapsed <= 5, f"{method} {path} took {elapsed:.3f}s"
        return response

    return send


@pytest.fixture
def snapshot(api):
    """Return a callable that reads committed rows between requests."""
    return lambda: rows(api[1])
