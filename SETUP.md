# Industrial Management System — Fire Detection & Extinguishing Module

This document is the **setup and implementation guide** for the Software Engineering portion of the collaborative project with Electronics and Communication Engineering (ECE). It mirrors the scope described in `file.txt`: a centralized Industrial Management System with an **IoT-based fire detection and extinguishing module**, real-time monitoring, notifications, and event logging.

---

## 1. Project overview

### 1.1 Purpose

- Improve **safety**, **monitoring**, and **automation** in industrial settings by connecting physical sensors and actuators to a **central web platform**.
- Replace standalone fire systems with an **integrated** solution: sensors → microcontroller → network → backend → dashboard → alerts and (optional) remote control.

### 1.2 Collaboration split

| Team | Responsibility |
|------|----------------|
| **ECE** | Sensors (temperature, smoke, flame), ESP32 firmware, fire extinguishing hardware (e.g. pump/relay), local safety logic |
| **Software Engineering** | Backend APIs, database, real-time ingestion, web dashboard, notifications, audit logs, deployment |

### 1.3 Core software capabilities (from objectives)

- Real-time monitoring via a **web dashboard**
- **Multi-sensor verification** to reduce false alarms (logic may run on device, server, or both)
- **Automated** extinguishing triggers when policies are satisfied (coordinate with ECE on who authorizes actuation)
- **Notifications** to administrators
- **Event logging** for analysis, reporting, and compliance

### 1.4 Out of scope (explicit)

- Large-scale industrial rollout
- Advanced AI-based fire **prediction** (beyond rule/sensor fusion described in the document)

---

## 2. High-level architecture

Layers (as in the project document):

1. **Hardware layer (ECE)**  
   Sensors → ESP32 → actuation (pump/relay) with local safeguards.

2. **Communication layer**  
   **MQTT** (recommended: lightweight, pub/sub) and/or **HTTP** for telemetry and commands.  
   A **broker** (e.g. Mosquitto) sits between devices and your backend unless you use a cloud IoT hub.

3. **Software layer (this repo / your team)**  
   - Ingestion service (MQTT subscriber and/or HTTP API from devices)  
   - Application backend (REST and/or WebSocket for the dashboard)  
   - Database (telemetry, alarms, users, audit trail)  
   - Web frontend (dashboard, controls, history)  
   - Notification service (email, SMS gateway, or push — pick one for the prototype)

**Data flow (typical):**  
ESP32 publishes sensor readings (and alarm states) → broker/backend → persist + evaluate rules → dashboard live updates → notify on critical events → optional command back to device (e.g. acknowledge, manual suppress — **only with ECE-approved safety design**).

---

## 3. Suggested repository layout

Use one monorepo or split repos; below is a **monorepo** layout that stays easy for coursework:

```text
/
├── docs/                 # Architecture diagrams, API notes, user manual drafts
├── hardware/             # ECE: schematics references, payload contracts (owned by ECE; link or submodule)
├── firmware/             # Optional: ESP32 project if SE team mirrors for integration tests
├── services/
│   ├── api/              # Main backend (REST + auth)
│   ├── worker/           # MQTT consumer, rule engine hooks, notification dispatch
│   └── (optional) gateway/
├── web/                  # Dashboard SPA
├── infra/                # Docker Compose, broker config, env examples
├── SETUP.md              # This file
└── README.md             # Short entry point + links
```

