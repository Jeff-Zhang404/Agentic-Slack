from contextlib import closing
from importlib import import_module
import sqlite3
import sys

import pytest
from fastapi.testclient import TestClient

@pytest.fixture
def message_api(tmp_path, monkeypatch):
    database = tmp_path / "messages.sqlite3"
    monkeypatch.setenv("SLACK_DB_PATH", str(database))
    # The candidate may resolve its database path at import time.
    monkeypatch.delitem(sys.modules, "main", raising=False)
    try:
        with TestClient(import_module("main").app) as client:
            with closing(sqlite3.connect(database)) as connection, connection:
                connection.executemany(
                    "INSERT INTO channels (id, name) VALUES (?, ?)",
                    [(1, "other"), (2, "target")],
                )
                connection.execute(
                    "INSERT INTO messages (channel_id, content) VALUES (?, ?)",
                    (1, "existing message"),
                )
            yield client, database
    finally:
        sys.modules.pop("main", None)


def test_health_is_preserved(message_api):
    client, _ = message_api
    assert client.get("/health").status_code == 200


def database_rows(database):
    with closing(sqlite3.connect(database)) as connection:
        channels = connection.execute(
            "SELECT id, name FROM channels ORDER BY id"
        ).fetchall()
        messages = connection.execute(
            "SELECT id, channel_id, content FROM messages ORDER BY id"
        ).fetchall()
    return channels, messages


def test_post_message_in_existing_channel(message_api):
    client, database = message_api
    channels_before, messages_before = database_rows(database)

    response = client.post("/channels/2/messages", json={"content": " hello "})

    assert response.status_code == 201
    body = response.json()
    assert type(body["id"]) is int
    assert type(body["channel_id"]) is int
    assert body["channel_id"] == 2
    assert body["content"] == " hello "
    channels, messages = database_rows(database)
    assert channels == channels_before
    assert messages == sorted([*messages_before, (body["id"], 2, " hello ")])


@pytest.mark.parametrize("channel_id", ["abc", "0", "-1"])
@pytest.mark.parametrize("raw_body", ['{"content":"hello"}', "{", "[1]"])
def test_invalid_channel_id_is_rejected_without_writes(message_api, channel_id, raw_body):
    """Validate the URL ID before parsing any valid or invalid request body."""
    client, database = message_api
    before = database_rows(database)

    response = client.post(
        f"/channels/{channel_id}/messages", content=raw_body,
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 400
    assert database_rows(database) == before


@pytest.mark.parametrize(
    "request_body",
    [
        pytest.param({"json": {"content": "hello"}}, id="valid"),
        pytest.param({"json": {}}, id="missing-content"),
        pytest.param({"json": {"content": None}}, id="null-content"),
        pytest.param({"json": {"content": ""}}, id="empty-content"),
        pytest.param(
            {"content": "{", "headers": {"Content-Type": "application/json"}},
            id="malformed-json",
        ),
        pytest.param({"json": [1]}, id="array-body"),
        pytest.param({"json": "hello"}, id="string-body"),
        pytest.param({"json": 42}, id="number-body"),
        pytest.param(
            {"content": "null", "headers": {"Content-Type": "application/json"}},
            id="null-body",
        ),
        pytest.param({"json": True}, id="boolean-body"),
    ],
)
def test_nonexistent_channel_takes_precedence_over_body(message_api, request_body):
    client, database = message_api
    before = database_rows(database)

    response = client.post("/channels/999/messages", **request_body)

    assert response.status_code == 404
    assert database_rows(database) == before


@pytest.mark.parametrize(
    "request_body",
    [
        pytest.param({"json": {}}, id="missing"),
        pytest.param({"json": {"content": None}}, id="null"),
        pytest.param({"json": {"content": 42}}, id="non-string"),
        pytest.param({"json": {"content": ""}}, id="empty"),
        pytest.param({"json": {"content": " \t\n"}}, id="whitespace"),
        pytest.param(
            {"content": "{", "headers": {"Content-Type": "application/json"}},
            id="malformed-json",
        ),
        pytest.param({"json": [1]}, id="array-body"),
        pytest.param({"json": "hello"}, id="string-body"),
        pytest.param({"json": 42}, id="number-body"),
        pytest.param(
            {"content": "null", "headers": {"Content-Type": "application/json"}},
            id="null-body",
        ),
        pytest.param({"json": True}, id="boolean-body"),
    ],
)
def test_invalid_content_is_rejected_without_writes(message_api, request_body):
    client, database = message_api
    before = database_rows(database)

    response = client.post("/channels/2/messages", **request_body)

    assert response.status_code == 400
    assert database_rows(database) == before
