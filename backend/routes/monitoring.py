import asyncio
import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Request, WebSocket, WebSocketDisconnect, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.deps import get_current_user, get_client_ip, require_permission
from core.permissions import PERMISSION_MONITORING_CONTROL, PERMISSION_MONITORING_READ
from db.base import get_db
from db.models import User
from db.models_network import CaptureSession, DatasetRun, PacketRecord
from schemas.monitoring import (
    CaptureSessionOut,
    DatasetRunOut,
    InterfaceListResponse,
    PacketListResponse,
    StartCaptureRequest,
    TrafficOverview,
)
from services import dataset_service
from services.audit_service import record_audit
from services.monitoring_service import (
    MonitoringError,
    compute_timeline,
    compute_traffic_overview,
    monitoring_manager,
)

router = APIRouter(tags=["monitoring"])


# ------------------------------------------------------------------ interfaces
@router.get("/monitoring/interfaces", response_model=InterfaceListResponse)
def get_interfaces(_: User = Depends(require_permission(PERMISSION_MONITORING_READ))):
    from services.packet_capture import SCAPY_AVAILABLE, list_interfaces

    return InterfaceListResponse(
        interfaces=list_interfaces(),
        scapy_available=SCAPY_AVAILABLE,
        capture_supported=SCAPY_AVAILABLE,
    )


# --------------------------------------------------------------- live capture
@router.post("/monitoring/capture/start", response_model=CaptureSessionOut, status_code=status.HTTP_201_CREATED)
def start_capture(
    payload: StartCaptureRequest,
    request: Request,
    current_user: User = Depends(require_permission(PERMISSION_MONITORING_CONTROL)),
    db: Session = Depends(get_db),
):
    try:
        session = monitoring_manager.start_capture(
            db, payload.interface, started_by=current_user.name
        )
    except MonitoringError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    record_audit(
        db,
        action=f"Started live capture on {payload.interface}",
        user_id=current_user.id,
        user_name=current_user.name,
        category="monitoring",
        ip_address=get_client_ip(request),
        commit=True,
    )
    return session


@router.post("/monitoring/capture/stop", response_model=CaptureSessionOut)
def stop_capture(
    request: Request,
    current_user: User = Depends(require_permission(PERMISSION_MONITORING_CONTROL)),
    db: Session = Depends(get_db),
):
    session = monitoring_manager.stop_capture(db)
    if session is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No capture is running")
    record_audit(
        db,
        action=f"Stopped live capture on {session.interface}",
        user_id=current_user.id,
        user_name=current_user.name,
        category="monitoring",
        ip_address=get_client_ip(request),
        details=f"packets={session.packet_count} bytes={session.byte_count}",
        commit=True,
    )
    return session


@router.get("/monitoring/capture/status")
def capture_status(_: User = Depends(require_permission(PERMISSION_MONITORING_READ))):
    stats = monitoring_manager.current_stats()
    return {
        "running": monitoring_manager.is_running(),
        "session_id": monitoring_manager.active_session_id,
        "stats": stats,
        "recent_packets": monitoring_manager.recent_packets(50),
    }


@router.get("/monitoring/capture/sessions", response_model=list[CaptureSessionOut])
def list_capture_sessions(
    _: User = Depends(require_permission(PERMISSION_MONITORING_READ)),
    db: Session = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=100),
):
    return list(
        db.scalars(
            select(CaptureSession).order_by(CaptureSession.id.desc()).limit(limit)
        ).all()
    )


# ------------------------------------------------------------------- datasets
@router.get("/monitoring/datasets/files")
def dataset_files(_: User = Depends(require_permission(PERMISSION_MONITORING_READ))):
    return dataset_service.list_dataset_files()


@router.get("/monitoring/datasets/runs", response_model=list[DatasetRunOut])
def dataset_runs(
    _: User = Depends(require_permission(PERMISSION_MONITORING_READ)),
    db: Session = Depends(get_db),
):
    return dataset_service.get_dataset_runs(db)


@router.post("/monitoring/datasets/ingest", response_model=DatasetRunOut, status_code=status.HTTP_201_CREATED)
def ingest_dataset(
    payload: dict,
    request: Request,
    current_user: User = Depends(require_permission(PERMISSION_MONITORING_CONTROL)),
    db: Session = Depends(get_db),
):
    """Ingest a dataset CSV. Body: {file_name} (must exist in storage/datasets) or {file_path}."""
    file_name = payload.get("file_name")
    file_path = payload.get("file_path")
    max_rows = payload.get("max_rows")

    from core.config import settings

    if file_name:
        # prevent path traversal in file_name
        safe_name = Path(file_name).name
        candidate = settings.datasets_dir / safe_name
        if not candidate.exists():
            raise HTTPException(status_code=404, detail=f"Dataset file '{safe_name}' not found in storage/datasets")
        file_path = str(candidate)
    elif file_path:
        candidate = Path(file_path).resolve()
        try:
            candidate.relative_to(settings.datasets_dir.resolve())
        except ValueError:
            raise HTTPException(status_code=403, detail="file_path must be inside storage/datasets")
        if not candidate.exists():
            raise HTTPException(status_code=404, detail=f"Dataset file not found: {candidate}")
        file_path = str(candidate)
    if not file_path:
        raise HTTPException(status_code=422, detail="Provide 'file_name' or 'file_path'")

    try:
        run = dataset_service.ingest_dataset(
            db,
            file_path,
            dataset_name=payload.get("dataset_name") or (file_name or str(file_path)),
            created_by=current_user.name,
            max_rows=int(max_rows) if max_rows else None,
        )
    except dataset_service.DatasetError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    record_audit(
        db,
        action=f"Ingested dataset {run.dataset_name}",
        user_id=current_user.id,
        user_name=current_user.name,
        category="monitoring",
        ip_address=get_client_ip(request),
        details=f"imported={run.imported_packets} skipped={run.skipped_rows}",
        commit=True,
    )
    return run


