import sys
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import SessionLocal
from app.dependencies.auth import AuthContext, get_current_user
from app.main import app
from app.schemas.auth import UserProfile
from app.services.retrieval_service import retrieve_relevant_chunks

client = TestClient(app)

ZTECH_ORG_ID = "3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c4d"
HR_DEPT_ID = "3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c51"
IT_DEPT_ID = "3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c52"
FINANCE_DEPT_ID = "3f2a8c1e-6b47-4d9a-9c10-7e8f1a2b3c53"


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["database"] == "connected"


@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/api/auth/me"),
        ("GET", "/api/documents"),
        ("GET", "/api/departments"),
        ("GET", "/api/admin/dashboard"),
        ("GET", "/api/admin/employee-dashboard"),
        ("GET", "/api/admin/users"),
        ("GET", "/api/admin/audit-logs"),
        ("GET", "/api/chat/conversations"),
        ("POST", "/api/chat/ask"),
    ],
)
def test_protected_endpoints_require_auth(method: str, path: str):
    if method == "GET":
        res = client.get(path)
    else:
        res = client.post(path, json={"question": "test"})
    assert res.status_code == 401


def test_employee_blocked_from_admin_endpoints():
    employee_ctx = AuthContext(
        access_token="test-token",
        user=UserProfile(
            id=uuid4(),
            organization_id=ZTECH_ORG_ID,
            department_id=HR_DEPT_ID,
            full_name="Test Employee",
            role="employee",
        ),
    )
    app.dependency_overrides[get_current_user] = lambda: employee_ctx
    try:
        assert client.get("/api/admin/dashboard").status_code == 403
        assert client.get("/api/admin/users").status_code == 403
        assert client.get("/api/admin/audit-logs").status_code == 403
        assert client.delete(f"/api/documents/{uuid4()}").status_code == 403
        assert client.post(f"/api/documents/{uuid4()}/process").status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_cross_organization_isolation():
    db = SessionLocal()
    try:
        foreign_user = UserProfile(
            id=uuid4(),
            organization_id=uuid4(),
            department_id=uuid4(),
            full_name="Foreign User",
            role="organization_admin",
        )
        chunks = retrieve_relevant_chunks(db, foreign_user, "How many earned leave days?")
        assert chunks == []
    finally:
        db.close()


def test_hr_and_it_department_isolation():
    """HR employees cannot retrieve IT-only docs, and IT employees cannot retrieve HR-only docs."""
    db = SessionLocal()
    try:
        db.execute(
            text(
                "UPDATE public.documents SET access_scope = 'department' "
                "WHERE organization_id = :oid AND department_id IN (:hr, :it)"
            ),
            {"oid": ZTECH_ORG_ID, "hr": HR_DEPT_ID, "it": IT_DEPT_ID},
        )
        hr_employee = UserProfile(
            id=uuid4(),
            organization_id=ZTECH_ORG_ID,
            department_id=HR_DEPT_ID,
            full_name="HR Employee",
            role="employee",
        )
        it_employee = UserProfile(
            id=uuid4(),
            organization_id=ZTECH_ORG_ID,
            department_id=IT_DEPT_ID,
            full_name="IT Employee",
            role="employee",
        )

        hr_chunks = retrieve_relevant_chunks(
            db, hr_employee, "What is the minimum password length and MFA requirement?", top_k=5
        )
        assert all(c.department_code != "IT" for c in hr_chunks)

        it_chunks = retrieve_relevant_chunks(
            db, it_employee, "How many earned leave days are available?", top_k=5
        )
        assert all(c.department_code != "HR" for c in it_chunks)
    finally:
        db.rollback()
        db.close()
