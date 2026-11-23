from contextlib import closing

from fastapi import FastAPI
from fastapi.testclient import TestClient

from starter_app.db import connect
from starter_app.main import app, create_app


def test_app_is_importable():
    assert isinstance(app, FastAPI)


def test_startup_and_health(tmp_path, monkeypatch):
    path = tmp_path / "configured.sqlite3"
    monkeypatch.setenv("SLACK_DB_PATH", str(path))
    application = create_app()
    assert not path.exists()

    with TestClient(application) as client:
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        with closing(connect(path)) as connection:
            assert connection.execute("SELECT id FROM channels").fetchall() == []
            assert connection.execute("SELECT id FROM messages").fetchall() == []


def test_task_routes_are_placeholders(tmp_path):
    path = tmp_path / "starter.sqlite3"
    with TestClient(create_app(path)) as client:
        with closing(connect(path)) as connection, connection:
            channel_id = connection.execute(
                "INSERT INTO channels (name) VALUES (?)", ("existing",)
            ).lastrowid

        assert client.post("/channels", json={"name": "general"}).status_code == 501
        assert client.post(
            f"/channels/{channel_id}/messages", json={"content": "hello"}
        ).status_code == 501

        with closing(connect(path)) as connection:
            assert connection.execute("SELECT name FROM channels").fetchall() == [
                ("existing",)
            ]
            assert connection.execute("SELECT id FROM messages").fetchall() == []
