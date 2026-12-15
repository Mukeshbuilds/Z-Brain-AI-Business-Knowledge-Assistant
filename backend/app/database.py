from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from supabase import Client, create_client

from app.config import get_settings

settings = get_settings()

engine = create_engine(
    settings.active_database_url,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> bool:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return True


@lru_cache
def get_supabase_admin() -> Client:
    """Service-role Supabase client for storage, admin auth, and ingestion."""
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)


def get_supabase_for_token(access_token: str) -> Client:
    """Creates a Supabase client authenticated as the end user so RLS applies."""
    key = settings.SUPABASE_ANON_KEY or settings.SUPABASE_SERVICE_ROLE_KEY
    client = create_client(settings.SUPABASE_URL, key)
    client.postgrest.auth(access_token)
    return client
