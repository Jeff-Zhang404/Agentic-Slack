from contextlib import asynccontextmanager, closing
import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request

if __package__:
    from .db import init_db, connect
else:
    from db import init_db, connect


def create_app(database_path: str | Path | None = None) -> FastAPI:
    """Create an app backed by a SQLite file initialized at startup."""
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

    def get_channel(channel_id: int):
        """Returns the saved channel with that ID, or None if not found."""
        with closing(connect(app.state.database_path)) as connection:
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
        """Takes an existing channel ID and validated content. Saves one row in messages and returns a dictionary."""
        with closing(connect(app.state.database_path)) as connection:
            cursor = connection.execute(
                "INSERT INTO messages (channel_id, content) VALUES (?, ?)",
                (channel_id, content)
            )
            connection.commit()
            message_id = cursor.lastrowid
            return {"id": message_id, "channel_id": channel_id, "content": content}

    @app.post("/channels/{id}/messages", status_code=201)
    async def handle_post_message(request: Request, id: str):
        """Handle POST /channels/{id}/messages"""
        # Validate channel_id is a positive integer
        try:
            channel_id = int(id)
            if channel_id <= 0:
                raise HTTPException(status_code=400, detail="Invalid channel ID")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid channel ID")

        # Look up the channel - return 404 if it does not exist
        channel = get_channel(channel_id)
        if channel is None:
            raise HTTPException(status_code=404, detail="Channel not found")

        # Parse JSON body
        try:
            body = await request.json()
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid JSON body")

        # Validate body is an object
        if not isinstance(body, dict):
            raise HTTPException(status_code=400, detail="Invalid JSON body")

        # Validate content
        content = body.get("content")
        if not validate_message_content(content):
            raise HTTPException(status_code=400, detail="Invalid content")

        # Create the message
        message = create_message(channel_id, content)
        return message

    return app


app = create_app()
