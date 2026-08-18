from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

import os
import threading

from services.packet_capture_psutil import start_sniffing

from routes.auth import router as auth_router
from routes.users import router as users_router
from routes.teams import router as teams_router
from routes.audit import router as audit_router
from routes.network import router as network_router
from routes.ai import router as ai_router
from routes.report import router as report_router
from routes.alerts import router as alerts_router
from routes.incidents import router as incidents_router
from routes.analytics import router as analytics_router
from routes.timeline import router as timeline_router
from routes.threat_stats import router as threat_stats_router
from routes.traffic import router as traffic_router


app = FastAPI()

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "build")

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:8080",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:8080",
]

RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL")
if RENDER_URL:
    ALLOWED_ORIGINS.append(RENDER_URL)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/intrusion-report")
def intrusion_report():
    from routes.ai import prediction_history

    total = len(prediction_history)
    if total == 0:
        return {
            "records_analyzed": 0,
            "normal_traffic": 0,
            "attacks_detected": 0,
            "detection_rate": 0,
            "risk_summary": {"Low": 0, "Medium": 0, "High": 0, "Critical": 0},
            "threat_summary": {},
        }

    normal = sum(1 for p in prediction_history if p["threat"] == "Normal")
    attacks = total - normal

    risk_summary = {"Low": 0, "Medium": 0, "High": 0, "Critical": 0}
    threat_summary = {}
    for p in prediction_history:
        risk_summary[p["severity"]] = risk_summary.get(p["severity"], 0) + 1
        threat_summary[p["threat"]] = threat_summary.get(p["threat"], 0) + 1

    return {
        "records_analyzed": total,
        "normal_traffic": normal,
        "attacks_detected": attacks,
        "detection_rate": round((attacks / total) * 100, 2) if total > 0 else 0,
        "risk_summary": risk_summary,
        "threat_summary": threat_summary,
    }


# -----------------------------
# Include Routers
# -----------------------------

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(teams_router)
app.include_router(audit_router)
app.include_router(network_router)
app.include_router(ai_router)
app.include_router(report_router)
app.include_router(incidents_router)
app.include_router(traffic_router)

app.include_router(
    alerts_router,
    prefix="/alerts",
    tags=["Alerts"]
)

app.include_router(
    incidents_router,
    prefix="/incidents",
    tags=["Incidents"]
)

app.include_router(
    analytics_router,
    prefix="/analytics",
    tags=["Analytics"]
)

app.include_router(
    timeline_router,
    prefix="/timeline",
    tags=["Timeline"]
)

app.include_router(
    threat_stats_router,
    prefix="/threat-stats",
    tags=["Threat Statistics"]
)

# -----------------------------
# Start Live Network Stats (psutil only, no Scapy)
# -----------------------------

threading.Thread(
    target=start_sniffing,
    daemon=True
).start()

# -----------------------------
# Serve Frontend Static Files
# -----------------------------

if os.path.isdir(FRONTEND_DIR):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIR, "assets")), name="assets")

    @app.get("/{full_path:path}")
    def serve_react(full_path: str):
        file_path = os.path.join(FRONTEND_DIR, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))
