"""Reference using explicit request handling and conventional response statuses."""

from contextlib import asynccontextmanager, closing
import os

from fastapi import FastAPI, HTTPException, Request

from db import connect, init_db

path = os.environ["SLACK_DB_PATH"]


@asynccontextmanager
async def lifespan(_app):
    init_db(path)
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


async def value(request, key):
    try:
        payload = await request.json()
    except ValueError:
        payload = None
    text = payload.get(key) if isinstance(payload, dict) else None
    if not isinstance(text, str) or not text.strip():
        raise HTTPException(400)
    return text


@app.post("/channels", status_code=201)
async def create(request: Request):
    name = await value(request, "name")
    with closing(connect(path)) as db, db:
        if db.execute("SELECT 1 FROM channels WHERE name=?", (name,)).fetchone():
            raise HTTPException(409)
        rid = db.execute("INSERT INTO channels(name) VALUES (?)", (name,)).lastrowid
    return {"id": rid, "name": name}


@app.post("/channels/{id}/messages", status_code=201)
async def post(id: int, request: Request):
    with closing(connect(path)) as db, db:
        if not db.execute("SELECT 1 FROM channels WHERE id=?", (id,)).fetchone():
            raise HTTPException(404)
        content = await value(request, "content")
        rid = db.execute("INSERT INTO messages(channel_id, content) VALUES (?, ?)",
                         (id, content)).lastrowid
    return {"id": rid, "channel_id": id, "content": content}
