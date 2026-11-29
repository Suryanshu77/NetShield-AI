from sqlalchemy import select
from sqlalchemy.orm import Session

from core.config import settings
from core.permissions import ROLE_ADMIN, ROLE_ANALYST
from core.security import hash_password
from db.base import SessionLocal
from db.models import Team, TeamMember, User

DEFAULT_USERS = [
    {
        "name": "Rahul",
        "email": "rahul@gmail.com",
        "password": "123456",
        "role": ROLE_ANALYST,
    },
    {
        "name": "Rohit",
        "email": "admin@gmail.com",
        "password": "admin123",
        "role": ROLE_ADMIN,
    },
]

DEFAULT_TEAMS = [
    {"team_name": "Alpha", "leader_email": "admin@gmail.com", "member_emails": ["rahul@gmail.com"]},
    {"team_name": "Beta", "leader_email": None, "member_emails": []},
]


def seed_database(db: Session | None = None) -> bool:
    import os

    from core.config import settings

    if settings.environment == "production" and os.getenv("NETSHIELD_SEED_DEMO") != "true":
        return False
    own_session = db is None
    if own_session:
        db = SessionLocal()
    try:
        existing_count = db.scalar(select(User.id).limit(1))
        if existing_count is not None:
            return False

        users_by_email: dict[str, User] = {}
        for spec in DEFAULT_USERS:
            user = User(
                name=spec["name"],
                email=spec["email"],
                hashed_password=hash_password(spec["password"]),
                role=spec["role"],
                is_active=True,
            )
            db.add(user)
            users_by_email[spec["email"]] = user
        db.flush()

        for spec in DEFAULT_TEAMS:
            leader = users_by_email.get(spec["leader_email"]) if spec["leader_email"] else None
            team = Team(team_name=spec["team_name"], leader_id=leader.id if leader else None)
            db.add(team)
            db.flush()
            member_emails = set(spec["member_emails"])
            if leader is not None:
                member_emails.add(leader.email)
            for email in member_emails:
                member = users_by_email.get(email)
                if member is not None:
                    db.add(TeamMember(team_id=team.id, user_id=member.id))

        db.commit()
        return True
    except Exception:
        db.rollback()
        raise
    finally:
        if own_session:
            db.close()


if __name__ == "__main__":
    created = seed_database()
    print("Database seeded." if created else "Database already contains data; skipped seeding.")
    print(f"Environment: {settings.environment}")
