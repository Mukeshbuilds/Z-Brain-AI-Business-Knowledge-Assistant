import json
from typing import Any, Dict, Optional
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session


def record_audit_log(
    db: Session,
    *,
    organization_id: Optional[UUID],
    user_id: Optional[UUID],
    action: str,
    resource_type: str,
    resource_id: Optional[UUID] = None,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    try:
        db.execute(
            text(
                """
                INSERT INTO public.audit_logs
                    (organization_id, user_id, action, resource_type, resource_id, details)
                VALUES
                    (:org_id, :user_id, :action, :resource_type, :resource_id, CAST(:details AS jsonb))
                """
            ),
            {
                "org_id": str(organization_id) if organization_id else None,
                "user_id": str(user_id) if user_id else None,
                "action": action,
                "resource_type": resource_type,
                "resource_id": str(resource_id) if resource_id else None,
                "details": json.dumps(details or {}),
            },
        )
        db.commit()
    except Exception:
        db.rollback()
