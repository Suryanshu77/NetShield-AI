from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from core.security import create_access_token, hash_password, verify_password
from db.models import User, UserSession
from schemas.core import LoginRequest


class AuthenticationError(Exception):
    pass


def authenticate_user(db: Session, login_data: LoginRequest) -> User:
    user = db.scalar(select(User).where(User.email == login_data.email))
    if user is None or not verify_password(login_data.password, user.hashed_password):
        raise AuthenticationError("Invalid Email or Password")
    if not user.is_active:
        raise AuthenticationError("Account is deactivated")
    return user


def create_session(db: Session, user: User) -> tuple[str, datetime]:
    token, jti, expires_at = create_access_token(user.id, user.role)
    session = UserSession(user_id=user.id, jti=jti, expires_at=expires_at)
    db.add(session)
    db.commit()
    return token, expires_at


def revoke_session(db: Session, jti: str) -> bool:
    session = db.scalar(select(UserSession).where(UserSession.jti == jti))
    if session is None or session.revoked_at is not None:
        return False
    session.revoked_at = datetime.now(timezone.utc)
    db.commit()
    return True
