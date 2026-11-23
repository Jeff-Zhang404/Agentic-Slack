from contextlib import closing
import sqlite3

import pytest

from starter_app.db import connect, init_db


def test_schema_initialization_is_idempotent(tmp_path):
    path = tmp_path / "starter.sqlite3"
    init_db(path)
    with closing(connect(path)) as connection, connection:
        channel_id = connection.execute(
            "INSERT INTO channels (name) VALUES (?)", ("example",)
        ).lastrowid

    init_db(path)
    with closing(connect(path)) as connection:
        for table, columns in (
            ("channels", ["id", "name"]),
            ("messages", ["id", "channel_id", "content"]),
        ):
            assert [
                row[1] for row in connection.execute(f"PRAGMA table_info({table})")
            ] == columns
        assert connection.execute("SELECT id, name FROM channels").fetchall() == [
            (channel_id, "example")
        ]
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO channels (name) VALUES ('example')")
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO messages (channel_id, content) VALUES (?, ?)",
                (channel_id + 1, "orphan"),
            )


def test_database_paths_keep_state_separate(tmp_path):
    first = tmp_path / "first.sqlite3"
    second = tmp_path / "second.sqlite3"
    init_db(first)
    init_db(second)
    with closing(connect(first)) as connection, connection:
        connection.execute("INSERT INTO channels (name) VALUES ('example')")
    with closing(connect(second)) as connection:
        assert connection.execute("SELECT name FROM channels").fetchall() == []
