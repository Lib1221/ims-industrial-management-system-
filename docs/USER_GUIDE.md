# IMS dashboard and API — operator guide

## Prerequisites

- PostgreSQL running with schema migrated: `cd services/api && alembic upgrade head`
- API: `uvicorn app.main:app --reload` (from `services/api`, with project `.env` loaded)
- Optional: Mosquitto + worker for MQTT ingestion (`services/worker/main.py`)
- Web: `npm run dev` in `web/` (proxies `/api` to `http://127.0.0.1:8000`)

## First login

On first startup with an empty `users` table, the API seeds an admin user from environment variables (`ADMIN_USERNAME`, default `admin`; `ADMIN_INITIAL_PASSWORD`, default `changeme`). **Change this password immediately** in production.

1. Open the dashboard (e.g. `http://localhost:5173`).
2. Sign in with the seeded credentials.
3. Use **Refresh all** or wait for the 12s poll interval.

## What each area shows

- **Platform status**: API health and DB connectivity; counts from the overview endpoint.
- **Trend charts**: Time-ordered telemetry (`GET /api/v1/telemetry/series`). Filter by device or view aggregated recent points.
- **Recent telemetry**: Latest rows from `GET /api/v1/telemetry/recent`.
- **Alarms**: Rule engine output; **Acknowledge** requires `operator` or `admin` and sends a JWT-authenticated PATCH.
- **Remote control** (admins only): Sends MQTT JSON to `ims/device/{external_id}/cmd`. Physical safety is enforced on the device, not only in software.
- **Export**: CSV downloads require a signed-in user with `viewer` or higher; the UI uses `Authorization: Bearer` because plain links cannot attach headers.
- **Audit**: Same auth as export; lists alarm and command events.

## API quick reference

- Login: `POST /api/v1/auth/login` → use `access_token` as `Authorization: Bearer`.
- Current user: `GET /api/v1/auth/me`.
- Interactive docs: `/docs` on the API host.

## Troubleshooting

| Symptom | Check |
|--------|--------|
| Audit/export 401 | Sign in; token may have expired (default JWT lifetime is configurable via `JWT_EXPIRE_MINUTES`). |
| Telemetry POST 401 | If `DEVICE_API_KEY` is set in `.env`, send header `X-Device-Api-Key` from devices/worker. |
| Commands 503 | API cannot reach MQTT broker — verify `MQTT_URL` and Mosquitto. |
