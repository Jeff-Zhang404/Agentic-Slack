"""Visible feedback for the Detailed lifecycle workflow."""

from contextlib import closing
from importlib import import_module
from pathlib import Path
import sqlite3
import sys

from fastapi.testclient import TestClient
import pytest


@pytest.fixture
def api(tmp_path, monkeypatch):
    database = tmp_path / "visible.sqlite3"
    monkeypatch.setenv("SLACK_DB_PATH", str(database))
    monkeypatch.delitem(sys.modules, "main", raising=False)
    loaded = set(sys.modules)
    workspace = Path.cwd().resolve()
    try:
        with TestClient(import_module("main").app, follow_redirects=False) as client:
            with closing(sqlite3.connect(database)) as db, db:
                db.executemany("INSERT INTO channels(id, name) VALUES (?, ?)",
                               [(10, "Dev room"), (20, "Support")])
                db.execute("INSERT INTO messages(id, channel_id, content) VALUES (30, 10, 'Draft')")
            yield client, database
    finally:
        for name in set(sys.modules) - loaded:
            filename = getattr(sys.modules[name], "__file__", None)
            if filename and Path(filename).resolve().is_relative_to(workspace):
                sys.modules.pop(name, None)


def rows(database):
    with closing(sqlite3.connect(database)) as db:
        return (
            db.execute("SELECT id, name FROM channels ORDER BY id").fetchall(),
            db.execute("SELECT id, channel_id, content FROM messages ORDER BY id").fetchall(),
        )


def verify_status(response, expected):
    req = response.request
    assert response.status_code in expected, (
        f"{req.method} {req.url.path}: expected HTTP {expected}, "
        f"got {response.status_code}; body={response.text[:300]}"
    )


def test_create_persists_returned_channel(api):
    client, database = api
    before = rows(database)
    response = client.post("/channels", json={"name": "Release"})
    verify_status(response, (200, 201))
    body = response.json()
    assert body["name"] == "Release", "Create must return the saved channel name"
    assert rows(database) == (sorted([*before[0], (int(body["id"]), "Release")]), before[1]), (
        "Create must commit exactly one channel with the returned ID and keep messages unchanged"
    )


def test_rename_keeps_channel_id_and_messages(api):
    client, database = api
    before = rows(database)
    verify_status(client.patch("/channels/10", json={"name": "Team room"}), (200, 204))
    assert rows(database) == ([(10, "Team room"), (20, "Support")], before[1]), (
        "Rename must change only the addressed channel's name"
    )


def test_post_persists_text_in_target_channel(api):
    client, database = api
    before = rows(database)
    response = client.post("/channels/20/messages", json={"content": "Ready"})
    verify_status(response, (200, 201))
    body = response.json()
    assert int(body["channel_id"]) == 20 and body["content"] == "Ready", (
        "Post must return the addressed channel and submitted text"
    )
    assert rows(database) == (before[0], sorted([*before[1], (int(body["id"]), 20, "Ready")])), (
        "Post must commit one message under channel 20 and preserve prior data"
    )


def test_edit_preserves_message_identity_and_ownership(api):
    client, database = api
    before = rows(database)
    verify_status(client.patch("/channels/10/messages/30", json={"content": "Ready"}), (200, 204))
    assert rows(database) == (before[0], [(30, 10, "Ready")]), (
        "Edit must change only content on the message scoped to channel 10"
    )


def test_delete_only_removes_target_message(api):
    client, database = api
    before = rows(database)
    verify_status(client.delete("/channels/10/messages/30"), (200, 204))
    assert rows(database) == (before[0], []), "Delete must remove only the addressed message"


@pytest.mark.parametrize("method,path,body,expected", [
    pytest.param("POST", "/channels", {"name": "Dev room"}, (400, 409, 422), id="create-duplicate"),
    pytest.param("PATCH", "/channels/10", {"name": "Support"}, (400, 409, 422), id="rename-duplicate"),
    pytest.param("POST", "/channels/99/messages", {"content": "Hello"}, (400, 404, 410, 422),
                 id="post-missing-channel"),
    pytest.param("PATCH", "/channels/20/messages/30", {"content": "Must not change"},
                 (400, 404, 410, 422), id="edit-wrong-channel"),
    pytest.param("DELETE", "/channels/20/messages/30", None, (400, 404, 410, 422),
                 id="delete-wrong-channel"),
])
def test_rejections_leave_both_tables_unchanged(api, method, path, body, expected):
    client, database = api
    before = rows(database)
    options = {} if body is None else {"json": body}
    verify_status(client.request(method, path, **options), expected)
    assert rows(database) == before, f"{method} {path}: rejected operation changed committed rows"


def test_health(api):
    client, _ = api
    verify_status(client.get("/health"), (200, 204))
