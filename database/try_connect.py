"""Try pooler connection using discrete parameters. Does not print secrets."""

import os
import sys
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

# Password is taken from DATABASE_PASSWORD if set, else parsed elsewhere.
password = os.environ.get("DATABASE_PASSWORD")
if not password:
    print("DATABASE_PASSWORD missing", file=sys.stderr)
    sys.exit(1)

attempts = [
    ("pooler-6543", dict(host="aws-0-ap-south-1.pooler.supabase.com", port=6543, user="postgres.cxmlwzggqgipkwnghhft")),
    ("pooler-5432", dict(host="aws-0-ap-south-1.pooler.supabase.com", port=5432, user="postgres.cxmlwzggqgipkwnghhft")),
    ("pooler-6543-postgres-user", dict(host="aws-0-ap-south-1.pooler.supabase.com", port=6543, user="postgres")),
]

for name, kwargs in attempts:
    try:
        conn = psycopg2.connect(
            dbname="postgres",
            password=password,
            sslmode="require",
            connect_timeout=10,
            **kwargs,
        )
        conn.close()
        print(f"OK {name}")
        sys.exit(0)
    except Exception as exc:
        print(f"FAIL {name}: {type(exc).__name__}: {exc}")

sys.exit(1)
