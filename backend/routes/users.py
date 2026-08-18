from fastapi import APIRouter
from data.users import users
from data.teams import teams

router = APIRouter()


@router.get("/users")
def get_users():
    enriched = []
    for u in users:
        enriched.append({
            "id": u["id"],
            "full_name": u["name"],
            "email": u["email"],
            "role": u["role"],
            "team_id": None,
        })
    return {"users": enriched}


@router.get("/auth/me")
def get_current_user():
    if users:
        u = users[0]
        return {
            "user": {
                "full_name": u["name"],
                "email": u["email"],
                "role": u["role"],
            }
        }
    return {"user": {"full_name": "User", "email": "user@example.com", "role": "Security Analyst"}}
