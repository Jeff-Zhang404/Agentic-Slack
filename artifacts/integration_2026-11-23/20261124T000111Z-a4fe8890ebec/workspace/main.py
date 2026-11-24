from contextlib import asynccontextmanager, closing
import os
from pathlib import Path

from fastapi import Body, FastAPI, HTTPException

if __package__:
    from . import db
else:
    import db


def create_app(database_path: str | Path | None = None) -> FastAPI:
    """Create an app backed by a SQLite file initialized at startup."""
    if database_path is None:
        database_path = os.getenv("SLACK_DB_PATH", "slack.sqlite3")
    path = Path(database_path).resolve()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        db.init_db(application.state.database_path)
        yield

    app = FastAPI(lifespan=lifespan)
    app.state.database_path = path

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/channels", status_code=201)
    def post_channel(data: dict = Body(...)):
        name = data.get("name")
        
        # Check for empty names: missing, null, non-string, empty, whitespace-only
        if name is None:
            raise HTTPException(status_code=400, detail="Invalid name")
        
        if not isinstance(name, str):
            raise HTTPException(status_code=400, detail="Invalid name")
        
        if not name or not name.strip():
            raise HTTPException(status_code=400, detail="Invalid name")
        
        # Check for duplicate name (case-sensitive)
        with closing(db.connect(app.state.database_path)) as connection:
            existing = connection.execute(
                "SELECT id, name FROM channels WHERE name = ?", (name,)
            ).fetchone()
            
            if existing is not None:
                raise HTTPException(status_code=409, detail="Duplicate name")
            
            # Insert the new channel
            cursor = connection.execute(
                "INSERT INTO channels (name) VALUES (?)", (name,)
            )
            connection.commit()
            new_id = cursor.lastrowid
        
        return {"id": new_id, "name": name}

    @app.post("/channels/{id}/messages", status_code=501)
    def post_message(id: str):
        raise HTTPException(status_code=501, detail="Not implemented")

    return app


app = create_app()
