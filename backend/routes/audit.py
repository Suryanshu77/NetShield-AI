from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from core.deps import get_client_ip, require_permission
from core.permissions import PERMISSION_AUDIT_READ
from db.base import get_db
from db.models import AuditLog, User
from schemas.core import AuditLogCreate, AuditLogOut
from services.audit_service import record_audit

router = APIRouter(prefix="/audit-logs", tags=["audit"])


def serialize_log(entry: AuditLog) -> AuditLogOut:
    return AuditLogOut(
        id=entry.id,
        user=entry.user_name,
        action=entry.action,
        category=entry.category,
        ip_address=entry.ip_address,
        details=entry.details,
        created_at=entry.created_at,
    )


@router.get("", response_model=list[AuditLogOut])
def get_logs(
    _: User = Depends(require_permission(PERMISSION_AUDIT_READ)),
    db: Session = Depends(get_db),
    limit: int = Query(default=200, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    category: str | None = Query(default=None, max_length=50),
):
    query = select(AuditLog).order_by(AuditLog.created_at.desc())
    if category:
        query = query.where(AuditLog.category == category)
    query = query.limit(limit).offset(offset)
    return [serialize_log(e) for e in db.scalars(query).all()]


@router.get("/count")
def get_logs_count(
    _: User = Depends(require_permission(PERMISSION_AUDIT_READ)),
    db: Session = Depends(get_db),
    category: str | None = Query(default=None, max_length=50),
):
    query = select(func.count(AuditLog.id))
    if category:
        query = query.where(AuditLog.category == category)
    return {"count": db.scalar(query) or 0}


@router.post("", response_model=AuditLogOut, status_code=status.HTTP_201_CREATED)
def create_log(
    payload: AuditLogCreate,
    request: Request,
    current_user: User = Depends(require_permission(PERMISSION_AUDIT_READ)),
    db: Session = Depends(get_db),
):
    entry = record_audit(
        db,
        action=payload.action,
        user_id=current_user.id,
        user_name=current_user.name,
        category=payload.category,
        ip_address=get_client_ip(request),
        details=payload.details,
        commit=True,
    )
    return serialize_log(entry)
