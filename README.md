# Industrial Management System (IMS) — Fire module (software track)

Collaborative SE + ECE project: IoT fire detection/extinguishing integrated with a central platform.

- **Full setup & phased plan:** [SETUP.md](SETUP.md)
- **Requirements narrative:** [file.txt](file.txt)

## Foundation slice (current)

Infrastructure and a minimal API:

1. Start dependencies: `docker compose -f infra/docker-compose.yml up -d`
2. Copy `.env.example` to `.env` at the repo root (adjust if needed).
3. API (Python):

```bash
cd services/api
python3 -m venv ../../.venv
source ../../.venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Check `GET /health`, `GET /ready`, and `GET /api/v1/status` (database check needs PostgreSQL up).

### Database migrations (first time and after model changes)

From `services/api` (with Postgres up and `DATABASE_URL` in the project `.env`):

```bash
../../.venv/bin/alembic upgrade head
```

### Web dashboard (front page)

Requires Node.js 18+.

```bash
cd web
npm install
npm run dev
```

Then open [http://127.0.0.1:5173](http://127.0.0.1:5173) with the API running on port 8000 (Vite proxies `/api` to the backend in dev).

For a static build without the proxy, set `VITE_API_BASE` (see `web/.env.example`) so the browser can reach the API, and allow that origin in `CORS_ORIGINS` for the API.

### Full stack with Docker Compose

From the repo root (copy `.env.example` → `.env` first):

```bash
docker compose -f infra/docker-compose.yml up -d --build
```

This builds and starts **PostgreSQL**, **Mosquitto**, the **API** (runs `alembic upgrade head` then Uvicorn), the **MQTT worker**, and the **web** UI (nginx on port **8080** by default, proxying `/api` to the API — use one browser origin). API directly: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Dashboard via compose: [http://127.0.0.1:8080](http://127.0.0.1:8080). Set `JWT_SECRET`, `ADMIN_INITIAL_PASSWORD`, and optional `DEVICE_API_KEY` in `.env` before production.

### MQTT worker (optional)

With Mosquitto running and the API up:

```bash
cd services/worker
../../.venv/bin/python main.py
```

It subscribes to `ims/zone/+/telemetry` and POSTs payloads to `/api/v1/telemetry`. Override `IMS_API_BASE`, `MQTT_BROKER`, `MQTT_PORT` if needed. If the API enforces `DEVICE_API_KEY`, set `IMS_DEVICE_API_KEY` or `DEVICE_API_KEY` for the worker.

Quick broker test (with worker + API running):

```bash
mosquitto_pub -h 127.0.0.1 -p 1883 -t ims/zone/zone-a/telemetry \
  -m '{"device_id":"esp32-001","temperature_c":24,"smoke_ppm":15,"flame":false}'
```

### REST highlights

| Endpoint | Purpose |
|----------|---------|
| `POST /api/v1/auth/login` | JWT (roles: admin, operator, viewer) |
| `GET /api/v1/auth/me` | Current user (requires `Authorization: Bearer`) |
| `POST /api/v1/control/devices/{id}/command` | Admin MQTT command to `ims/device/{id}/cmd` |
| `GET /api/v1/telemetry/series` | Chronological points for charts (`?device=`, `?limit=`) |
| `GET /api/v1/overview` | Zone/device counts, readings in last hour, active alarms |
| `GET /api/v1/devices` | All devices with zone + `last_seen_at` |
| `GET /api/v1/zones` | Registered zones (seeded demo + auto-created from telemetry) |
| `GET /api/v1/zones/{slug}/devices` | Devices in one zone |
| `POST /api/v1/telemetry` | Ingest one reading (same JSON shape as MQTT body) |
| `GET /api/v1/telemetry/recent` | Latest readings for the dashboard table |
| `GET /api/v1/alarms` | Alarm history (`?status=active` filter) |
| `PATCH /api/v1/alarms/{id}/acknowledge` | Acknowledge an active alarm (JWT: operator/admin) |
| `GET /api/v1/audit/recent` | Audit trail (JWT: viewer+) |
| `GET /api/v1/export/alarms.csv` | CSV download of alarms (`?limit=`, JWT: viewer+) |
| `GET /api/v1/export/telemetry.csv` | CSV download of telemetry (`?limit=`, JWT: viewer+) |

Alarm thresholds are configurable via environment (see `.env.example`). Optional **SMTP** (`SMTP_*`, `NOTIFY_EMAILS`) sends email when a **critical** alarm is created.

- Architecture: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Operator guide: [docs/USER_GUIDE.md](docs/USER_GUIDE.md)
- ECE integration: [docs/ECE_INTEGRATION.md](docs/ECE_INTEGRATION.md)
- MQTT contract: [docs/mqtt-contract-v1.md](docs/mqtt-contract-v1.md)
