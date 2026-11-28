from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

if __package__:
    from .db import init_db, connect, get_channel, add_message
else:
    from db import init_db, connect, get_channel, add_message


class MessageCreate(BaseModel):
    content: str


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

    @app.post("/channels/{id}/messages")
    def post_message(id: int, message: MessageCreate):
        # Validate content is not empty
        if not message.content or not message.content.strip():
            raise HTTPException(status_code=400, detail="Message content cannot be empty")

        # Check if channel exists
        with connect(app.state.database_path) as connection:
            if not get_channel(connection, id):
                raise HTTPException(status_code=404, detail="Channel not found")

            # Add the message
            message_id = add_message(connection, id, message.content.strip())

        return {"id": message_id, "channel_id": id, "content": message.content.strip()}

    return app


app = create_app()
