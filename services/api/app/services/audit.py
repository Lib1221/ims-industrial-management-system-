from sqlalchemy.orm import Session

from app.models import AuditEvent


def log_event(
    session: Session,
    *,
    event_type: str,
    summary: str,
    detail: dict | None = None,
    actor: str | None = None,
) -> AuditEvent:
    row = AuditEvent(
        event_type=event_type,
        summary=summary,
        detail=detail,
        actor=actor,
    )
    session.add(row)
    return row
