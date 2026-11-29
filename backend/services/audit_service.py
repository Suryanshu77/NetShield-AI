from sqlalchemy.orm import Session

from db.models import AuditLog


def record_audit(
    db: Session,
    *,
    action: str,
    user_id: int | None = None,
    user_name: str = "system",
    category: str = "general",
    ip_address: str | None = None,
    details: str | None = None,
    commit: bool = False,
) -> AuditLog:
    entry = AuditLog(
        user_id=user_id,
        user_name=user_name,
        action=action,
        category=category,
        ip_address=ip_address,
        details=details,
    )
    db.add(entry)
    if commit:
        db.commit()
        db.refresh(entry)
    else:
        db.flush()
    return entry
