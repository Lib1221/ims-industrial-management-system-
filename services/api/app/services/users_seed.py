import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import User
from app.security import hash_password

log = logging.getLogger(__name__)


def seed_admin_if_empty(session: Session) -> bool:
    """Create default admin user when users table is empty."""
    n = session.execute(select(func.count()).select_from(User)).scalar_one()
    if n and int(n) > 0:
        return False

    pwd = settings.admin_initial_password.strip()
    if not pwd:
        log.warning("No admin user seeded: ADMIN_INITIAL_PASSWORD empty")
        return False

    session.add(
        User(
            username=settings.admin_username.strip().lower(),
            hashed_password=hash_password(pwd),
            role="admin",
            disabled=False,
        )
    )
    log.info("Seeded bootstrap admin user %s", settings.admin_username)
    return True
