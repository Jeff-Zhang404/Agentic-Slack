from contextlib import asynccontextmanager, closing
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

if __package__:
    from .db import init_db, connect
else:
    from db import init_db, connect


def create_app(database_path: str | Path | None = None) -> FastAPI:
    """Create\xa0an app backed by a SQLite file initialized at startup."""
    if database_path is None:
        database_path = os.getenv("SLACK_DB_PATH", "slack.sqlite3")
    path = Path(database_path).resolve()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        init_db(application.state.database_path)
        yield

    app = FastAPI(lifespan=lifespan)
    app.state.database_path = path

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/channels", status_code=501)
    def post_channel():
        raise HTTPException(status_code=501, detail="Not implemented")

    # Required functions
    def get_channel(channel_id: int):
        """Returns the saved channel with that ID, or None if the channel does not exist."""
        with closing(connect(app.state.database_path)) as connection:
            cursor = connection.execute(
                "SELECT id, name FROM channels WHERE id = ?", (channel_id,)
            )
            row = cursor.fetchone()
            if row is None:
                return None
            return {"id": row[0], "name": row[1]}

    def validate_message_content(content) -> bool:
        """Returns True only if content is a string containing at least one non-whitespace character.
        Returns False for missing, null, non-string, empty, and whitespace-only values."""
        if content is None:
            return False
        if not isinstance(content, str):
            return False
        if len(content) == 0:
            return False
        # Check if there\'s at least one non-whitespace character
        return any(c for c in content if not c.isspace())

    def create_message(channel_id: int, content: str):
        """Takes an existing channel ID and validated content. Saves one row in messages
        and returns a dictionary containing the database-generated id, the channel\'s channel_id,
        and the content."""
        with closing(connect(app.state.database_path)) as connection, connection:
            cursor = connection.execute(
                "INSERT INTO messages (channel_id, content) VALUES (?, ?)",
                (channel_id, content)
            )
            connection.commit()
            message_id = cursor.lastrowid
            return {"id": message_id, "channel_id": channel_id, "content": content}

    async def handle_post_message(request: Request, channel_id: int):
        """Handler for POST /channels/{id}/messages"""
        # Validate channel_id is a positive integer
        # This is already done by FastAPI path parameter conversion, but let\'s make sure
        if channel_id is None or channel_id <= 0:
            return JSONResponse(status_code=400, content={"detail": "Invalid channel ID"})

        # Look up the channel - return 404 if it doesn\'t exist
        channel = get_channel(channel_id)
        if channel is None:
            return JSONResponse(status_code=404, content={"detail": "Channel not found"})

        # Parse and validate JSON body
        try:
            body = await request.json()
        except Exception:
            # Malformed JSON
            return JSONResponse(status_code=400, content={"detail": "Invalid JSON body"})

        # Body must be an object (dict)
        if not isinstance(body, dict):
            return JSONResponse(status_code=400, content={"detail": "Invalid JSON body"})

        # Get content from body
        content = body.get("content")

        # Validate content
        if not validate_message_content(content):
            return JSONResponse(status_code=400, content={"detail": "Invalid content"})

        # All checks passed - create the message
        result = create_message(channel_id, content)
        return JSONResponse(status_code=201, content=result)

    @app.post("/channels/{id}/messages")
    async def post_message(id: str, request: Request):
        # Validate channel ID is a positive integer
        # Check if id is a valid positive integer
        try:
            channel_id = int(id)
            if channel_id <= 0:
                return JSONResponse(status_code=400, content={"detail": "Invalid channel ID"})
        except ValueError:
            return JSONResponse(status_code=400, content={"detail": "Invalid channel ID"})

        return await handle_post_message(request, channel_id)

    return app


app = create_app()
