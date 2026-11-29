from datetime import datetime

from pydantic import BaseModel, Field


class AlertOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    title: str
    severity: str
    status: str
    source: str
    details: str | None = None
    risk_score: float
    created_at: datetime
    acknowledged_by: str | None = None
    acknowledged_at: datetime | None = None
    resolved_at: datetime | None = None


class AlertUpdate(BaseModel):
    status: str | None = Field(default=None, pattern="^(open|acknowledged|resolved)$")


class IncidentOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    alert_id: int | None = None
    title: str
    description: str | None = None
    severity: str
    status: str
    assigned_to: str | None = None
    created_by: str | None = None
    created_at: datetime
    updated_at: datetime
    notes: str | None = None


class IncidentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    severity: str = Field(default="medium", pattern="^(low|medium|high|critical)$")
    assigned_to: str | None = None
    alert_id: int | None = None


class IncidentUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    severity: str | None = Field(default=None, pattern="^(low|medium|high|critical)$")
    status: str | None = Field(default=None, pattern="^(open|investigating|resolved|closed)$")
    assigned_to: str | None = None
    notes: str | None = None
