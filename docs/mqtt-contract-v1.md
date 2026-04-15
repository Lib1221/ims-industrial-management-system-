# MQTT payload contract — v1 (draft)

Aligned with SETUP.md; finalize with the ECE team before hardware integration.

## Topics (proposal)

| Topic pattern | Direction | Purpose |
|---------------|-----------|---------|
| `ims/zone/{zoneId}/telemetry` | Device → broker | Periodic sensor readings |
| `ims/zone/{zoneId}/alarm` | Device → broker | Alarm raised / cleared |
| `ims/device/{deviceId}/cmd` | Server → device | Commands (only with ECE safety sign-off) |

## Telemetry JSON (example)

```json
{
  "device_id": "esp32-001",
  "zone_id": "zone-a",
  "ts": "2026-04-17T12:00:00Z",
  "temperature_c": 24.5,
  "smoke_ppm": 12,
  "flame": false
}
```

Fields may be extended in v1.1 with schema version field `schema: 1`.
