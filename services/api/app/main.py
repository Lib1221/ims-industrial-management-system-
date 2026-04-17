"""
IMS API — telemetry, alarms, zones, MQTT-backed ingestion (worker).
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import cors_origin_list, settings
from app.db import check_db, get_engine, get_session_factory
from app.routers import api_router
from app.services.ingest import seed_demo_if_empty
from app.services.users_seed import seed_admin_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI):
    sess = get_session_factory()()
    try:
        seeded_zones = seed_demo_if_empty(sess)
        seeded_admin = seed_admin_if_empty(sess)
        if seeded_zones or seeded_admin:
            sess.commit()
        else:
            sess.rollback()
    finally:
        sess.close()
    yield


app = FastAPI(
    title=settings.api_title,
    version="1.0.0",
    lifespan=lifespan,
    swagger_ui_parameters={"persistAuthorization": True},
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origin_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "ims-api"}


@app.get("/ready")
def ready():
    try:
        check_db(get_engine())
        return {"status": "ready", "database": "ok"}
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "database": "error", "detail": str(e)},
        )


@app.get("/api/v1/status")
def system_status():
    db_ok = False
    db_detail: str | None = None
    try:
        check_db(get_engine())
        db_ok = True
    except Exception as e:
        db_detail = str(e)
    return {
        "module": "fire-detection",
        "service": settings.api_title,
        "api": {"status": "ok"},
        "database": {
            "status": "ok" if db_ok else "error",
            "detail": db_detail,
        },
    }


@app.get("/")
def root():
    return {
        "message": "Industrial Management System API",
        "docs": "/docs",
        "telemetry": "/api/v1/telemetry",
        "devices": "/api/v1/devices",
        "zones": "/api/v1/zones",
        "alarms": "/api/v1/alarms",
        "overview": "/api/v1/overview",
        "audit": "/api/v1/audit/recent",
        "export_alarms_csv": "/api/v1/export/alarms.csv",
        "export_telemetry_csv": "/api/v1/export/telemetry.csv",
        "login": "/api/v1/auth/login",
        "telemetry_series": "/api/v1/telemetry/series",
        "device_command": "/api/v1/control/devices/{external_id}/command",
    }
