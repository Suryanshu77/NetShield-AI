from datetime import datetime

from pydantic import BaseModel, Field


class MLModelOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    name: str
    model_type: str
    version: str
    features: list | None = None
    metrics: dict | None = None
    created_by: str | None = None
    created_at: datetime
    is_active: bool


class TrainingRunOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    dataset_name: str
    model_id: int | None = None
    status: str
    metrics: dict | None = None
    error_message: str | None = None
    created_by: str | None = None
    started_at: datetime
    finished_at: datetime | None = None


class TrainRequest(BaseModel):
    file_name: str | None = None
    dataset_name: str | None = None
    model_name: str | None = None
    max_rows: int | None = Field(default=None, ge=10, le=200000)


class PredictRequest(BaseModel):
    file_name: str | None = None
    model_id: int | None = None
    max_rows: int | None = Field(default=None, ge=1, le=200000)
    generate_alerts: bool = True


class PredictionOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    model_id: int | None = None
    source: str
    record_ref: str | None = None
    is_anomaly: bool
    attack_type: str
    confidence: float
    risk_score: float
    details: dict | None = None
    created_at: datetime


class PredictionSummary(BaseModel):
    model_id: int | None = None
    total: int
    anomalies: int
    by_attack: dict[str, int]
    avg_risk_score: float
    alerts_created: int
