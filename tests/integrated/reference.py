"""Synthetic integrated handlers appended to the standalone manual reference."""

from fastapi import Response


@app.patch("/channels/{id}")
async def rename(id: int, request: Request):
    name = await value(request, "name")
    with closing(connect(path)) as db, db:
        if not db.execute("SELECT 1 FROM channels WHERE id=?", (id,)).fetchone():
            raise HTTPException(404)
        if db.execute("SELECT 1 FROM channels WHERE name=? AND id!=?", (name, id)).fetchone():
            raise HTTPException(409)
        db.execute("UPDATE channels SET name=? WHERE id=?", (name, id))
    return {"id": id, "name": name}


@app.patch("/channels/{id}/messages/{message_id}")
async def edit(id: int, message_id: int, request: Request):
    content = await value(request, "content")
    with closing(connect(path)) as db, db:
        cursor = db.execute("UPDATE messages SET content=? WHERE id=? AND channel_id=?",
                            (content, message_id, id))
        if not cursor.rowcount:
            raise HTTPException(404)
    return {"id": message_id, "channel_id": id, "content": content}


@app.delete("/channels/{id}/messages/{message_id}")
def delete(id: int, message_id: int):
    with closing(connect(path)) as db, db:
        cursor = db.execute("DELETE FROM messages WHERE id=? AND channel_id=?", (message_id, id))
        if not cursor.rowcount:
            raise HTTPException(404)
    return Response(status_code=204)
