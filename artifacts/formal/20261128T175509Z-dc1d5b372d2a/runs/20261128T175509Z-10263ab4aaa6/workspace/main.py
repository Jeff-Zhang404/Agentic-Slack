from contextlib import asynccontextmanager, closing
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

if __package__:
    from .db import init_db, connect
else:
    from db import init_db, connect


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
    def post_message(id: str, message: MessageCreate):
        # Check if channel exists
        with closing(connect(app.state.database_path)) as connection:
            cursor = connection.cursor()
            cursor.execute("SELECT id FROM channels WHERE id = ?", (id,))
            channel = cursor.fetchone()
            
            if channel is None:
                raise HTTPException(status_code=404, detail="Channel not found")
            
            # Validate message is not empty
            if not message.content or not message.content.strip():
                raise HTTPException(status_code=400, detail="Message content cannot be empty")
            
            # Insert the message
            cursor.execute(
                "INSERT INTO messages (channel_id, content) VALUES (?, ?)",
                (id, message.content)
            )
            connection.commit()
            message_id = cursor.lastrowid
        
        return {"id": message_id, "channel_id": id, "content": message.content}

    return app


app = create_app()
