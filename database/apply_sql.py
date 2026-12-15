"""Apply Z-Brain SQL files using DATABASE_URL from .env. Does not print secrets."""

from __future__ import annotations

import sys
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
import os

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

FILES = [
    ROOT / "database" / "schema.sql",
    ROOT / "database" / "indexes.sql",
    ROOT / "database" / "policies.sql",
    ROOT / "database" / "seed.sql",
]


def main() -> int:
    password = os.environ.get("DATABASE_PASSWORD")
    last_error = None
    conn = None
    attempts = []
    if password:
        attempts.append(
            dict(
                host="aws-0-ap-south-1.pooler.supabase.com",
                port=6543,
                user="postgres.cxmlwzggqgipkwnghhft",
                password=password,
                dbname="postgres",
                sslmode="require",
                connect_timeout=15,
            )
        )
    for url_key in ("DATABASE_POOLER_URL", "DATABASE_URL"):
        url = os.environ.get(url_key)
        if url:
            attempts.append(url)
    if not attempts:
        print("DATABASE_URL is missing from .env", file=sys.stderr)
        return 1
    for attempt in attempts:
        try:
            if isinstance(attempt, dict):
                conn = psycopg2.connect(**attempt)
            else:
                conn = psycopg2.connect(attempt, sslmode="require")
            break
        except Exception as exc:
            last_error = exc
            conn = None
            print(f"Connect attempt failed: {type(exc).__name__}: {exc}", file=sys.stderr)
    if conn is None:
        print("Could not connect to Postgres.", file=sys.stderr)
        return 1
    print("Connected to Postgres.")
    conn.autocommit = False
    try:
        with conn.cursor() as cur:
            for path in FILES:
                print(f"Applying {path.name}...")
                sql = path.read_text(encoding="utf-8")
                cur.execute(sql)
        conn.commit()
        print("All SQL files applied.")
        return 0
    except Exception as exc:
        conn.rollback()
        print(f"FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
