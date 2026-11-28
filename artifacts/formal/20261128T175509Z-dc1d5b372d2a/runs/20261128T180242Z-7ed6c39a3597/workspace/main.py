from contextlib import asynccontextmanager, closing
import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

if __package__:
    from .db import init_db, connect
else:
    from db import init_db, connect


def validate_channel_name(name) -> bool:
    """Returns True only if name is a string containing at least one non-whitespace character."""
    if not isinstance(name, str):
        return False
    return len(name.strip()) > 0


def create_channel(name: str, database_path: Path) -> dict | None:
    """Takes a validated name. Returns None on duplicate name, otherwise saves and returns dict with id and name."""
    with closing(connect(database_path)) as connection:
        # Check for duplicate
        cursor = connection.execute("SELECT id FROM channels WHERE name = ?", (name,))
        if cursor.fetchone() is not None:
            return None
        
        # Insert the new channel
        cursor = connection.execute("INSERT INTO channels (name) VALUES (?)", (name,))
        connection.commit()
        
        return {"id": cursor.lastrowid, "name": name}


async def handle_create_channel(request: Request, database_path: Path) -> JSONResponse:
    """Parses the JSON request object, reads name, and returns the HTTP response."""
    # Parse JSON body - await the coroutine
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"detail": "Invalid JSON"})
    
    # Validate it\'s a dictionary/object
    if not isinstance(body, dict):
        return JSONResponse(status_code=400, content={"detail": "Invalid JSON body"})
    
    # Get name and validate
    name = body.get("name")
    if not validate_channel_name(name):
        return JSONResponse(status_code=400, content={"detail": "Invalid name"})
    
    # Attempt to create channel
    result = create_channel(name, database_path)
    if result is None:
        return JSONResponse(status_code=409, content={"detail": "Duplicate name"})
    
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
        return await handle_create_channel(request, path)

    @app.post("/channels/{id}/messages", status_code=501)
    def post_message(id: str):
        raise HTTPException(status_code=501, detail="Not implemented")

    return app


app = create_app()
