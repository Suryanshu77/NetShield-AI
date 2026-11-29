from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    message: str
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    role: str = Field(default="Security Analyst")


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    role: str | None = None
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=6, max_length=128)


class TeamMemberOut(BaseModel):
    id: int
    name: str
    email: str


class TeamOut(BaseModel):
    id: int
    team_name: str
    leader: str | None = None
    leader_id: int | None = None
    members: list[str] = []
    member_details: list[TeamMemberOut] = []
    created_at: datetime


class TeamCreate(BaseModel):
    team_name: str = Field(min_length=1, max_length=120)
    leader_id: int | None = None
    member_ids: list[int] = []


class TeamUpdate(BaseModel):
    team_name: str | None = Field(default=None, min_length=1, max_length=120)
    leader_id: int | None = None
    member_ids: list[int] | None = None


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user: str
    action: str
    category: str
    ip_address: str | None = None
    details: str | None = None
    created_at: datetime


class AuditLogCreate(BaseModel):
    action: str = Field(min_length=1, max_length=255)
    category: str = Field(default="general", max_length=50)
    details: str | None = None


class MessageResponse(BaseModel):
    message: str
