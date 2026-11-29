from sqlalchemy import select
from sqlalchemy.orm import Session

from core.permissions import VALID_ROLES
from core.security import hash_password
from db.models import Team, TeamMember, User


class UserServiceError(Exception):
    pass


class NotFoundError(UserServiceError):
    pass


class ConflictError(UserServiceError):
    pass


class ValidationError(UserServiceError):
    pass


def list_users(db: Session) -> list[User]:
    return list(db.scalars(select(User).order_by(User.id)).all())


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError(f"User {user_id} not found")
    return user


def create_user(db: Session, *, name: str, email: str, password: str, role: str) -> User:
    if role not in VALID_ROLES:
        raise ValidationError(f"Role must be one of: {', '.join(VALID_ROLES)}")
    existing = db.scalar(select(User).where(User.email == email.lower()))
    if existing is not None:
        raise ConflictError(f"Email {email} is already registered")
    user = User(
        name=name.strip(),
        email=email.lower().strip(),
        hashed_password=hash_password(password),
        role=role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_user(
    db: Session,
    user_id: int,
    *,
    name: str | None = None,
    email: str | None = None,
    role: str | None = None,
    is_active: bool | None = None,
    password: str | None = None,
) -> User:
    user = get_user(db, user_id)
    if role is not None and role not in VALID_ROLES:
        raise ValidationError(f"Role must be one of: {', '.join(VALID_ROLES)}")
    if email is not None and email.lower().strip() != user.email:
        existing = db.scalar(select(User).where(User.email == email.lower().strip()))
        if existing is not None:
            raise ConflictError(f"Email {email} is already registered")
        user.email = email.lower().strip()
    if name is not None:
        user.name = name.strip()
    if role is not None:
        user.role = role
    if is_active is not None:
        user.is_active = is_active
    if password is not None:
        user.hashed_password = hash_password(password)
    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user_id: int) -> None:
    user = get_user(db, user_id)
    db.delete(user)
    db.commit()


def list_teams(db: Session) -> list[Team]:
    return list(db.scalars(select(Team).order_by(Team.id)).all())


def get_team(db: Session, team_id: int) -> Team:
    team = db.get(Team, team_id)
    if team is None:
        raise NotFoundError(f"Team {team_id} not found")
    return team


def _validate_member_ids(db: Session, member_ids: list[int]) -> list[User]:
    if not member_ids:
        return []
    users = list(db.scalars(select(User).where(User.id.in_(set(member_ids)))).all())
    found_ids = {u.id for u in users}
    missing = set(member_ids) - found_ids
    if missing:
        raise ValidationError(f"Unknown user ids: {', '.join(str(i) for i in sorted(missing))}")
    return users


def create_team(
    db: Session, *, team_name: str, leader_id: int | None, member_ids: list[int]
) -> Team:
    existing = db.scalar(select(Team).where(Team.team_name == team_name.strip()))
    if existing is not None:
        raise ConflictError(f"Team '{team_name}' already exists")
    if leader_id is not None and db.get(User, leader_id) is None:
        raise ValidationError(f"Leader user {leader_id} not found")
    members = _validate_member_ids(db, member_ids)

    team = Team(team_name=team_name.strip(), leader_id=leader_id)
    db.add(team)
    db.flush()
    for member in members:
        db.add(TeamMember(team_id=team.id, user_id=member.id))
    if leader_id is not None and leader_id not in {m.id for m in members}:
        db.add(TeamMember(team_id=team.id, user_id=leader_id))
    db.commit()
    return get_team(db, team.id)


def update_team(
    db: Session,
    team_id: int,
    *,
    team_name: str | None = None,
    leader_id: int | None = None,
    member_ids: list[int] | None = None,
    clear_leader: bool = False,
) -> Team:
    team = get_team(db, team_id)
    if team_name is not None:
        stripped = team_name.strip()
        duplicate = db.scalar(select(Team).where(Team.team_name == stripped, Team.id != team_id))
        if duplicate is not None:
            raise ConflictError(f"Team '{stripped}' already exists")
        team.team_name = stripped
    if clear_leader:
        team.leader_id = None
    elif leader_id is not None:
        if db.get(User, leader_id) is None:
            raise ValidationError(f"Leader user {leader_id} not found")
        team.leader_id = leader_id
    if member_ids is not None:
        members = _validate_member_ids(db, member_ids)
        team.memberships.clear()
        db.flush()
        member_set = {m.id for m in members}
        for member in members:
            db.add(TeamMember(team_id=team.id, user_id=member.id))
        if team.leader_id is not None and team.leader_id not in member_set:
            db.add(TeamMember(team_id=team.id, user_id=team.leader_id))
    db.commit()
    db.expire(team)
    return get_team(db, team_id)


def delete_team(db: Session, team_id: int) -> None:
    team = get_team(db, team_id)
    db.delete(team)
    db.commit()
