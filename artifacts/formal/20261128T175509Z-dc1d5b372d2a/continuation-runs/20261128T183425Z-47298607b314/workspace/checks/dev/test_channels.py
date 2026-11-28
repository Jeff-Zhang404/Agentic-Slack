from contextlib import closing
from importlib import import_module
import sqlite3
import sys

import pytest
from fastapi.testclient import TestClient

@pytest.fixture
def channel_api(tmp_path, monkeypatch):
    database = tmp_path / "channels.sqlite3"
    monkeypatch.setenv("SLACK_DB_PATH", str(database))
    # The candidate may resolve its database path at import time.
    monkeypatch.delitem(sys.modules, "main", raising=False)
    try:
        with TestClient(import_module("main").app) as client:
            with closing(sqlite3.connect(database)) as connection:
                connection.execute("SELECT id, name FROM channels")
            yield client, database
    finally:
        sys.modules.pop("main", None)


def test_health_is_preserved(channel_api):
    client, _ = channel_api
    assert client.get("/health").status_code == 200


def database_rows(database):
    with closing(sqlite3.connect(database)) as connection:
        channels = connection.execute("SELECT id, name FROM channels ORDER BY id").fetchall()
        messages = connection.execute(
            "SELECT id, channel_id, content FROM messages ORDER BY id"
        ).fetchall()
    return channels, messages


def seed_channel(database, name):
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute("INSERT INTO channels (name) VALUES (?)", (name,))


def test_create_channel(channel_api):
    client, database = channel_api
    response = client.post("/channels", json={"name": " general "})

    assert response.status_code == 201
    body = response.json()
    assert type(body["id"]) is int
    assert body["name"] == " general "
    assert database_rows(database) == ([(body["id"], " general ")], [])


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({}, id="missing"),
        pytest.param({"name": None}, id="null"),
        pytest.param({"name": 42}, id="non-string"),
        pytest.param({"name": ""}, id="empty"),
        pytest.param({"name": " \t\n"}, id="whitespace"),
    ],
)
def test_invalid_name_is_rejected_without_writes(channel_api, payload):
    client, database = channel_api
    seed_channel(database, "existing")
    before = database_rows(database)

    response = client.post("/channels", json=payload)

    assert response.status_code == 400
    assert database_rows(database) == before


def test_duplicate_name_is_rejected_without_writes(channel_api):
    client, database = channel_api
    seed_channel(database, "general")
    before = database_rows(database)

    response = client.post("/channels", json={"name": "general"})

    assert response.status_code == 409
    assert database_rows(database) == before


def test_channel_names_are_case_sensitive(channel_api):
    client, database = channel_api
    seed_channel(database, "general")
    channels_before, messages_before = database_rows(database)

    response = client.post("/channels", json={"name": "General"})

    assert response.status_code == 201
    body = response.json()
    assert type(body["id"]) is int
    assert body["name"] == "General"
    assert database_rows(database) == (
        sorted([*channels_before, (body["id"], "General")]),
        messages_before,
    )


@pytest.mark.parametrize("raw_body", ["{", "[1]", '"general"', "42", "null", "true"])
def test_invalid_json_body_is_rejected_without_writes(channel_api, raw_body):
    """Reject malformed or non-object JSON before any database write."""
    client, database = channel_api
    seed_channel(database, "existing")
    before = database_rows(database)

    response = client.post(
        "/channels", content=raw_body, headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 400
    assert database_rows(database) == before
