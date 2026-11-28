from contextlib import closing
from pathlib import Path
import sqlite3


def get_channel(connection: sqlite3.Connection, channel_id: int) -> bool:
    """Check if a channel exists."""
    cursor = connection.execute(
        "SELECT 1 FROM channels WHERE id = ?", (channel_id,)
    )
    return cursor.fetchone() is not None


def add_message(connection: sqlite3.Connection, channel_id: int, content: str) -> int:
    """Add a message to a channel. Returns the message ID."""
    cursor = connection.execute(
        "INSERT INTO messages (channel_id, content) VALUES (?, ?)",
        (channel_id, content)
    )
    connection.commit()
    return cursor.lastrowid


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
