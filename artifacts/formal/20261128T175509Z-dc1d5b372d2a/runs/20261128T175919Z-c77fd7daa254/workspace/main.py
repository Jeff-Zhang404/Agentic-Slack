from contextlib import asynccontextmanager, closing
import os
from pathlib import Path
import sqlite3

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

if __package__:
    from .db import init_db
else:
    from db import init_db


# Store app reference after creation
_app_ref = None


def connect(database_path):
    """Open a connection with foreign-key enforcement. The caller closes it."""
    connection = sqlite3.connect(database_path)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def get_channel(channel_id):
    """Returns the saved channel with that ID, or None if the channel does not exist."""
    global _app_ref
    with closing(connect(_app_ref.state.database_path)) as connection:
        cursor = connection.execute(
            "SELECT id, name FROM channels WHERE id = ?",
            (channel_id,)
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return {"id": row[0], "name": row[1]}


def validate_message_content(content):
    """Returns True only if content is a string containing at least one non-whitespace character.
    Returns False for missing, null, non-string, empty, and whitespace-only values."""
    if not isinstance(content, str):
        return False
    if len(content.strip()) == 0:
        return False
    return True


def create_message(channel_id, content):
    """Takes an existing channel ID and validated content. Saves one row in messages
    and returns a dictionary containing the database-generated id, the channel_id, and the content."""
    global _app_ref
    with closing(connect(_app_ref.state.database_path)) as connection:
        cursor = connection.execute(
            "INSERT INTO messages (channel_id, content) VALUES (?, ?)",
            (channel_id, content)
        )
        connection.commit()
        message_id = cursor.lastrowid
        return {"id": message_id, "channel_id": channel_id, "content": content}


async def handle_post_message(request: Request, channel_id: str):
    """Handle POST /channels/{id}/messages. Validates channel ID, channel existence,
    and message content before creating a message."""
    # Validate channel_id is a positive integer
    try:
        channel_id_int = int(channel_id)
        if channel_id_int <= 0:
            return JSONResponse(status_code=400, content={"detail": "Invalid channel ID"})
    except ValueError:
        return JSONResponse(status_code=400, content={"detail": "Invalid channel ID"})
    
    # Check if channel exists
    channel = get_channel(channel_id_int)
    if channel is None:
        return JSONResponse(status_code=404, content={"detail": "Channel not found"})
    
    # Parse JSON body
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"detail": "Malformed JSON"})
    
    # Validate body is a dictionary/object
    if not isinstance(body, dict):
        return JSONResponse(status_code=400, content={"detail": "Invalid body"})
    
    # Get and validate content
    content = body.get("content")
    if not validate_message_content(content):
        return JSONResponse(status_code=400, content={"detail": "Invalid content"})
    
    # Create message and return 201
    message = create_message(channel_id_int, content)
    return JSONResponse(status_code=201, content=message)


def create_app(database_path: str | Path | None = None) -> FastAPI:
    """Create an app backed by a SQLite file initialized at startup."""
    global _app_ref
    
    if database_path is None:
        database_path = os.getenv("SLACK_DB_PATH", "slack.sqlite3")
    path = Path(database_path).resolve()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        init_db(application.state.database_path)
        yield

    app = FastAPI(lifespan=lifespan)
    app.state.database_path = path
    
    # Set the global reference
    _app_ref = app

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/channels", status_code=501)
    def post_channel():
        raise HTTPException(status_code=501, detail="Not implemented")

    @app.post("/channels/{id}/messages")
    async def post_message(request: Request, id: str):
        return await handle_post_message(request, id)

    return app


app = create_app()
