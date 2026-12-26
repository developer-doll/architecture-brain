"""Apply migrations/*.sql once each, in name order. Pass --seed to load sample data."""
import os
import sys
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent.parent

with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as conn:
    print("Database host:", conn.info.host)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations "
        "(name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"
    )
    done = {row[0] for row in conn.execute("SELECT name FROM schema_migrations")}
    for path in sorted((ROOT / "migrations").glob("*.sql")):
        if path.name in done:
            print("skip   ", path.name)
            continue
        with conn.transaction():  # all of the file, or none of it
            conn.execute(path.read_text(encoding="utf-8"))
            conn.execute("INSERT INTO schema_migrations (name) VALUES (%s)", (path.name,))
        print("applied", path.name)
    if "--seed" in sys.argv:
        with conn.transaction():
            conn.execute((ROOT / "seed.sql").read_text(encoding="utf-8"))
        print("seeded")
