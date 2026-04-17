from fastapi import APIRouter

from app.routers import alarms, audit, auth, commands, devices, export, overview, telemetry, zones

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router, tags=["auth"])
api_router.include_router(devices.router, tags=["devices"])
api_router.include_router(zones.router, tags=["zones"])
api_router.include_router(telemetry.router, tags=["telemetry"])
api_router.include_router(alarms.router, tags=["alarms"])
api_router.include_router(overview.router, tags=["overview"])
api_router.include_router(audit.router, tags=["audit"])
api_router.include_router(export.router, tags=["export"])
api_router.include_router(commands.router, tags=["control"])
