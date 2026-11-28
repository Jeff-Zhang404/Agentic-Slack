from contextlib import asynccontextmanager, closing
import json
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
    """Returns True only if name is a string containing at least one non-whitespace character.
    Returns False for missing, null, non-string, empty, and whitespace-only values."""
    if not isinstance(name, str):
        return False
    return len(name.strip()) > 0


def create_channel(database_path, name):
    """Takes a validated name. Returns None on a duplicate name and leaves the table unchanged.
    The duplication checking is case-sensitive. Otherwise, saves one row in channels and returns
    a dictionary with the saved channel's database-generated id and its name."""
    with closing(connect(database_path)) as connection:
        cursor = connection.cursor()
        try:
            cursor.execute("INSERT INTO channels (name) VALUES (?)", (name,))
            channel_id = cursor.lastrowid
            connection.commit()
            return {"id": channel_id, "name": name}
        except sqlite3.IntegrityError:
            # Duplicate name (case-sensitive due to UNIQUE constraint)
            return None


def handle_create_channel(request: Request):
    """Parses the JSON request object, reads name, and returns the HTTP response.
    Returns 400 for malformed/non-object JSON or an empty name and 409 for a duplicate name.
    On success, returns 201 with the dictionary returned from create_channel(name) as the JSON body."""
    # Read the body
    try:
        import asyncio
        body_bytes = asyncio.get_event_loop().run_until_complete(request.body())
    except RuntimeError:
        # If we're in a sync context without event loop, use a new one
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        body_bytes = loop.run_until_complete(request.body())
        loop.close()
    
    if isinstance(body_bytes, bytes):
        body_str = body_bytes.decode('utf-8')
    else:
        body_str = body_bytes
    
    # Parse JSON
    try:
        data = json.loads(body_str)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JSONResponse(status_code=400, content={"detail": "Malformed JSON"})
    
    # Check if the request body is a JSON object (dict)
    if not isinstance(data, dict):
        return JSONResponse(status_code=400, content={"detail": "Request body must be a JSON object"})
    
    # Get the name from the request
    name = data.get("name")
    
    # Validate the name
    if not validate_channel_name(name):
        return JSONResponse(status_code=400, content={"detail": "Invalid name"})
    
    # Get database path from app state
    database_path = request.app.state.database_path
    
    # Create the channel
    result = create_channel(database_path, name)
    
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

    @app.post("/channels")
    def post_channel(request: Request):
        return handle_create_channel(request)

    @app.post("/channels/{id}/messages", status_code=501)
    def post_message(id: str):
        raise HTTPException(status_code=501, detail="Not implemented")

    return app


app = create_app()
