from contextlib import asynccontextmanager, closing
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

if __package__:
    from .db import init_db, connect
else:
    from db import init_db, connect


def validate_channel_name(name):
    """Returns True only if name is a string containing at least one non-whitespace character."""
    if not isinstance(name, str):
        return False
    if len(name) == 0:
        return False
    if len(name.strip()) == 0:
        return False
    return True


def create_channel(name, database_path):
    """Takes a validated name. Returns None on duplicate name, otherwise saves channel and returns dict with id and name."""
    import sqlite3
    
    with closing(connect(database_path)) as connection:
        try:
            cursor = connection.execute(
                "INSERT INTO channels (name) VALUES (?)", (name,)
            )
            connection.commit()
            return {"id": cursor.lastrowid, "name": name}
        except sqlite3.IntegrityError:
            # Duplicate name
            return None


async def handle_create_channel(request: Request):
    """Parses the JSON request object, reads name, and returns the HTTP response."""
    # Parse JSON body
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"detail": "Invalid JSON"})
    
    # Check that body is a JSON object (dict)
    if not isinstance(body, dict):
        return JSONResponse(status_code=400, content={"detail": "Request body must be a JSON object"})
    
    # Read name from body
    name = body.get("name")
    
    # Validate name
    if not validate_channel_name(name):
        return JSONResponse(status_code=400, content={"detail": "Invalid name"})
    
    # Get database path from app state
    database_path = request.app.state.database_path
    
    # Create channel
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
        return await handle_create_channel(request)

    @app.post("/channels/{id}/messages", status_code=501)
    def post_message(id: str):
        raise HTTPException(status_code=501, detail="Not implemented")

    return app


app = create_app()
