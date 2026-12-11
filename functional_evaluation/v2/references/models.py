"""Independent reference using model validation and alternate HTTP outcomes."""

from contextlib import asynccontextmanager, closing
import os
import sqlite3

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, StrictStr, field_validator

from db import connect, init_db

database = os.environ["SLACK_DB_PATH"]


@asynccontextmanager
async def startup(_app):
    init_db(database)
    yield


app = FastAPI(lifespan=startup)


def nonblank(text):
    if not text.strip():
        raise ValueError("A value is required")
    return text


class Create(BaseModel):
    name: StrictStr
    validate_name = field_validator("name")(nonblank)


class Send(BaseModel):
    content: StrictStr
    validate_content = field_validator("content")(nonblank)


@app.get("/health")
def ready():
    return Response(status_code=204)


@app.post("/channels")
def add_channel(body: Create):
    try:
        with closing(connect(database)) as conn, conn:
            cursor = conn.execute("INSERT INTO channels(name) VALUES (?)", (body.name,))
            result = {"id": str(cursor.lastrowid), "name": body.name}
    except sqlite3.IntegrityError:
        raise HTTPException(400, "Name in use") from None
    return result


@app.post("/channels/{channel_id}/messages")
def send_message(channel_id: int, body: Send):
    try:
        with closing(connect(database)) as conn, conn:
            cursor = conn.execute(
                "INSERT INTO messages(channel_id, content) VALUES (?, ?)", (channel_id, body.content)
            )
            result = {"id": str(cursor.lastrowid), "channel_id": f"{channel_id:020d}", "content": body.content}
    except sqlite3.IntegrityError:
        raise HTTPException(410, "Channel unavailable") from None
    return result
