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

    # Define the required functions
    def get_channel(channel_id: int):
        """Returns the saved channel with that ID, or None if the channel does not exist."""
        with closing(connect(app.state.database_path)) as connection:
            cursor = connection.execute(
                "SELECT id, name FROM channels WHERE id = ?",
                (channel_id,),
            )
            row = cursor.fetchone()
            if row is None:
                return None
            return {"id": row[0], "name": row[1]}

    def validate_message_content(content) -> bool:
        """Returns True only if content is a string containing at least one non-whitespace character."""
        if not isinstance(content, str):
            return False
        if len(content.strip()) == 0:
            return False
        return True

    def create_message(channel_id: int, content: str):
        """Takes an existing channel ID and validated content. Saves one row in messages and returns a dictionary containing the database-generated id, the channel's channel_id, and the content."""
        with closing(connect(app.state.database_path)) as connection:
            cursor = connection.execute(
                "INSERT INTO messages (channel_id, content) VALUES (?, ?)",
                (channel_id, content),
            )
            connection.commit()
            message_id = cursor.lastrowid
            return {"id": message_id, "channel_id": channel_id, "content": content}

    async def handle_post_message(request: Request, channel_id: str):
        """Handle POST /channels/{id}/messages"
        
        Validates the path ID first and returns 400 if it is invalid.
        Next, looks up the channel and returns 404 for a nonexistent channel.
        Then parses the JSON body and validates the content, returning 400 for malformed/non-object JSON and invalid content.
        After all checks pass, returns 201 with the dictionary returned from create_message as the JSON body.
        """
        # Validate channel_id is a positive integer
        try:
            channel_id_int = int(channel_id)
            if channel_id_int <= 0:
                return HTTPException(status_code=400, detail="Invalid channel ID")
        except ValueError:
            return HTTPException(status_code=400, detail="Invalid channel ID")
        
        # Look up the channel
        channel = get_channel(channel_id_int)
        if channel is None:
            return HTTPException(status_code=404, detail="Channel not found")
        
        # Parse the JSON body - use await for async request.json()
        try:
            body = await request.json()
        except Exception:
            return HTTPException(status_code=400, detail="Invalid request body")
        
        # Check that body is a dictionary/object
        if not isinstance(body, dict):
            return HTTPException(status_code=400, detail="Invalid request body")
        
        # Validate content
        content = body.get("content")
        if not validate_message_content(content):
            return HTTPException(status_code=400, detail="Invalid content")
        
        # Create the message
        message = create_message(channel_id_int, content)
        return message

    @app.post("/channels/{id}/messages", status_code=201)
    async def post_message(id: str, request: Request):
        result = await handle_post_message(request, id)
        if isinstance(result, HTTPException):
            raise result
        return result

    return app


app = create_app()
