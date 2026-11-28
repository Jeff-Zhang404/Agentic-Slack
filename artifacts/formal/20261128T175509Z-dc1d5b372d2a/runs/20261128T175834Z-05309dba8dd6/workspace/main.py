from contextlib import asynccontextmanager, closing
import os
from pathlib import Path

import sqlite3

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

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

    class ChannelCreate(BaseModel):
        name: str

    @app.post("/channels")
    def post_channel(request: Request, channel: ChannelCreate):
        # Validate name is not empty
        if not channel.name or not channel.name.strip():
            raise HTTPException(status_code=400, detail="Channel name cannot be empty")
        
        # Get the database path from app state
        with closing(connect(request.app.state.database_path)) as connection:
            cursor = connection.cursor()
            try:
                cursor.execute("INSERT INTO channels (name) VALUES (?)", (channel.name.strip(),))
                connection.commit()
                new_id = cursor.lastrowid
                return {"id": new_id, "name": channel.name.strip()}
            except sqlite3.IntegrityError:
                raise HTTPException(status_code=409, detail="Channel name already exists")

    @app.post("/channels/{id}/messages", status_code=501)
    def post_message(id: str):
        raise HTTPException(status_code=501, detail="Not implemented")

    return app


app = create_app()
