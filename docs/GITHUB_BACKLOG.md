# GitHub backlog — Industrial Management System (Fire module)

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


---

## Milestone M1 — Architecture & methodology

| # | Issue | Labels | Status |
|---|-------|--------|--------|
| 3 | Document layered architecture (hardware → broker → API → dashboard) | `architecture` | Done |
| 4 | Capture challenges matrix (noise, power, scalability) mitigations | `risk` | Done |



---

## Milestone M2 — Infrastructure

| # | Issue | Labels | Status |
|---|-------|--------|--------|
| 5 | Docker Compose: PostgreSQL + Mosquitto dev stack | `infra`, `docker` | Done |
| 6 | `.env.example` — database URL, MQTT ports, CORS origins | `config` | Done |



---

## Milestone M3 — Backend foundation

| # | Issue | Labels | Status |
|---|-------|--------|--------|
| 7 | FastAPI health/ready endpoints + OpenAPI `/docs` | `api`, `backend` | Done |
| 8 | SQLAlchemy engine & session hygiene | `backend` | Done |



---

## Milestone M4 — Integration contract

| # | Issue | Labels | Status |
|---|-------|--------|--------|
| 9 | Draft `docs/mqtt-contract-v1.md` topics + JSON telemetry schema | `mqtt`, `ece` | Done |
|10 | Simulate telemetry with HTTP POST for hardware bring-up gaps | `test` | Done |



---

## Milestone M5 — Data layer

| # | Issue | Labels | Status |
|---|-------|--------|--------|
|11 | ER model: zones, devices, telemetry_readings, alarms | `db`, `design` | Done |
|12 | Alembic migrations — initial schema on PostgreSQL | `db`, `migration` | Done |



---

## Milestone M6 — Ingestion & logic

| # | Issue | Labels | Status |
|---|-------|--------|--------|
|13 | MQTT worker: `ims/zone/+/telemetry` → REST ingest | `mqtt`, `worker` | Done |
|14 | Multi-sensor fusion rules & alarm dedupe (active alarms) | `safety`, `logic` | Done |



---

## Milestone M7 — Frontend

| # | Issue | Labels | Status |
|---|-------|--------|--------|
|15 | Vite + React dashboard shell + system status polling | `ui`, `frontend` | Done |
|16 | Zones overview + recent telemetry table | `ui` | Done |



---

## Milestone M8 — Operator workflow

| # | Issue | Labels | Status |
|---|-------|--------|--------|
|17 | Alarm list + PATCH acknowledge API | `api`, `frontend`, `ops` | Done |
|18 | Overview metrics (`/api/v1/overview`) | `api`, `analytics` | Done |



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