# ------------------------------------------------------------------ statistics
@router.get("/monitoring/overview", response_model=TrafficOverview)
def traffic_overview(
    _: User = Depends(require_permission(PERMISSION_MONITORING_READ)),
    db: Session = Depends(get_db),
    hours: int = Query(default=24, ge=1, le=24 * 30),
):
    overview = compute_traffic_overview(db, hours=hours)
    overview["live"] = monitoring_manager.is_running()
    return overview


@router.get("/monitoring/timeline")
def traffic_timeline(
    _: User = Depends(require_permission(PERMISSION_MONITORING_READ)),
    db: Session = Depends(get_db),
    hours: int = Query(default=6, ge=1, le=48),
    bucket_minutes: int = Query(default=5, ge=1, le=60),
):
    return compute_timeline(db, hours=hours, bucket_minutes=bucket_minutes)


@router.get("/monitoring/packets", response_model=PacketListResponse)
def list_packets(
    _: User = Depends(require_permission(PERMISSION_MONITORING_READ)),
    db: Session = Depends(get_db),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    protocol: str | None = Query(default=None, max_length=20),
    source: str | None = Query(default=None, max_length=20),
):
    query = select(PacketRecord).order_by(PacketRecord.id.desc())
    conditions = []
    if protocol:
        conditions.append(PacketRecord.protocol == protocol.upper())
        query = query.where(PacketRecord.protocol == protocol.upper())
    if source:
        conditions.append(PacketRecord.source == source)
        query = query.where(PacketRecord.source == source)
    rows = list(db.scalars(query.limit(limit).offset(offset)).all())
    from sqlalchemy import func

    total = db.scalar(select(func.count(PacketRecord.id)).where(*conditions)) or 0
    return PacketListResponse(packets=rows, total=total)


@router.get("/monitoring/packets/export")
def export_packets(
    _: User = Depends(require_permission(PERMISSION_MONITORING_READ)),
    db: Session = Depends(get_db),
    limit: int = Query(default=1000, ge=1, le=10000),
):
    """Export stored packets as CSV download."""
    import csv
    import io
    from starlette.responses import StreamingResponse

    rows = db.scalars(select(PacketRecord).order_by(PacketRecord.id.desc()).limit(limit)).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "timestamp", "source", "protocol", "src_ip", "dst_ip", "src_port", "dst_port", "length", "flags", "info"])
    for r in rows:
        writer.writerow([r.id, r.timestamp, r.source, r.protocol, r.src_ip, r.dst_ip, r.src_port, r.dst_port, r.length, r.flags, r.info])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=packets.csv"},
    )


# ------------------------------------------------------------------- websocket
@router.websocket("/ws/monitoring")
async def monitoring_websocket(websocket: WebSocket):
    """Live packet + stats stream. Auth: ?token=<jwt> query parameter."""
    from core.security import decode_access_token
    from jwt import PyJWTError

    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4401, reason="Missing token")
        return
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
        jti = payload.get("jti", "")
    except (PyJWTError, ValueError, KeyError):
        await websocket.close(code=4401, reason="Invalid token")
        return

    from sqlalchemy import select

    from db.base import SessionLocal
    from db.models import User, UserSession

    db = SessionLocal()
    try:
        session = db.scalar(select(UserSession).where(UserSession.jti == jti))
        user = db.get(User, user_id)
        if session is None or session.revoked_at is not None or user is None or not user.is_active:
            await websocket.close(code=4401, reason="Session is no longer valid")
            return
    finally:
        db.close()

    await websocket.accept()
    queue = monitoring_manager.subscribe()
    try:
        # send current snapshot immediately
        await websocket.send_text(
            json.dumps({"type": "snapshot", "data": monitoring_manager.current_stats()})
        )
        while True:
            try:
                message = await asyncio.wait_for(queue.get(), timeout=15.0)
                await websocket.send_text(json.dumps(message, default=str))
            except asyncio.TimeoutError:
                await websocket.send_text(json.dumps({"type": "ping"}))
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        monitoring_manager.unsubscribe(queue)