Initialize version control once (see [Section 10](#10-repository-initialization)).

---

## 4. Prerequisites

### 4.1 Skills and roles

- Backend development (one language/framework your team agrees on)
- Basic SQL and API design
- Frontend (React/Vue/Svelte or server-rendered — team choice)
- MQTT basics: topics, QoS, retained messages (if used)
- Coordination with ECE on **message formats** and **safety limits** for remote control

### 4.2 Software to install (development)

- **Git**
- **Node.js** or **Python** (match your stack choice)
- **Docker** and **Docker Compose** (recommended for PostgreSQL + Redis + Mosquitto + your services)
- **MQTT client tool** for testing: `mosquitto-clients`, MQTTX, or similar
- Optional: **Postman** or **curl** for HTTP APIs

### 4.3 Accounts and keys (later)

- SMTP or notification provider for alerts
- TLS certificates if exposing services beyond localhost
- Secrets only via environment variables — never committed

---

## 5. Technology choices (pick one coherent stack)

Document the decision in `docs/architecture-decisions.md` (optional but useful). Example stacks:

**Option A — Node.js**

- API: Express or Fastify
- DB: PostgreSQL + an ORM (Prisma / TypeORM / Drizzle)
- Real-time: Socket.io or SSE from API to dashboard
- Worker: separate Node process subscribing to MQTT

**Option B — Python**

- API: FastAPI
- DB: PostgreSQL + SQLAlchemy or SQLModel
- Real-time: WebSockets (FastAPI) or SSE
- Worker: `asyncio-mqtt` or `paho-mqtt` subscriber

**Shared infrastructure (prototype)**

- **PostgreSQL** — configuration, users, telemetry samples, alarms, audit log
- **Redis** (optional) — sessions, rate limits, pub/sub to web
- **Mosquitto** — MQTT broker for local/dev

---

## 6. Environment configuration

### 6.1 Environment variables (illustrative)

Define a single `.env.example` in `infra/` or repo root (no real secrets):

| Variable | Purpose |
|----------|---------|
| `DATABASE_URL` | PostgreSQL connection string |
| `MQTT_URL` | e.g. `mqtt://localhost:1883` |
| `MQTT_USER` / `MQTT_PASSWORD` | Broker auth if enabled |
| `JWT_SECRET` | API authentication for dashboard |
| `CORS_ORIGIN` | Frontend origin(s) |
| `NOTIFY_*` | Email/SMS provider settings |

### 6.2 MQTT topic and payload contract (must align with ECE)

Agree explicitly, e.g.:

- `ims/zone/{zoneId}/telemetry` — JSON: `temp`, `smoke`, `flame`, `ts`, `deviceId`
- `ims/zone/{zoneId}/alarm` — raised/cleared events
- `ims/device/{deviceId}/cmd` — commands from server (**ECE must sign off**)

Use **versioned** JSON schemas in `docs/mqtt-contract-v1.json` once finalized.

---

## 7. Local setup (step-by-step)

### 7.1 Start infrastructure

1. Copy `.env.example` → `.env` and fill placeholders.
2. Run broker and database, e.g. `docker compose -f infra/docker-compose.yml up -d`.
3. Run database migrations (after you add a migration tool).
4. Start API and worker (`services/api`, `services/worker`).
5. Start web app (`web`).

### 7.2 Simulate hardware (before ESP32 is ready)

- Publish fake JSON to MQTT topics using `mosquitto_pub` or a small script.
- Or POST to an HTTP ingestion endpoint if the team exposes one.

### 7.3 Verify end-to-end

1. Telemetry appears in DB or in-memory stream.
2. Dashboard updates (poll or push).
3. When thresholds are exceeded in test data, an **alarm** record and **notification** path fires (even if notification is console-only at first).

---

## 8. Security and safety notes

- **Authentication** for all dashboard and control APIs.
- **Authorization** by role (viewer vs operator vs admin).
- Remote **actuation** is high risk: implement only with ECE-approved interlocks and clear audit trail.
- **Validate** all incoming telemetry (range checks, schema) to avoid garbage or malicious payloads.

---

## 9. Testing strategy

| Layer | What to test |
|-------|----------------|
| Unit | Rule engine thresholds, deduplication, alarm state transitions |
| Integration | MQTT ingest → DB; API → DB |
| E2E | Simulated MQTT → dashboard display (Playwright/Cypress optional) |
| Hardware | Joint test with ECE: real sensors, controlled smoke/heat tests per safety policy |

Include **simulated industrial conditions** only in safe, approved environments.

---

## 10. Repository initialization

From the project root:

```bash
git init
git add .
git commit -m "Initial commit: project documentation and structure"
```

Add remote when your team creates a GitHub/GitLab repo. Use the provided `.gitignore` to avoid committing `.env`, build artifacts, and OS junk.

---

## 11. Implementation plan (phased)

This plan turns the document’s **Next Steps** and **Deliverables** into actionable software phases. Adjust timelines to your course calendar.

### Phase 0 — Foundation (week 1)

- [ ] Fix stack choice (language, frameworks, hosting for demo)
- [ ] Initialize repo, `.env.example`, Docker Compose for DB + MQTT
- [ ] Write **MQTT/HTTP payload contract** with ECE (v1)
- [ ] Add `README.md` with quick start pointers to this file

### Phase 1 — Backend core (weeks 2–3)

- [ ] User model and auth (JWT or session)
- [ ] CRUD for **zones/devices** (logical model of each ESP32 / sensor group)
- [ ] Ingestion endpoint and/or **MQTT subscriber** writing **telemetry** and **alarms**
- [ ] Alarm state machine: normal → warning → critical (names per your spec)
- [ ] REST API for dashboard: current status, history, acknowledged alarms

### Phase 2 — Dashboard (weeks 3–4)

- [ ] Live status view per zone/device
- [ ] Historical charts (store aggregated samples if volume is high)
- [ ] Alarm list with acknowledge action
- [ ] Role-based UI (minimal: admin vs viewer)

### Phase 3 — Notifications & compliance (week 4–5)

- [ ] Notification on critical alarm (email or chosen channel)
- [ ] **Audit log**: who acknowledged, configuration changes, optional command log
- [ ] Export or printable report for documentation (CSV/PDF optional)

### Phase 4 — Integration with ECE (weeks 5–6)

- [ ] Connect real ESP32 to broker; tune topic names and rate
- [ ] Multi-sensor verification: implement or consume ECE logic; align on source of truth
- [ ] Test **automated extinguishing** path only per ECE safety procedure
- [ ] Power-loss / reconnect behavior (retry, offline state in UI)

### Phase 5 — Hardening & documentation (week 6+)

- [ ] Load-ish test: sustained MQTT rate, DB size
- [ ] Error handling and monitoring (health checks)
- [ ] Final **documentation**: architecture diagram, API doc, user manual, test log
- [ ] Demo script for presentation

---

## 12. Deliverables checklist (software)

Cross-check against **Expected Outcomes** in `file.txt`:

- [ ] Web-based dashboard for monitoring (and approved control)
- [ ] Real-time alerts (in-app + external notification)
- [ ] Event logging for analysis and compliance
- [ ] Documentation and diagrams (include in `docs/`)

Hardware deliverables remain with ECE; SE team references them in integration docs.

---

## 13. Challenges (from project) — how software supports them

| Challenge | Software response |
|-----------|-------------------|
| Protocol choice (MQTT vs HTTP) | Implement MQTT ingest; use HTTP fallback or device config if needed |
| Environmental noise / false positives | Server-side fusion rules; require multiple conditions; adjustable thresholds |
| Power reliability | Show **device offline** / stale data; optional UPS status field from ECE |
| Scalability | Model **multiple zones/devices**; broker can fan in many publishers |

---

## 14. References in this workspace

- Problem statement, objectives, methodology, architecture summary: **`file.txt`**
- Setup and execution: **this file (`SETUP.md`)**

When the first line of code exists, shorten `README.md` to “what this repo is” and link here for full setup.

---

*Document version: 1.0 — aligned with `file.txt` content as of project handoff.*
