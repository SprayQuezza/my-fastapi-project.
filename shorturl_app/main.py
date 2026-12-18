import os
import secrets
import sqlite3
import string
from contextlib import asynccontextmanager, contextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, HttpUrl

DB_PATH = os.getenv("DB_PATH", "/app/data/shorturl.db")
ALPHABET = string.ascii_letters + string.digits
ID_LENGTH = 6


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
            CREATE TABLE IF NOT EXISTS links (
                short_id TEXT PRIMARY KEY,
                full_url TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Short URL Service", version="1.0.0", lifespan=lifespan)


class ShortenRequest(BaseModel):
    url: HttpUrl


def generate_id() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(ID_LENGTH))


@app.post("/shorten")
def shorten(data: ShortenRequest, request: Request):
    full_url = str(data.url)
    with get_db() as db:
        while True:
            short_id = generate_id()
            try:
                db.execute(
                    "INSERT INTO links (short_id, full_url) VALUES (?, ?)",
                    (short_id, full_url),
                )
                break
            except sqlite3.IntegrityError:
                continue  # коллизия id — генерируем заново
    return {
        "short_id": short_id,
        "short_url": str(request.base_url) + short_id,
        "full_url": full_url,
    }


@app.get("/stats/{short_id}")
def stats(short_id: str):
    with get_db() as db:
        row = db.execute(
            "SELECT short_id, full_url, created_at FROM links WHERE short_id = ?",
            (short_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Short link not found")
    return JSONResponse(
        content=dict(row),
        headers={"Content-Disposition": f'inline; filename="{short_id}.json"'},
    )


@app.get("/{short_id}")
def redirect(short_id: str):
    with get_db() as db:
        row = db.execute(
            "SELECT full_url FROM links WHERE short_id = ?", (short_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Short link not found")
    return RedirectResponse(url=row["full_url"], status_code=307)
