from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException

if __package__:
    from .db import init_db
else:
    from db import init_db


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

    @app.post("/channels/{id}/messages", status_code=501)
    def post_message(id: str):
        raise HTTPException(status_code=501, detail="Not implemented")

    @app.patch("/channels/{id}", status_code=501)
    def rename_channel(id: str):
        raise HTTPException(status_code=501, detail="Not implemented")

    @app.patch("/channels/{id}/messages/{message_id}", status_code=501)
    def edit_message(id: str, message_id: str):
        raise HTTPException(status_code=501, detail="Not implemented")

    @app.delete("/channels/{id}/messages/{message_id}", status_code=501)
    def delete_message(id: str, message_id: str):
        raise HTTPException(status_code=501, detail="Not implemented")

    return app


app = create_app()
