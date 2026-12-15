"""Evaluate the 28-question RAG dataset against the live database & Gemini pipeline."""

import csv
import sys
from pathlib import Path
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import text

from app.database import SessionLocal
from app.schemas.auth import UserProfile
from app.services.retrieval_service import retrieve_relevant_chunks
from app.services.rag_service import generate_grounded_answer


def evaluate_all() -> None:
    csv_path = Path(__file__).resolve().parents[2] / "test_dataset" / "rag_test_questions.csv"
    with csv_path.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    db = SessionLocal()
    try:
        org_row = db.execute(
            text("SELECT id, name FROM public.organizations ORDER BY created_at ASC LIMIT 1")
        ).mappings().one()
        admin_user = UserProfile(
            id=UUID("00000000-0000-0000-0000-000000000001"),
            organization_id=UUID(str(org_row["id"])),
            organization_name=org_row["name"],
            department_id=None,
            full_name="RAG Evaluator Admin",
            role="organization_admin",
        )

        passed = 0
        total = len(rows)

        for row in rows:
            qid = row["question_id"]
            question = row["question"]
            qtype = row["question_type"]
            expected_doc = row["relevant_document"]
            should_answer = row["should_answer"].strip().lower() == "yes"

            chunks = retrieve_relevant_chunks(db, admin_user, question, top_k=8, match_threshold=0.25)
            cited_files = {c.file_name for c in chunks}

            if not chunks:
                answer = "I could not find this information in the available authorized company documents."
            else:
                context_blocks = [
                    f"[Excerpt {i}] (Document: {c.title} | File: {c.file_name} | Page: {c.page_number})\n{c.excerpt}"
                    for i, c in enumerate(chunks, start=1)
                ]
                resp = generate_grounded_answer(
                    "Authorized Company Document Excerpts:\n"
                    + "\n\n---\n\n".join(context_blocks)
                    + f"\n\nEmployee Question:\n{question}"
                )
                answer = (resp.text or "").strip()

            if should_answer:
                doc_hit = expected_doc in cited_files
                not_refused = "could not find this information" not in answer.lower()
                ok = doc_hit and not_refused
            else:
                # For unanswerable questions, verify the model refuses or states missing info
                lower_ans = answer.lower()
                ok = any(
                    phrase in lower_ans
                    for phrase in (
                        "could not find",
                        "not specified",
                        "does not specify",
                        "do not specify",
                        "not listed",
                        "not available",
                        "no ",
                        "not mentioned",
                        "not in the",
                        "cannot",
                    )
                )

            status_str = "PASS" if ok else "FAIL"
            if ok:
                passed += 1
            print(
                f"[{status_str}] {qid} ({qtype}) | expected={expected_doc} | cited={sorted(cited_files)}"
            )
            if not ok:
                print(f"   Answer: {answer[:220]}")

        print(f"\nRAG Evaluation Summary: {passed}/{total} passed")
        if passed < total:
            sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    evaluate_all()
