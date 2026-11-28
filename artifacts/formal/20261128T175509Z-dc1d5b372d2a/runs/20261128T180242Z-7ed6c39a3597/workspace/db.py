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
