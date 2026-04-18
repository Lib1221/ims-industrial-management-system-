# ECE integration guide — IMS fire module

This guide is for the hardware/firmware team connecting ESP32-class devices to the IMS software stack.

## Topics and payloads

### Telemetry (device → cloud)

Publish JSON to:

`ims/zone/{zone_slug}/telemetry`

Body (example):

```json
{
  "device_id": "esp32-001",
  "temperature_c": 42.5,
  "smoke_ppm": 12,
  "flame": false
}
```

The **worker** forwards this to `POST /api/v1/telemetry` with `zone_id` taken from the topic path. Alternatively, devices may call HTTP directly with both `device_id` and `zone_id` in the JSON body.

If the server sets `DEVICE_API_KEY`, every HTTP POST must include:

`X-Device-Api-Key: <same value>`

Configure the worker with `IMS_DEVICE_API_KEY` or `DEVICE_API_KEY` so it forwards the header.

Full contract: `docs/mqtt-contract-v1.md`.

### Commands (cloud → device)

Subscribe to:

`ims/device/{device_id}/cmd`

Payload (JSON):

```json
{
  "schema": 1,
  "action": "extinguisher_arm",
  "requested_by": "admin_username",
  "request_id": "uuid"
}
```

`action` strings must be agreed between ECE and SE (examples: `extinguisher_arm`, `extinguisher_release`, `relay_test`). The **dashboard sends only JSON**; the MCU must enforce **timeouts, interlocks, and manual reset** before energizing pumps or relays.

### Alarms (software-side)

The API applies multi-sensor rules (temperature, smoke, flame) to raise `warning` / `critical` alarms and optional email on critical events. Firmware should still implement **local safeties** independent of network availability.

## Lab checklist

- [ ] Broker reachable from MCU (same LAN or routed); TLS if crossing untrusted networks.
- [ ] Topic names match `zone_slug` and `device_id` registered in IMS (`devices.external_id`).
- [ ] HTTP ingest tested with and without `DEVICE_API_KEY`.
- [ ] Command handler on device validates `action`, debounces, and never relies solely on the cloud for emergency shutoff.
