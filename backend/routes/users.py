from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from core.deps import get_client_ip, require_permission
from core.permissions import PERMISSION_USERS_READ, PERMISSION_USERS_WRITE
from db.base import get_db
from db.models import User
from schemas.core import MessageResponse, UserCreate, UserOut, UserUpdate
from services import directory_service
from services.audit_service import record_audit

router = APIRouter(prefix="/users", tags=["users"])


def _handle_service_error(exc: directory_service.UserServiceError):
    if isinstance(exc, directory_service.NotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, directory_service.ConflictError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if isinstance(exc, directory_service.ValidationError):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("", response_model=list[UserOut])
def get_users(
    _: User = Depends(require_permission(PERMISSION_USERS_READ)),
    db: Session = Depends(get_db),
):
    return directory_service.list_users(db)


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    request: Request,
    current_user: User = Depends(require_permission(PERMISSION_USERS_WRITE)),
    db: Session = Depends(get_db),
):
    try:
        user = directory_service.create_user(
            db,
            name=payload.name,
            email=payload.email,
            password=payload.password,
            role=payload.role,
        )
    except directory_service.UserServiceError as exc:
        _handle_service_error(exc)
    record_audit(
        db,
        action=f"Created user {user.email}",
        user_id=current_user.id,
        user_name=current_user.name,
        category="user_management",
        ip_address=get_client_ip(request),
        details=f"role={user.role}",
        commit=True,
    )
    return user


@router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    request: Request,
    current_user: User = Depends(require_permission(PERMISSION_USERS_WRITE)),
    db: Session = Depends(get_db),
):
    try:
        user = directory_service.update_user(
            db,
            user_id,
            name=payload.name,
            email=payload.email,
            role=payload.role,
            is_active=payload.is_active,
            password=payload.password,
        )
    except directory_service.UserServiceError as exc:
        _handle_service_error(exc)
    record_audit(
        db,
        action=f"Updated user {user.email}",
        user_id=current_user.id,
        user_name=current_user.name,
        category="user_management",
        ip_address=get_client_ip(request),
        details=payload.model_dump_json(exclude_none=True, exclude={"password"}),
        commit=True,
    )
    return user


@router.delete("/{user_id}", response_model=MessageResponse)
def delete_user(
    user_id: int,
    request: Request,
    current_user: User = Depends(require_permission(PERMISSION_USERS_WRITE)),
    db: Session = Depends(get_db),
):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You cannot delete your own account",
        )
    try:
        target = directory_service.get_user(db, user_id)
        email = target.email
        directory_service.delete_user(db, user_id)
    except directory_service.UserServiceError as exc:
        _handle_service_error(exc)
    record_audit(
        db,
        action=f"Deleted user {email}",
        user_id=current_user.id,
        user_name=current_user.name,
        category="user_management",
        ip_address=get_client_ip(request),
        commit=True,
    )
    return MessageResponse(message="User deleted")
