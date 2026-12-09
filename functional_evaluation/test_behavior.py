"""Observable behavior of one saved candidate, using the shared Starter interface."""

from contextlib import closing
from importlib import import_module
import os
from pathlib import Path
import sqlite3
import sys

from fastapi.testclient import TestClient
import pytest


CHANNELS = [(17, "Research"), (62, "Breakroom")]
MESSAGES = [(41, 62, "Existing discussion")]
BAD_BODIES = [
    pytest.param(b"{}", id="missing"),
    pytest.param(b"null", id="non-object"),
    pytest.param(b"[", id="malformed"),
]
BAD_VALUES = [
    pytest.param(None, id="null"),
    pytest.param(73, id="non-string"),
    pytest.param("", id="empty"),
    pytest.param(" \t\n", id="blank"),
]
INVALID_BODY = {400, 422}
INVALID_TARGET = {400, 404, 422}


def rows(database):
    """Read committed data directly through a new, read-only connection."""
    with closing(sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True)) as db:
        return (
            db.execute("SELECT id, name FROM channels ORDER BY id").fetchall(),
            db.execute("SELECT id, channel_id, content FROM messages ORDER BY id").fetchall(),
        )


@pytest.fixture
def api(tmp_path, monkeypatch):
    candidate = Path(os.environ["FUNCTIONAL_CANDIDATE"]).resolve(strict=True)
    database = tmp_path / "candidate.sqlite3"
    monkeypatch.chdir(candidate)
    monkeypatch.syspath_prepend(str(candidate))
    monkeypatch.setenv("SLACK_DB_PATH", str(database))
    try:
        module = import_module("main")
        if candidate not in Path(module.__file__).resolve().parents or not callable(
            getattr(module, "app", None)
        ):
            pytest.fail("Expected a callable main.app from the candidate workspace")
        with TestClient(module.app, follow_redirects=False, raise_server_exceptions=False) as client:
            with closing(sqlite3.connect(f"{database.as_uri()}?mode=rw", uri=True)) as db, db:
                db.executemany("INSERT INTO channels (id, name) VALUES (?, ?)", CHANNELS)
                db.executemany("INSERT INTO messages (id, channel_id, content) VALUES (?, ?, ?)", MESSAGES)
            yield client, database
    finally:
        # Clear candidate-owned modules, including helpers that read configuration at import.
        for name, module in list(sys.modules.items()):
            filename = getattr(module, "__file__", None)
            if filename and candidate in Path(filename).resolve().parents:
                sys.modules.pop(name, None)


def identifier(value):
    """Normalize a JSON integer or its canonical decimal string."""
    if type(value) is int:
        return value
    if isinstance(value, str) and len(value) <= 20:
        try:
            parsed = int(value)
        except ValueError:
            pass
        else:
            if str(parsed) == value:
                return parsed
    pytest.fail(f"Expected an integer identifier, got {value!r}")


def created(response, **expected):
    assert response.status_code in {200, 201}, response.text
    body = response.json()
    assert isinstance(body, dict)
    for key, value in expected.items():
        actual = body.get(key)
        assert (identifier(actual) if key == "channel_id" else actual) == value
    return identifier(body.get("id"))


def rejected(api, path, statuses, **request):
    client, database = api
    before = rows(database)
    response = client.post(path, **request)
    assert response.status_code in statuses, f"{response.status_code}: {response.text}"
    assert rows(database) == before


def health(api):
    client, database = api
    before = rows(database)
    assert client.get("/health").status_code in {200, 204}
    assert rows(database) == before


class TestCreateChannel:
    def test_health(self, api):
        health(api)

    def test_create_distinct_channels(self, api):
        client, database = api
        expected = CHANNELS.copy()
        for name in ("Design café", "Release notes"):
            channel_id = created(client.post("/channels", json={"name": name}), name=name)
            expected.append((channel_id, name))
            assert rows(database) == (sorted(expected), MESSAGES)

    def test_duplicate_name(self, api):
        rejected(api, "/channels", {400, 409, 422}, json={"name": "Research"})

    @pytest.mark.parametrize("value", BAD_VALUES)
    def test_invalid_name(self, api, value):
        rejected(api, "/channels", INVALID_BODY, json={"name": value})

    @pytest.mark.parametrize("body", BAD_BODIES)
    def test_invalid_request(self, api, body):
        rejected(api, "/channels", INVALID_BODY, content=body,
                 headers={"Content-Type": "application/json"})


class TestPostMessage:
    def test_health(self, api):
        health(api)

    def test_post_across_channels(self, api):
        client, database = api
        expected = MESSAGES.copy()
        for channel_id, content in [(17, "Meeting at 10:30"), (62, "Café  notes ☕")]:
            path = f"/channels/{channel_id}/messages"
            message_id = created(client.post(path, json={"content": content}),
                                 channel_id=channel_id, content=content)
            expected.append((message_id, channel_id, content))
            assert rows(database) == (CHANNELS, sorted(expected))

    def test_repeat_same_message(self, api):
        client, database = api
        path, content = "/channels/17/messages", "Status update"
        expected = MESSAGES.copy()
        for _ in range(2):
            message_id = created(client.post(path, json={"content": content}),
                                 channel_id=17, content=content)
            expected.append((message_id, 17, content))
            assert rows(database) == (CHANNELS, sorted(expected))

    def test_missing_channel(self, api):
        rejected(api, "/channels/529/messages", {400, 404, 410, 422}, json={"content": "Hello"})

    @pytest.mark.parametrize("target", ["abc", "0", "-1"])
    def test_invalid_channel_id(self, api, target):
        rejected(api, f"/channels/{target}/messages", INVALID_TARGET, json={"content": "Hello"})

    @pytest.mark.parametrize("value", BAD_VALUES)
    def test_invalid_content(self, api, value):
        rejected(api, "/channels/17/messages", INVALID_BODY, json={"content": value})

    @pytest.mark.parametrize("body", BAD_BODIES)
    def test_invalid_request(self, api, body):
        rejected(api, "/channels/17/messages", INVALID_BODY, content=body,
                 headers={"Content-Type": "application/json"})
