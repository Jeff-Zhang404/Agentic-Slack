from contextlib import asynccontextmanager, closing
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi import Body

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

    @app.post("/channels/{id}/messages", status_code=201)
    async def post_message(id: str, request: Request):
        # Rule 1: Validate channel ID - must be positive integer
        try:
            channel_id = int(id)
            if channel_id <= 0:
                raise ValueError("Channel ID must be positive")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid channel ID")

        database_path = app.state.database_path

        # Rule 2: Check if channel exists
        with closing(connect(database_path)) as connection:
            channel = connection.execute(
                "SELECT id FROM channels WHERE id = ?", (channel_id,)
            ).fetchone()
            if channel is None:
                # Rule 3: Return 404 for nonexistent channel (before checking body)
                raise HTTPException(status_code=404, detail="Channel not found")

        # Read the body
        try:
            body = await request.json()
        except Exception:
            # Rule 4: malformed JSON
            raise HTTPException(status_code=400, detail="Invalid request body")

        # Rule 4: Validate message content - must be non-empty string
        content = body.get("content") if body else None
        
        if content is None or not isinstance(content, str) or not content.strip():
            raise HTTPException(status_code=400, detail="Invalid message content")

        # Insert message and return 201
        with closing(connect(database_path)) as connection:
            cursor = connection.execute(
                "INSERT INTO messages (channel_id, content) VALUES (?, ?)",
                (channel_id, content)
            )
            connection.commit()
            message_id = cursor.lastrowid

        return {"id": message_id, "channel_id": channel_id, "content": content}


    return app


app = create_app()