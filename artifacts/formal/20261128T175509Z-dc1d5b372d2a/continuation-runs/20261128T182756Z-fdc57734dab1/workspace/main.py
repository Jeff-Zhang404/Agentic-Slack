from contextlib import asynccontextmanager, closing
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from db import connect, init_db


class ChannelCreate(BaseModel):
    name: str


class ChannelResponse(BaseModel):
    id: int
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

    @app.post("/channels", status_code=201, response_model=ChannelResponse)
    def post_channel(channel_data: ChannelCreate):
        # Validate name is not empty
        if not channel_data.name or not channel_data.name.strip():
            raise HTTPException(status_code=400, detail="Channel name cannot be empty")
        
        name = channel_data.name.strip()
        
        # Connect to database and try to insert
        with closing(connect(app.state.database_path)) as connection:
            cursor = connection.cursor()
            
            # Check if channel with this name already exists
            cursor.execute("SELECT id, name FROM channels WHERE name = ?", (name,))
            existing = cursor.fetchone()
            
            if existing:
                raise HTTPException(status_code=409, detail="Channel name already exists")
            
            # Insert the new channel
            cursor.execute("INSERT INTO channels (name) VALUES (?)", (name,))
            connection.commit()
            
            # Get the generated ID
            channel_id = cursor.lastrowid
            
            return ChannelResponse(id=channel_id, name=name)

    @app.post("/channels/{id}/messages", status_code=501)
    def post_message(id: str):
        raise HTTPException(status_code=501, detail="Not implemented")

    return app


app = create_app()
