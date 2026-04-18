# IMS software architecture — fire detection module

This document summarizes how the Industrial Management System (IMS) fire-detection slice is structured for collaboration between Software Engineering (backend/UI) and Electronics & Communication Engineering (hardware/firmware).

## Layers

1. **Hardware layer (ECE)**  
   Sensors (temperature, smoke, flame), ESP32-class microcontroller, relays or pump drivers for extinguishing. Firmware subscribes to MQTT commands and publishes telemetry.

2. **Communication layer**  
   - **MQTT**: `ims/zone/{slug}/telemetry` for inbound readings; `ims/device/{external_id}/cmd` for outbound operator commands (see `docs/mqtt-contract-v1.md`).  
   - **HTTP**: `POST /api/v1/telemetry` for the same JSON payload (simulators, lab tests, or direct device calls).

3. **Software layer (SE)**  
   - **API** (`services/api`): FastAPI, SQLAlchemy, PostgreSQL, Alembic migrations, JWT roles (`admin`, `operator`, `viewer`), optional device API key on telemetry POST, CSV export, audit trail, optional SMTP on critical alarms.  
   - **Worker** (`services/worker`): MQTT subscriber → HTTP ingest to the API.  
   - **Web UI** (`web`): Vite + React dashboard; charts (Recharts); JWT for acknowledge, audit, export, and admin MQTT commands.

## Data flow

```mermaid
flowchart LR
  subgraph HW[ECE hardware]
    S[Sensors]
    MCU[MCU]
  end
  BR[MQTT broker]
  WK[IMS worker]
  API[FastAPI API]
  DB[(PostgreSQL)]
  UI[React dashboard]

  S --> MCU
  MCU -->|telemetry JSON| BR
  BR --> WK
  WK -->|HTTP POST /telemetry| API
  API --> DB
  UI -->|JWT + REST| API
  API -->|MQTT publish cmd| BR
  BR -->|subscribe cmd| MCU
```

## Role model

| Role       | Typical use |
|-----------|-------------|
| `viewer`  | Read audit log and CSV exports. |
| `operator`| Above + acknowledge active alarms. |
| `admin`   | Above + publish device commands over MQTT (safety limits enforced on device). |

Bootstrap admin is created when the `users` table is empty (`ADMIN_USERNAME` / `ADMIN_INITIAL_PASSWORD`).

## Deployment notes

- **Compose** (`infra/docker-compose.yml`): PostgreSQL, Mosquitto, API (migrations on startup), MQTT worker.  
- **Secrets**: Set `JWT_SECRET`, rotate `ADMIN_INITIAL_PASSWORD`, and use `DEVICE_API_KEY` when exposing telemetry ingress to untrusted networks.
