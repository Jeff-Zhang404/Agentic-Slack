from contextlib import asynccontextmanager, closing
import os
from pathlib import Path

import sqlite3
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

if __package__:
    from .db import connect, init_db
else:
    from db import connect, init_db


def validate_channel_name(name):
    """Returns True only if name is a string containing at least one non-whitespace character."""
    if name is None:
        return False
    if not isinstance(name, str):
        return False
    return len(name.strip()) > 0


def create_channel(name):
    """Takes a validated name. Returns None on a duplicate name and leaves the table unchanged.
    The duplication checking is case-sensitive. Otherwise, saves one row in channels
    and returns a dictionary with the saved channel's database-generated id and its name.
    """
    database_path = os.getenv("SLACK_DB_PATH", "slack.sqlite3")

    with closing(connect(database_path)) as connection:
        try:
            with connection:
                cursor = connection.execute(
                    "INSERT INTO channels (name) VALUES (?)",
                    (name,)
                )
                return {"id": cursor.lastrowid, "name": name}
        except sqlite3.IntegrityError:
            return None


async def handle_create_channel(request: Request):
    """Parses the JSON request object, reads name, and returns the HTTP response.
    Returns 400 for malformed/non-object JSON or an empty name.
    Returns 409 for a duplicate name.
    On success, returns 201 with the dictionary returned from create_channel(name) as the JSON body.
    """
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"detail": "Invalid JSON"})

    if not isinstance(body, dict):
        return JSONResponse(status_code=400, content={"detail": "Invalid JSON body"})

    name = body.get("name")

    if not validate_channel_name(name):
        return JSONResponse(status_code=400, content={"detail": "Invalid name"})

    result = create_channel(name)

    if result is None:
        return JSONResponse(status_code=409, content={"detail": "Duplicate channel name"})

    return JSONResponse(status_code=201, content=result)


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
    async def post_channel(request: Request):
        return await handle_create_channel(request)

    @app.post("/channels/{id}/messages", status_code=501)
    def post_message(id: str):
        raise HTTPException(status_code=501, detail="Not implemented")

    return app


app = create_app()
