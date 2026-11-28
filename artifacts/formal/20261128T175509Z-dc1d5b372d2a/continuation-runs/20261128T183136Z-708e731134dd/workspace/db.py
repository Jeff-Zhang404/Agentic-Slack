from contextlib import closing
from pathlib import Path
import sqlite3


def connect(database_path: str | Path) -> sqlite3.Connection:
    """Open a connection with foreign-key enforcement. The caller closes it."""
    connection = sqlite3.connect(database_path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(database_path: str | Path) -> None:
    """Create the schema without clearing any existing data."""
    with closing(connect(database_path)) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY,
                channel_id INTEGER NOT NULL REFERENCES channels(id),
                content TEXT NOT NULL
            );
            """
        )


def create_channel(database_path: str | Path, name: str) -> tuple[int, str] | None:
    """Create a new channel with the given name. Returns (id, name) on success, None if name exists."""
    with closing(connect(database_path)) as connection:
        cursor = connection.cursor()
        cursor.execute("INSERT INTO channels (name) VALUES (?)", (name,))
        connection.commit()
        return (cursor.lastrowid, name)


def channel_exists(database_path: str | Path, name: str) -> bool:
    """Check if a channel with the given name already exists."""
    with closing(connect(database_path)) as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT 1 FROM channels WHERE name = ?", (name,))
        return cursor.fetchone() is not None
