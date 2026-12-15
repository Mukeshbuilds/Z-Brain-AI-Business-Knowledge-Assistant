"""Process all pending/failed documents in public.documents and ensure HNSW index."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text

from app.database import SessionLocal
from app.services.document_service import process_document_by_id


def main() -> None:
    db = SessionLocal()
    try:
        rows = (
            db.execute(
                text("SELECT id, title, processing_status FROM public.documents ORDER BY title")
            )
            .mappings()
            .all()
        )
        for r in rows:
            res = process_document_by_id(db, r["id"])
            print(f"{r['title']}: {res}")

        db.execute(
            text(
                """
                create index if not exists document_chunks_embedding_hnsw_idx
                  on public.document_chunks
                  using hnsw (embedding extensions.vector_cosine_ops);
                """
            )
        )
        db.commit()
        print("HNSW vector index ensured.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
