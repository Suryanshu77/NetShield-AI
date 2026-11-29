from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from core.deps import get_client_ip, get_current_user
from core.security import decode_access_token
from db.base import get_db
from db.models import User
from schemas.core import LoginRequest, MessageResponse, TokenResponse, UserOut
from services import auth_service
from services.audit_service import record_audit

router = APIRouter(tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(login_data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    try:
        user = auth_service.authenticate_user(db, login_data)
    except auth_service.AuthenticationError:
        record_audit(
            db,
            action=f"Failed login attempt for {login_data.email}",
            user_name=login_data.email,
            category="auth",
            ip_address=get_client_ip(request),
            details="Invalid credentials",
            commit=True,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Email or Password",
        )

    token, _ = auth_service.create_session(db, user)
    record_audit(
        db,
        action=f"User {user.name} logged in",
        user_id=user.id,
        user_name=user.name,
        category="auth",
        ip_address=get_client_ip(request),
        commit=True,
    )
    return TokenResponse(
        message="Login Successful",
        access_token=token,
        user=UserOut.model_validate(user),
    )


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    auth_header = request.headers.get("authorization", "")
    token = auth_header.split(" ", 1)[1] if " " in auth_header else ""
    if token:
        try:
            payload = decode_access_token(token)
            auth_service.revoke_session(db, payload.get("jti", ""))
        except Exception:
            pass
    record_audit(
        db,
        action=f"User {current_user.name} logged out",
        user_id=current_user.id,
        user_name=current_user.name,
        category="auth",
        ip_address=get_client_ip(request),
        commit=True,
    )
    return MessageResponse(message="Logged out successfully")


@router.get("/auth/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user
