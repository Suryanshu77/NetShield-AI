from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from core.deps import get_client_ip, require_permission
from core.permissions import PERMISSION_TEAMS_READ, PERMISSION_TEAMS_WRITE
from db.base import get_db
from db.models import Team, User
from schemas.core import MessageResponse, TeamCreate, TeamOut, TeamUpdate
from services import directory_service
from services.audit_service import record_audit

router = APIRouter(prefix="/teams", tags=["teams"])


def serialize_team(team: Team) -> TeamOut:
    member_details = [
        {"id": m.user.id, "name": m.user.name, "email": m.user.email}
        for m in team.memberships
        if m.user is not None
    ]
    return TeamOut(
        id=team.id,
        team_name=team.team_name,
        leader=team.leader.name if team.leader else None,
        leader_id=team.leader_id,
        members=[m["name"] for m in member_details],
        member_details=member_details,
        created_at=team.created_at,
    )


def _handle_service_error(exc: directory_service.UserServiceError):
    if isinstance(exc, directory_service.NotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, directory_service.ConflictError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if isinstance(exc, directory_service.ValidationError):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("", response_model=list[TeamOut])
def get_teams(
    _: User = Depends(require_permission(PERMISSION_TEAMS_READ)),
    db: Session = Depends(get_db),
):
    return [serialize_team(t) for t in directory_service.list_teams(db)]


@router.post("", response_model=TeamOut, status_code=status.HTTP_201_CREATED)
def create_team(
    payload: TeamCreate,
    request: Request,
    current_user: User = Depends(require_permission(PERMISSION_TEAMS_WRITE)),
    db: Session = Depends(get_db),
):
    try:
        team = directory_service.create_team(
            db,
            team_name=payload.team_name,
            leader_id=payload.leader_id,
            member_ids=payload.member_ids,
        )
    except directory_service.UserServiceError as exc:
        _handle_service_error(exc)
    record_audit(
        db,
        action=f"Created team {team.team_name}",
        user_id=current_user.id,
        user_name=current_user.name,
        category="team_management",
        ip_address=get_client_ip(request),
        commit=True,
    )
    return serialize_team(team)


@router.put("/{team_id}", response_model=TeamOut)
def update_team(
    team_id: int,
    payload: TeamUpdate,
    request: Request,
    current_user: User = Depends(require_permission(PERMISSION_TEAMS_WRITE)),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude_unset=True)
    clear_leader = "leader_id" in payload.model_fields_set and payload.leader_id is None
    try:
        team = directory_service.update_team(
            db,
            team_id,
            team_name=data.get("team_name"),
            leader_id=data.get("leader_id"),
            member_ids=data.get("member_ids"),
            clear_leader=clear_leader,
        )
    except directory_service.UserServiceError as exc:
        _handle_service_error(exc)
    record_audit(
        db,
        action=f"Updated team {team.team_name}",
        user_id=current_user.id,
        user_name=current_user.name,
        category="team_management",
        ip_address=get_client_ip(request),
        commit=True,
    )
    return serialize_team(team)


@router.delete("/{team_id}", response_model=MessageResponse)
def delete_team(
    team_id: int,
    request: Request,
    current_user: User = Depends(require_permission(PERMISSION_TEAMS_WRITE)),
    db: Session = Depends(get_db),
):
    try:
        team = directory_service.get_team(db, team_id)
        name = team.team_name
        directory_service.delete_team(db, team_id)
    except directory_service.UserServiceError as exc:
        _handle_service_error(exc)
    record_audit(
        db,
        action=f"Deleted team {name}",
        user_id=current_user.id,
        user_name=current_user.name,
        category="team_management",
        ip_address=get_client_ip(request),
        commit=True,
    )
    return MessageResponse(message="Team deleted")
