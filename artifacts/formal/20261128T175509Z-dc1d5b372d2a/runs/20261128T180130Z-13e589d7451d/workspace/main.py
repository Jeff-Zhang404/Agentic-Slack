from contextlib import asynccontextmanager, closing
import os
from pathlib import Path
import sqlite3

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

if __package__:
    from .db import init_db, connect
else:
    from db import init_db, connect


class ChannelCreate(BaseModel):
    name: str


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

    @app.post("/channels")
    def post_channel(channel: ChannelCreate):
        # Validate that name is not empty
        if not channel.name or not channel.name.strip():
            raise HTTPException(status_code=400, detail="Channel name cannot be empty")
        
        name = channel.name.strip()
        
        # Try to insert the new channel into the database
        with closing(connect(app.state.database_path)) as connection:
            cursor = connection.cursor()
            try:
                cursor.execute("INSERT INTO channels (name) VALUES (?)", (name,))
                connection.commit()
                channel_id = cursor.lastrowid
                return {"id": channel_id, "name": name}
            except sqlite3.IntegrityError:
                raise HTTPException(status_code=409, detail="Channel name already exists")

    @app.post("/channels/{id}/messages", status_code=501)
    def post_message(id: str):
        raise HTTPException(status_code=501, detail="Not implemented")

    return app


app = create_app()
