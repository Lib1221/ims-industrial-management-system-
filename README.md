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

### MQTT worker (optional)

With Mosquitto running and the API up:

```bash
cd services/worker
../../.venv/bin/python main.py
```

It subscribes to `ims/zone/+/telemetry` and POSTs payloads to `/api/v1/telemetry`. Override `IMS_API_BASE`, `MQTT_BROKER`, `MQTT_PORT` if needed.

Quick broker test (with worker + API running):

```bash
mosquitto_pub -h 127.0.0.1 -p 1883 -t ims/zone/zone-a/telemetry \
  -m '{"device_id":"esp32-001","temperature_c":24,"smoke_ppm":15,"flame":false}'
```

### REST highlights

| Endpoint | Purpose |
|----------|---------|
| `GET /api/v1/overview` | Zone/device counts, readings in last hour, active alarms |
| `GET /api/v1/zones` | Registered zones (seeded demo + auto-created from telemetry) |
| `POST /api/v1/telemetry` | Ingest one reading (same JSON shape as MQTT body) |
| `GET /api/v1/telemetry/recent` | Latest readings for the dashboard table |
| `GET /api/v1/alarms` | Alarm history (`?status=active` filter) |
| `PATCH /api/v1/alarms/{id}/acknowledge` | Acknowledge an active alarm (writes audit row) |
| `GET /api/v1/audit/recent` | Compliance-style audit trail |
| `GET /api/v1/export/alarms.csv` | CSV download of alarms (`?limit=`) |
| `GET /api/v1/export/telemetry.csv` | CSV download of telemetry (`?limit=`) |

Alarm thresholds are configurable via environment (see `.env.example`). Optional **SMTP** (`SMTP_*`, `NOTIFY_EMAILS`) sends email when a **critical** alarm is created.

MQTT contract draft: [docs/mqtt-contract-v1.md](docs/mqtt-contract-v1.md).
