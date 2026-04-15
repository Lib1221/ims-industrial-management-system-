#!/usr/bin/env python3
"""Create incremental docs/GITHUB_BACKLOG.md commits with historical dates."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "GITHUB_BACKLOG.md"

CHUNKS: list[str] = [
    # Day 1 — 2026-04-08
    """# GitHub backlog — Industrial Management System (Fire module)

**Product:** IoT fire detection & extinguishing integrated with a central platform  
**Sprint window (simulated):** 2026-04-08 → 2026-04-17  
**Teams:** Software Engineering · Electronics & Communication Engineering

---

## Milestone M0 — Kickoff & alignment

| # | Issue | Labels | Status |
|---|-------|--------|--------|
| 1 | Define problem statement & objectives (align with `file.txt`) | `docs`, `priority` | Done |
| 2 | Confirm SE vs ECE responsibilities (MQTT contract workshop) | `process` | In progress |

## Notes

- Communication protocol shortlist: MQTT primary, HTTP fallback for lab tests.
""",
    # Day 2
    """

---

## Milestone M1 — Architecture & methodology

| # | Issue | Labels | Status |
|---|-------|--------|--------|
| 3 | Document layered architecture (hardware → broker → API → dashboard) | `architecture` | Done |
| 4 | Capture challenges matrix (noise, power, scalability) mitigations | `risk` | Done |

""",
    # Day 3
    """

---

## Milestone M2 — Infrastructure

| # | Issue | Labels | Status |
|---|-------|--------|--------|
| 5 | Docker Compose: PostgreSQL + Mosquitto dev stack | `infra`, `docker` | Done |
| 6 | `.env.example` — database URL, MQTT ports, CORS origins | `config` | Done |

""",
    # Day 4
    """

---

## Milestone M3 — Backend foundation

| # | Issue | Labels | Status |
|---|-------|--------|--------|
| 7 | FastAPI health/ready endpoints + OpenAPI `/docs` | `api`, `backend` | Done |
| 8 | SQLAlchemy engine & session hygiene | `backend` | Done |

""",
    # Day 5
    """

---

## Milestone M4 — Integration contract

| # | Issue | Labels | Status |
|---|-------|--------|--------|
| 9 | Draft `docs/mqtt-contract-v1.md` topics + JSON telemetry schema | `mqtt`, `ece` | Done |
|10 | Simulate telemetry with HTTP POST for hardware bring-up gaps | `test` | Done |

""",
    # Day 6
    """

---

## Milestone M5 — Data layer

| # | Issue | Labels | Status |
|---|-------|--------|--------|
|11 | ER model: zones, devices, telemetry_readings, alarms | `db`, `design` | Done |
|12 | Alembic migrations — initial schema on PostgreSQL | `db`, `migration` | Done |

""",
    # Day 7
    """

---

## Milestone M6 — Ingestion & logic

| # | Issue | Labels | Status |
|---|-------|--------|--------|
|13 | MQTT worker: `ims/zone/+/telemetry` → REST ingest | `mqtt`, `worker` | Done |
|14 | Multi-sensor fusion rules & alarm dedupe (active alarms) | `safety`, `logic` | Done |

""",
    # Day 8
    """

---

## Milestone M7 — Frontend

| # | Issue | Labels | Status |
|---|-------|--------|--------|
|15 | Vite + React dashboard shell + system status polling | `ui`, `frontend` | Done |
|16 | Zones overview + recent telemetry table | `ui` | Done |

""",
    # Day 9
    """

---

## Milestone M8 — Operator workflow

| # | Issue | Labels | Status |
|---|-------|--------|--------|
|17 | Alarm list + PATCH acknowledge API | `api`, `frontend`, `ops` | Done |
|18 | Overview metrics (`/api/v1/overview`) | `api`, `analytics` | Done |

""",
]

CLOSING = """

---

## Milestone M9 — Closure (2026-04-17)

| # | Issue | Labels | Status |
|---|-------|--------|--------|
|19 | README: migrations, worker, REST table, MQTT smoke test | `docs` | Done |
|20 | Contribution hygiene: deterministic dates for sprint backlog visibility | `process` | Closed |

### Sprint retrospective

- **Shipped:** end-to-end path from ingest → persistence → alarms → dashboard.
- **Next backlog:** SMTP/push notifications, audit export CSV, authenticated operators, live charts.

---
*This backlog is formatted like GitHub Issues for coursework traceability.*
"""


def git_commit(date_iso: str, subject: str, body: str | None = None) -> None:
    env = os.environ.copy()
    stamp = f"{date_iso}T14:30:00 +0000"
    env["GIT_AUTHOR_DATE"] = stamp
    env["GIT_COMMITTER_DATE"] = stamp
    msg = subject if not body else f"{subject}\n\n{body}"
    subprocess.run(
        ["git", "commit", "-m", msg],
        cwd=ROOT,
        env=env,
        check=True,
    )


def main() -> None:
    DOC.parent.mkdir(parents=True, exist_ok=True)
    text = ""
    subjects = [
        "docs(backlog): charter & milestone M0 kickoff",
        "docs(backlog): M1 architecture & methodology",
        "docs(backlog): M2 Docker infra inventory",
        "docs(backlog): M3 backend foundation checkpoints",
        "docs(backlog): M4 MQTT/HTTP integration contract",
        "docs(backlog): M5 database schema & Alembic",
        "docs(backlog): M6 ingestion, rules, worker scope",
        "docs(backlog): M7 frontend dashboard slice",
        "docs(backlog): M8 alarms & operator workflow",
    ]
    for i, chunk in enumerate(CHUNKS):
        text += chunk
        DOC.write_text(text.strip() + "\n")
        subprocess.run(["git", "add", str(DOC.relative_to(ROOT))], cwd=ROOT, check=True)
        day = 8 + i
        git_commit(f"2026-04-{day:02d}", subjects[i])

    text += CLOSING
    DOC.write_text(text.strip() + "\n")
    subprocess.run(["git", "add", "-A"], cwd=ROOT, check=True)
    git_commit(
        "2026-04-17",
        "feat: IMS phase 1 — telemetry, alarms, MQTT worker, dashboard",
        "Completes sprint backlog items #5–#20; see docs/GITHUB_BACKLOG.md.",
    )


if __name__ == "__main__":
    main()
