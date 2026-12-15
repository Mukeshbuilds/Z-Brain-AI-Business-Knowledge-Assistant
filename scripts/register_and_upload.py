"""Upload sample files to company-documents and insert documents metadata.

Requires DATABASE_* and SUPABASE_SERVICE_ROLE_KEY in .env.
Does not create embeddings or Auth users.
"""

from __future__ import annotations

import hashlib
import mimetypes
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from supabase import create_client

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

ORG_ID = "3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d"
DEPTS = {
    "HR": "3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c51",
    "IT": "3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c52",
    "FINANCE": "3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c53",
    "TRAINING": "3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c54",
}

FILES = [
    {
        "dept": "HR",
        "path": ROOT / "sample_documents" / "HR" / "HR_Leave_Policy.pdf",
        "title": "HR Leave Policy",
        "description": "FICTIONAL demonstration leave policy for Z-Tech Solutions Pvt. Ltd.",
    },
    {
        "dept": "HR",
        "path": ROOT / "sample_documents" / "HR" / "Employee_Handbook.docx",
        "title": "Employee Handbook",
        "description": "FICTIONAL demonstration employee handbook.",
    },
    {
        "dept": "HR",
        "path": ROOT / "sample_documents" / "HR" / "Work_From_Home_Policy.pdf",
        "title": "Work From Home Policy",
        "description": "FICTIONAL demonstration hybrid / WFH policy.",
    },
    {
        "dept": "FINANCE",
        "path": ROOT / "sample_documents" / "Finance" / "Salary_Structure.xlsx",
        "title": "Salary Structure",
        "description": "FICTIONAL demonstration salary bands and payroll calendar.",
    },
    {
        "dept": "IT",
        "path": ROOT / "sample_documents" / "IT" / "IT_Security_Guidelines.pdf",
        "title": "IT Security Guidelines",
        "description": "FICTIONAL demonstration IT security guidelines.",
    },
    {
        "dept": "HR",
        "path": ROOT / "sample_documents" / "HR" / "Employee_Onboarding_Guide.docx",
        "title": "Employee Onboarding Guide",
        "description": "FICTIONAL demonstration onboarding guide.",
    },
    {
        "dept": "TRAINING",
        "path": ROOT / "sample_documents" / "Training" / "Training_and_Development_Policy.pdf",
        "title": "Training and Development Policy",
        "description": "FICTIONAL demonstration L&D policy.",
    },
    {
        "dept": "IT",
        "path": ROOT / "sample_documents" / "IT" / "Project_Development_Guidelines.docx",
        "title": "Project Development Guidelines",
        "description": "FICTIONAL demonstration SDLC / engineering standard.",
    },
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    supabase_url = os.environ.get("SUPABASE_URL")
    service_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not supabase_url or not service_key or service_key.lower().startswith("your_"):
        print(
            "SUPABASE_SERVICE_ROLE_KEY is not set. Files were not uploaded. "
            "Add the service role key to .env (server-only) and re-run.",
            file=sys.stderr,
        )
        return 2

    client = create_client(supabase_url, service_key)
    inserted = 0
    for item in FILES:
        path: Path = item["path"]
        if not path.exists():
            print(f"Missing file: {path}", file=sys.stderr)
            return 1
        file_hash = sha256(path)
        suffix = path.suffix.lower().lstrip(".")
        storage_path = f"{ORG_ID}/{item['dept']}/{path.name}"
        data = path.read_bytes()
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        try:
            client.storage.from_("company-documents").upload(
                storage_path,
                data,
                {
                    "content-type": content_type,
                    "upsert": "true",
                },
            )
        except Exception as exc:
            print(f"Upload failed for {path.name}: {type(exc).__name__}", file=sys.stderr)
            return 1
        row = {
            "organization_id": ORG_ID,
            "department_id": DEPTS[item["dept"]],
            "title": item["title"],
            "description": item["description"],
            "file_name": path.name,
            "file_type": suffix,
            "storage_bucket": "company-documents",
            "storage_path": storage_path,
            "file_size": path.stat().st_size,
            "file_hash": file_hash,
            "access_scope": "organization",
            "processing_status": "pending",
        }
        result = client.table("documents").upsert(
            row, on_conflict="organization_id,storage_path"
        ).execute()
        if getattr(result, "data", None) is None and getattr(result, "error", None):
            print(f"Metadata insert failed for {path.name}", file=sys.stderr)
            return 1
        inserted += 1
        print(f"Registered {path.name} -> {storage_path}")
    print(f"Done. {inserted} documents uploaded and registered. Embeddings were not created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
