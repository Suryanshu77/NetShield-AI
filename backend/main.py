import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from core.config import BASE_DIR, settings
from db.base import Base, engine
from db.seed import seed_database
import db.models_ml  # noqa: F401  (register ML/alert/incident tables)
from routes import analytics, audit, auth, ml, monitoring, teams, users
from services.monitoring_service import monitoring_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.environment != "production":
        Base.metadata.create_all(bind=engine)
    if settings.environment == "production":
        if settings.secret_key == "dev-only-change-me-in-production" or len(settings.secret_key) < 32:
            raise RuntimeError("NETSHIELD_SECRET_KEY must be set to a strong value in production")
        if settings.debug:
            raise RuntimeError("NETSHIELD_DEBUG must be false in production")
        if "*" in settings.cors_origin_list:
            raise RuntimeError("NETSHIELD_CORS_ORIGINS must not contain '*' in production")
    seed_database()
    for path in (settings.datasets_dir, settings.captures_dir, settings.models_dir):
        path.mkdir(parents=True, exist_ok=True)
    sample = settings.datasets_dir / "sample_flows.csv"
    if not sample.exists():
        try:
            import sys

            sys.path.insert(0, str(BASE_DIR))
            from scripts.generate_sample_dataset import generate

            generate(sample)
        except Exception:
            pass
    monitoring_manager.bind_loop(asyncio.get_running_loop())
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    if settings.debug:
        detail = str(exc)
    else:
        detail = "Internal server error"
    return JSONResponse(status_code=500, content={"detail": detail})


@app.get("/")
def home():
    if _FRONTEND_DIST.exists() and (_FRONTEND_DIST / "index.html").exists():
        return FileResponse(_FRONTEND_DIST / "index.html")
    return {
        "message": "Welcome to NetShield AI",
        "status": "Backend Running Successfully",
    }


@app.get("/health")
def health():
    from sqlalchemy import text

    from db.base import engine

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database unavailable: {exc}")
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(teams.router)
app.include_router(audit.router)
app.include_router(monitoring.router)
app.include_router(ml.router)
app.include_router(ml.alerts_router)
app.include_router(analytics.router)

# Serve the built frontend (single-service deployment) with SPA fallback.
from pathlib import Path

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

_FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if _FRONTEND_DIST.exists():
    _assets = _FRONTEND_DIST / "assets"
    if _assets.exists():
        app.mount("/assets", StaticFiles(directory=_assets), name="assets")

    @app.get("/{full_path:path}")
    async def spa_fallback(full_path: str, request: Request):
        accept = request.headers.get("accept", "")
        is_html = "text/html" in accept
        # API routes should 404 rather than return the SPA shell.
        api_prefixes = (
            "login", "logout", "auth", "users", "teams", "audit-logs",
            "monitoring", "ws", "ml", "alerts", "incidents", "analytics", "health",
        )
        if full_path.startswith(api_prefixes) and not is_html:
            raise HTTPException(status_code=404, detail="Not found")
        candidate = _FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(_FRONTEND_DIST / "index.html")
