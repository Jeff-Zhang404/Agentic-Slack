from contextlib import asynccontextmanager, closing
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

if __package__:
    from .db import init_db, connect
else:
    from db import init_db, connect


app_state = None


def set_app_state(state):
    """Set the global app state for database access."""
    global app_state
    app_state = state


def get_channel(channel_id: int):
    """Returns the saved channel with that ID, or None if the channel does not exist."""
    global app_state
    with closing(connect(app_state.database_path)) as connection:
        cursor = connection.execute(
            "SELECT id, name FROM channels WHERE id = ?", (channel_id,)
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return {"id": row[0], "name": row[1]}


def validate_message_content(content) -> bool:
    """Returns True only if content is a string containing at least one non-whitespace character."""
    if not isinstance(content, str):
        return False
    return len(content.strip()) > 0


def create_message(channel_id: int, content: str):
    """Takes an existing channel ID and validated content. Saves one row in messages and returns a dictionary containing the database-generated id, the channel_id, and the content."""
    global app_state
    with closing(connect(app_state.database_path)) as connection, connection:
        cursor = connection.execute(
            "INSERT INTO messages (channel_id, content) VALUES (?, ?)",
            (channel_id, content)
        )
        message_id = cursor.lastrowid
        return {"id": message_id, "channel_id": channel_id, "content": content}


async def handle_post_message(request: Request, channel_id: str):
    """Handler for POST /channels/{id}/messages."""
    # Validate path ID - must be a positive integer
    try:
        channel_id_int = int(channel_id)
        if channel_id_int <= 0:
            return JSONResponse(status_code=400, content={"detail": "Invalid channel ID"})
    except ValueError:
        return JSONResponse(status_code=400, content={"detail": "Invalid channel ID"})

    # Look up the channel
    channel = get_channel(channel_id_int)
    if channel is None:
        return JSONResponse(status_code=404, content={"detail": "Channel not found"})

    # Parse JSON body
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"detail": "Malformed JSON"})

    # Validate body is an object
    if not isinstance(body, dict):
        return JSONResponse(status_code=400, content={"detail": "Invalid body"})

    # Validate content
    content = body.get("content")
    if not validate_message_content(content):
        return JSONResponse(status_code=400, content={"detail": "Invalid content"})

    # Create message
    message = create_message(channel_id_int, content)
    return JSONResponse(status_code=201, content=message)


def create_app(database_path: str | Path | None = None) -> FastAPI:
    """Create an app backed by a SQLite file initialized at startup."""
    if database_path is None:
        database_path = os.getenv("SLACK_DB_PATH", "slack.sqlite3")
    path = Path(database_path).resolve()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        init_db(application.state.database_path)
        set_app_state(application.state)
        yield

    app = FastAPI(lifespan=lifespan)
    app.state.database_path = path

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
