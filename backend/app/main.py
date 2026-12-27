from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from neo4j import AsyncGraphDatabase
from psycopg_pool import AsyncConnectionPool

from .config import DATABASE_URL, NEO4J_PASSWORD, NEO4J_URI, NEO4J_USER
from .graph import FORWARD, REVERSE, impact_query

pool = AsyncConnectionPool(DATABASE_URL, open=False)
driver = AsyncGraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))


@asynccontextmanager
async def lifespan(_: FastAPI):
    await pool.open()
    yield
    await pool.close()
    await driver.close()


app = FastAPI(title="Architecture Brain", lifespan=lifespan)


@app.get("/health")
async def health():
    async with pool.connection() as conn:
        await conn.execute("SELECT 1")
    await driver.verify_connectivity()
    return {"ok": True}


@app.get("/impact")
async def impact(key: str, max_depth: int = Query(6, ge=1, le=10)):
    found, _, _ = await driver.execute_query("MATCH (n:Entity {key: $key}) RETURN n.key", key=key)
    if not found:
        raise HTTPException(404, "Unknown node key")
    records, _, _ = await driver.execute_query(
        impact_query(max_depth), key=key, reverse=REVERSE, forward=FORWARD
    )
    return {"changed": key, "affected": [r.data() for r in records]}
