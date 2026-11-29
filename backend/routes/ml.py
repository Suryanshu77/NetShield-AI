from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.deps import get_current_user, require_permission
from core.permissions import (
    PERMISSION_ALERTS_MANAGE,
    PERMISSION_ALERTS_READ,
    PERMISSION_INCIDENTS_MANAGE,
    PERMISSION_INCIDENTS_READ,
    PERMISSION_ML_READ,
    PERMISSION_ML_TRAIN,
    PERMISSION_MONITORING_CONTROL,
)
from db.base import get_db
from db.models import User
from db.models_ml import Alert, Incident, MLModel, Prediction, TrainingRun
from schemas.alerts import AlertOut, AlertUpdate, IncidentCreate, IncidentOut, IncidentUpdate
from schemas.ml import (
    MLModelOut,
    PredictRequest,
    PredictionOut,
    PredictionSummary,
    TrainRequest,
    TrainingRunOut,
)
from services import ml_service

router = APIRouter(tags=["ml"])


# ---------------------------------------------------------------- models
@router.get("/ml/models", response_model=list[MLModelOut])
def list_models(
    _: User = Depends(require_permission(PERMISSION_ML_READ)),
    db: Session = Depends(get_db),
):
    return ml_service.list_models(db)


@router.get("/ml/models/{model_id}", response_model=MLModelOut)
def get_model(
    model_id: int,
    _: User = Depends(require_permission(PERMISSION_ML_READ)),
    db: Session = Depends(get_db),
):
    model = ml_service.get_model(db, model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    return model


# ---------------------------------------------------------------- training
@router.post("/ml/train", response_model=TrainingRunOut, status_code=status.HTTP_201_CREATED)
def train(
    payload: TrainRequest,
    current_user: User = Depends(require_permission(PERMISSION_ML_TRAIN)),
    db: Session = Depends(get_db),
):
    try:
        model, run = ml_service.train_model(
            db,
            file_name=payload.file_name,
            dataset_name=payload.dataset_name or payload.file_name,
            model_name=payload.model_name,
            max_rows=payload.max_rows,
            created_by=current_user.name,
        )
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return run


@router.get("/ml/training-runs", response_model=list[TrainingRunOut])
def training_runs(
    _: User = Depends(require_permission(PERMISSION_ML_READ)),
    db: Session = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=100),
):
    return list(db.scalars(select(TrainingRun).order_by(TrainingRun.id.desc()).limit(limit)).all())


# ---------------------------------------------------------------- prediction
@router.post("/ml/predict", response_model=PredictionSummary)
def predict(
    payload: PredictRequest,
    current_user: User = Depends(require_permission(PERMISSION_MONITORING_CONTROL)),
    db: Session = Depends(get_db),
):
    try:
        summary, preds = ml_service.predict_dataset(
            db,
            file_name=payload.file_name,
            model_id=payload.model_id,
            max_rows=payload.max_rows,
            generate_alerts=payload.generate_alerts,
            created_by=current_user.name,
        )
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return summary


@router.get("/ml/predictions", response_model=list[PredictionOut])
def list_predictions(
    _: User = Depends(require_permission(PERMISSION_ML_READ)),
    db: Session = Depends(get_db),
    limit: int = Query(default=100, ge=1, le=500),
    anomalies_only: bool = Query(default=False),
):
    from sqlalchemy import select

    q = select(Prediction).order_by(Prediction.id.desc())
    if anomalies_only:
        q = q.where(Prediction.is_anomaly.is_(True))
    return list(db.scalars(q.limit(limit)).all())


# ---------------------------------------------------------------- alerts
alerts_router = APIRouter(tags=["alerts"])


@alerts_router.get("/alerts", response_model=list[AlertOut])
def list_alerts(
    _: User = Depends(require_permission(PERMISSION_ALERTS_READ)),
    db: Session = Depends(get_db),
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
):
    from sqlalchemy import select

    q = select(Alert).order_by(Alert.id.desc())
    if status_filter:
        q = q.where(Alert.status == status_filter)
    return list(db.scalars(q.limit(limit)).all())


@alerts_router.patch("/alerts/{alert_id}", response_model=AlertOut)
def update_alert(
    alert_id: int,
    payload: AlertUpdate,
    current_user: User = Depends(require_permission(PERMISSION_ALERTS_MANAGE)),
    db: Session = Depends(get_db),
):
    alert = db.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    if payload.status:
        alert.status = payload.status
        from datetime import datetime, timezone

        if payload.status == "acknowledged":
            alert.acknowledged_by = current_user.name
            alert.acknowledged_at = datetime.now(timezone.utc)
        if payload.status == "resolved":
            alert.resolved_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(alert)
    return alert


# ---------------------------------------------------------------- incidents
@alerts_router.get("/incidents", response_model=list[IncidentOut])
def list_incidents(
    _: User = Depends(require_permission(PERMISSION_INCIDENTS_READ)),
    db: Session = Depends(get_db),
    limit: int = Query(default=100, ge=1, le=500),
):
    from sqlalchemy import select

    return list(db.scalars(select(Incident).order_by(Incident.id.desc()).limit(limit)).all())


@alerts_router.post("/incidents", response_model=IncidentOut, status_code=status.HTTP_201_CREATED)
def create_incident(
    payload: IncidentCreate,
    current_user: User = Depends(require_permission(PERMISSION_INCIDENTS_MANAGE)),
    db: Session = Depends(get_db),
):
    incident = Incident(
        title=payload.title,
        description=payload.description,
        severity=payload.severity,
        assigned_to=payload.assigned_to,
        alert_id=payload.alert_id,
        created_by=current_user.name,
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


@alerts_router.patch("/incidents/{incident_id}", response_model=IncidentOut)
def update_incident(
    incident_id: int,
    payload: IncidentUpdate,
    current_user: User = Depends(require_permission(PERMISSION_INCIDENTS_MANAGE)),
    db: Session = Depends(get_db),
):
    incident = db.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    if payload.title is not None:
        incident.title = payload.title
    if payload.description is not None:
        incident.description = payload.description
    if payload.severity is not None:
        incident.severity = payload.severity
    if payload.status is not None:
        incident.status = payload.status
    if payload.assigned_to is not None:
        incident.assigned_to = payload.assigned_to
    if payload.notes is not None:
        incident.notes = payload.notes
    db.commit()
    db.refresh(incident)
    return incident
