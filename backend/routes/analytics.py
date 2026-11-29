from fastapi import APIRouter, Depends

from core.deps import require_permission
from core.permissions import PERMISSION_ML_READ, PERMISSION_MONITORING_READ
from db.base import get_db
from db.models import User
from services.ml_service import analytics_summary
from services.monitoring_service import compute_traffic_overview

router = APIRouter(tags=["analytics"])


@router.get("/analytics/summary")
def summary(
    _: User = Depends(require_permission(PERMISSION_MONITORING_READ)),
    db=Depends(get_db),
):
    overview = compute_traffic_overview(db, hours=24)
    ml = analytics_summary(db)
    return {"traffic": overview, "ml": ml}


@router.get("/analytics/risk-distribution")
def risk_distribution(
    _: User = Depends(require_permission(PERMISSION_ML_READ)),
    db=Depends(get_db),
):
    from sqlalchemy import func, select

    from db.models_ml import Prediction

    rows = db.execute(
        select(Prediction.risk_score).order_by(Prediction.id.desc()).limit(1000)
    ).all()
    buckets = {"0-0.25": 0, "0.25-0.5": 0, "0.5-0.75": 0, "0.75-1.0": 0}
    for (r,) in rows:
        if r < 0.25:
            buckets["0-0.25"] += 1
        elif r < 0.5:
            buckets["0.25-0.5"] += 1
        elif r < 0.75:
            buckets["0.5-0.75"] += 1
        else:
            buckets["0.75-1.0"] += 1
    return buckets
