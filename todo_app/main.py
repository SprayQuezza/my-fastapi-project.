import os
import sqlite3
from contextlib import asynccontextmanager, contextmanager
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Response, status
from pydantic import BaseModel, Field

DB_PATH = os.getenv("DB_PATH", "/app/data/todo.db")


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with get_db() as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed INTEGER NOT NULL DEFAULT 0
            )
            """
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="ToDo Service", version="1.0.0", lifespan=lifespan)


class ItemCreate(BaseModel):
    title: str = Field(..., min_length=1)
    description: Optional[str] = None
    completed: bool = False


class Item(ItemCreate):
    id: int


def row_to_item(row: sqlite3.Row) -> Item:
    return Item(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        completed=bool(row["completed"]),
    )


@app.post("/items", response_model=Item, status_code=status.HTTP_201_CREATED)
def create_item(data: ItemCreate):
    with get_db() as db:
        cur = db.execute(
            "INSERT INTO items (title, description, completed) VALUES (?, ?, ?)",
            (data.title, data.description, int(data.completed)),
        )
        row = db.execute("SELECT * FROM items WHERE id = ?", (cur.lastrowid,)).fetchone()
    return row_to_item(row)


@app.get("/items", response_model=List[Item])
def list_items():
    with get_db() as db:
        rows = db.execute("SELECT * FROM items ORDER BY id").fetchall()
    return [row_to_item(r) for r in rows]


@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int):
    with get_db() as db:
        row = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return row_to_item(row)


@app.put("/items/{item_id}", response_model=Item)
def update_item(item_id: int, data: ItemCreate):
    with get_db() as db:
        cur = db.execute(
            "UPDATE items SET title = ?, description = ?, completed = ? WHERE id = ?",
            (data.title, data.description, int(data.completed), item_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Item not found")
        row = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    return row_to_item(row)


@app.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int):
    with get_db() as db:
        cur = db.execute("DELETE FROM items WHERE id = ?", (item_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Item not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
