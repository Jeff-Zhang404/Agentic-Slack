from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException

if __package__:
    from .db import init_db, create_channel, channel_exists
else:
    from db import init_db, create_channel, channel_exists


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

    @app.post("/channels", status_code=201)
    def post_channel(request: dict):
        name = request.get("name")
        if name is None:
            name = ""
        elif not isinstance(name, str):
            name = str(name)
        name = name.strip()
        if not name:
            raise HTTPException(status_code=400, detail="Channel name cannot be empty")
        if channel_exists(app.state.database_path, name):
            raise HTTPException(status_code=409, detail="Channel already exists")
        channel_id, channel_name = create_channel(app.state.database_path, name)
        return {"id": channel_id, "name": channel_name}

    @app.post("/channels/{id}/messages", status_code=501)
    def post_message(id: str):
        raise HTTPException(status_code=501, detail="Not implemented")

    return app


app = create_app()
