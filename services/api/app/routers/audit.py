from sqlalchemy import select
from sqlalchemy.orm import Session

from fastapi import APIRouter, Depends, Query

from app.db import get_db
from app.models import AuditEvent
from app.schemas import AuditOut

router = APIRouter(prefix="/audit")


@router.get("/recent", response_model=list[AuditOut])
def recent_audit(
    db: Session = Depends(get_db),
    limit: int = Query(100, ge=1, le=500),
):
    rows = (
        db.execute(select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit))
        .scalars()
        .all()
    )
    return [
        AuditOut(
            id=r.id,
            event_type=r.event_type,
            summary=r.summary,
            detail=r.detail,
            actor=r.actor,
            created_at=r.created_at,
        )
        for r in rows
    ]
