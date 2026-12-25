from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from .config import DATABASE_URL
from .impact import IMPACT_SQL

pool = AsyncConnectionPool(DATABASE_URL, open=False, kwargs={"row_factory": dict_row})


@asynccontextmanager
async def lifespan(_: FastAPI):
    await pool.open()
    yield
    await pool.close()


app = FastAPI(title="Architecture Brain", lifespan=lifespan)


@app.get("/health")
async def health():
    async with pool.connection() as conn:
        await conn.execute("SELECT 1")
    return {"ok": True}


@app.get("/impact")
async def impact(key: str, max_depth: int = Query(6, ge=1, le=10)):
    async with pool.connection() as conn:
        cur = await conn.execute("SELECT 1 FROM nodes WHERE key = %s", (key,))
        if await cur.fetchone() is None:
            raise HTTPException(404, "Unknown node key")
        cur = await conn.execute(IMPACT_SQL, {"key": key, "max_depth": max_depth})
        return {"changed": key, "affected": await cur.fetchall()}
