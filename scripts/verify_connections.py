"""Verify .env connectivity without printing secrets."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def present(name: str) -> bool:
    value = os.environ.get(name, "")
    return bool(value) and not value.lower().startswith("your_")


def looks_placeholder(name: str) -> bool:
    value = os.environ.get(name, "")
    return (not value) or value.lower().startswith("your_")


def main() -> int:
    required = [
        "DATABASE_URL",
        "SUPABASE_URL",
        "SUPABASE_SERVICE_ROLE_KEY",
    ]
    optional = ["DATABASE_POOLER_URL", "DATABASE_PASSWORD", "GEMINI_API_KEY"]
    print("Environment variable presence (values hidden):")
    for name in required + optional:
        status = "set" if present(name) else ("placeholder" if looks_placeholder(name) else "missing")
        print(f"  {name}: {status}")

    # Direct SQL via MCP is preferred; this checks local driver access only.
    try:
        import psycopg2
    except ImportError:
        print("psycopg2: not installed")
        psycopg2 = None

    if psycopg2 is not None:
        password = os.environ.get("DATABASE_PASSWORD")
        tried = False
        ok = False
        last = None
        if password:
            tried = True
            try:
                conn = psycopg2.connect(
                    host="aws-0-ap-south-1.pooler.supabase.com",
                    port=6543,
                    user="postgres.cxmlwzggqgipkwnghhft",
                    password=password,
                    dbname="postgres",
                    sslmode="require",
                    connect_timeout=10,
                )
                conn.close()
                ok = True
            except Exception as exc:
                last = f"{type(exc).__name__}"
                msg = str(exc)
                if "password authentication failed" in msg:
                    last = "OperationalError: password authentication failed"
                elif "could not translate host name" in msg:
                    last = "OperationalError: DNS/host resolution failed"
                else:
                    last = f"{type(exc).__name__} (details redacted)"
        if not ok:
            for key in ("DATABASE_POOLER_URL", "DATABASE_URL"):
                url = os.environ.get(key)
                if not url or looks_placeholder(key):
                    continue
                tried = True
                try:
                    conn = psycopg2.connect(url, sslmode="require", connect_timeout=10)
                    conn.close()
                    ok = True
                    last = None
                    break
                except Exception as exc:
                    msg = str(exc)
                    if "password authentication failed" in msg:
                        last = "OperationalError: password authentication failed"
                    elif "could not translate host name" in msg:
                        last = "OperationalError: DNS/host resolution failed"
                    else:
                        last = f"{type(exc).__name__} (details redacted)"
        if not tried:
            print("Local Postgres driver: skipped (no DATABASE_* values)")
        elif ok:
            print("Local Postgres driver: connected")
        else:
            print(f"Local Postgres driver: failed ({last})")

    if present("SUPABASE_URL") and present("SUPABASE_SERVICE_ROLE_KEY"):
        try:
            from supabase import create_client

            client = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_ROLE_KEY"])
            buckets = client.storage.list_buckets()
            names = []
            company = None
            for bucket in buckets or []:
                if isinstance(bucket, dict):
                    name = bucket.get("name") or bucket.get("id")
                    public = bucket.get("public")
                else:
                    name = getattr(bucket, "name", None) or getattr(bucket, "id", None)
                    public = getattr(bucket, "public", None)
                names.append(str(name))
                if name == "company-documents":
                    company = {"name": name, "public": public}
            print(f"Storage API (service role): connected; bucket_count={len(names)}")
            if company:
                print(
                    f"  company-documents present; public={company['public']}"
                )
            else:
                print("  company-documents not returned by list_buckets")
        except Exception as exc:
            print(f"Storage API (service role): failed ({type(exc).__name__}; details redacted)")
            return 1
    else:
        print("Storage API: skipped (SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY missing/placeholder)")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
