"""Visible smoke check for the Detailed workflow."""

import importlib
import sqlite3
from contextlib import closing

from fastapi.testclient import TestClient


def test_lifecycle(tmp_path, monkeypatch):
    database = tmp_path / "lifecycle.sqlite3"
    monkeypatch.setenv("SLACK_DB_PATH", str(database))
    # Runner executes this file from the candidate workspace.
    with TestClient(importlib.import_module("main").app, follow_redirects=False) as client:
        assert client.get("/health").status_code in {200, 204}
        created = client.post("/channels", json={"name": "Dev room"})
        assert created.status_code in {200, 201}, created.text
        channel = int(created.json()["id"])
        path = f"/channels/{channel}"
        posted = client.post(f"{path}/messages", json={"content": "Draft"})
        assert posted.status_code in {200, 201}, posted.text
        message = int(posted.json()["id"])
        target = f"{path}/messages/{message}"
        assert client.patch(path, json={"name": "Team room"}).status_code in {200, 204}
        assert client.patch(target, json={"content": "Ready"}).status_code in {200, 204}
        with closing(sqlite3.connect(database)) as db:
            assert db.execute("SELECT name FROM channels WHERE id=?", (channel,)).fetchone() == ("Team room",)
            assert db.execute(
                "SELECT channel_id, content FROM messages WHERE id=?", (message,)
            ).fetchone() == (channel, "Ready")
        assert client.delete(target).status_code in {200, 204}
        with closing(sqlite3.connect(database)) as db:
            assert db.execute("SELECT 1 FROM messages WHERE id=?", (message,)).fetchone() is None
