import { useCallback, useEffect, useState } from "react";
import { apiUrl } from "./api";

type StatusPayload = {
  module: string;
  service: string;
  api: { status: string };
  database: { status: string; detail: string | null };
};

type OverviewPayload = {
  zones: number;
  devices: number;
  readings_last_hour: number;
  active_alarms: number;
};

type ZoneRow = {
  id: number;
  slug: string;
  name: string;
  description: string | null;
  device_count: number;
};

type TelemetryRow = {
  id: number;
  device_id: number;
  external_id: string;
  zone_slug: string;
  recorded_at: string;
  temperature_c: number | null;
  smoke_ppm: number | null;
  flame: boolean | null;
};

type AlarmRow = {
  id: number;
  zone_id: number;
  device_id: number;
  external_id: string;
  zone_slug: string;
  level: string;
  status: string;
  message: string;
  created_at: string;
  acknowledged_at: string | null;
};

type AuditRow = {
  id: number;
  event_type: string;
  summary: string;
  detail: Record<string, unknown> | null;
  actor: string | null;
  created_at: string;
};

function fmtTime(iso: string) {
  try {
    return new Intl.DateTimeFormat(undefined, {
      dateStyle: "medium",
      timeStyle: "medium",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export default function App() {
  const [status, setStatus] = useState<StatusPayload | null>(null);
  const [overview, setOverview] = useState<OverviewPayload | null>(null);
  const [zones, setZones] = useState<ZoneRow[]>([]);
  const [telemetry, setTelemetry] = useState<TelemetryRow[]>([]);
  const [alarms, setAlarms] = useState<AlarmRow[]>([]);
  const [auditLog, setAuditLog] = useState<AuditRow[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [ackBusy, setAckBusy] = useState<number | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [st, ov, zn, tel, al, au] = await Promise.all([
        fetch(apiUrl("/api/v1/status")),
        fetch(apiUrl("/api/v1/overview")),
        fetch(apiUrl("/api/v1/zones")),
        fetch(apiUrl("/api/v1/telemetry/recent?limit=40")),
        fetch(apiUrl("/api/v1/alarms?limit=50")),
        fetch(apiUrl("/api/v1/audit/recent?limit=35")),
      ]);
      if (!st.ok) throw new Error(`status HTTP ${st.status}`);
      setStatus((await st.json()) as StatusPayload);

      if (ov.ok) setOverview((await ov.json()) as OverviewPayload);
      else setOverview(null);

      if (zn.ok) setZones((await zn.json()) as ZoneRow[]);
      else setZones([]);

      if (tel.ok) setTelemetry((await tel.json()) as TelemetryRow[]);
      else setTelemetry([]);

      if (al.ok) setAlarms((await al.json()) as AlarmRow[]);
      else setAlarms([]);

      if (au.ok) setAuditLog((await au.json()) as AuditRow[]);
      else setAuditLog([]);
    } catch (e) {
      setStatus(null);
      setOverview(null);
      setAuditLog([]);
      setError(e instanceof Error ? e.message : "Could not reach API");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
    const id = window.setInterval(load, 12_000);
    return () => window.clearInterval(id);
  }, [load]);

  const acknowledge = async (alarmId: number) => {
    setAckBusy(alarmId);
    try {
      const res = await fetch(apiUrl(`/api/v1/alarms/${alarmId}/acknowledge`), {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({}),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Ack failed");
    } finally {
      setAckBusy(null);
    }
  };

  const apiDocsHref =
    import.meta.env.VITE_API_BASE?.replace(/\/$/, "") ??
    "http://127.0.0.1:8000";

  const activeAlarms = alarms.filter((a) => a.status === "active");

  return (
    <div className="page">
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark" aria-hidden />
          <div>
            <span className="brand-title">Industrial Management System</span>
            <span className="brand-sub">Fire detection &amp; extinguishing · SE + ECE</span>
          </div>
        </div>
        <nav className="nav-links">
          <a href="#overview">Overview</a>
          <a href="#live">Live data</a>
          <a href="#alarms">Alarms</a>
          <a href="#audit">Audit</a>
          <a href="#export">Export</a>
        </nav>
      </header>

      <main>
        <section className="hero" id="overview">
          <p className="eyebrow">Centralized monitoring</p>
          <h1>
            IoT fire module <span className="accent">dashboard</span>
          </h1>
          <p className="lede">
            Zones, sensor telemetry, and alarm workflow backed by PostgreSQL. MQTT ingestion runs
            via the worker; HTTP <code>POST /api/v1/telemetry</code> works for simulators and tests.
          </p>
          <div className="hero-actions">
            <button type="button" className="btn primary" onClick={load}>
              Refresh all
            </button>
            <a
              className="btn ghost"
              href={`${apiDocsHref}/docs`}
              target="_blank"
              rel="noreferrer"
            >
              API docs
            </a>
          </div>
        </section>

        <section className="panel" id="status">
          <div className="panel-head">
            <h2>Platform status</h2>
            <span className={`pill ${loading ? "warn" : error ? "bad" : "ok"}`}>
              {loading ? "Connecting…" : error ? "Degraded" : "Live"}
            </span>
          </div>

          {error && (
            <div className="banner error">
              <strong>API issue.</strong> Ensure Postgres, migrations (
              <code>alembic upgrade head</code>), and <code>uvicorn</code> are running.
              <span className="banner-detail">{error}</span>
            </div>
          )}

          <div className="grid stats">
            <article className="stat">
              <h3>API</h3>
              <p className={`stat-value ${status?.api.status === "ok" ? "ok" : ""}`}>
                {status?.api.status ?? "—"}
              </p>
              <p className="stat-meta">FastAPI</p>
            </article>
            <article className="stat">
              <h3>Database</h3>
              <p className={`stat-value ${status?.database.status === "ok" ? "ok" : "bad"}`}>
                {status?.database.status ?? "—"}
              </p>
              <p className="stat-meta">
                {status?.database.detail ? status.database.detail.slice(0, 60) : "PostgreSQL"}
              </p>
            </article>
            <article className="stat">
              <h3>Zones</h3>
              <p className="stat-value">{overview?.zones ?? "—"}</p>
              <p className="stat-meta">Registered floor areas</p>
            </article>
            <article className="stat">
              <h3>Devices</h3>
              <p className="stat-value">{overview?.devices ?? "—"}</p>
              <p className="stat-meta">ESP32 / sensor packs</p>
            </article>
            <article className="stat">
              <h3>Readings (1h)</h3>
              <p className="stat-value">{overview?.readings_last_hour ?? "—"}</p>
              <p className="stat-meta">Telemetry rows stored</p>
            </article>
            <article className="stat">
              <h3>Active alarms</h3>
              <p className={`stat-value ${(overview?.active_alarms ?? 0) > 0 ? "bad" : "ok"}`}>
                {overview?.active_alarms ?? "—"}
              </p>
              <p className="stat-meta">Needs acknowledgement</p>
            </article>
          </div>
        </section>

        <section className="panel" id="zones">
          <div className="panel-head">
            <h2>Zones</h2>
          </div>
          <div className="zone-grid">
            {zones.length === 0 && <p className="muted-p">No zones yet (seed runs on first API start).</p>}
            {zones.map((z) => (
              <article key={z.id} className="zone-card">
                <h3>{z.name}</h3>
                <p className="zone-slug">{z.slug}</p>
                <p className="zone-desc">{z.description ?? "—"}</p>
                <p className="zone-meta">{z.device_count} device(s)</p>
              </article>
            ))}
          </div>
        </section>

        <section className="panel" id="live">
          <div className="panel-head">
            <h2>Recent telemetry</h2>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Time</th>
                  <th>Zone</th>
                  <th>Device</th>
                  <th>Temp °C</th>
                  <th>Smoke</th>
                  <th>Flame</th>
                </tr>
              </thead>
              <tbody>
                {telemetry.length === 0 && (
                  <tr>
                    <td colSpan={6} className="muted-p">
                      No readings — POST sample JSON to <code>/api/v1/telemetry</code> or run the MQTT worker.
                    </td>
                  </tr>
                )}
                {telemetry.map((t) => (
                  <tr key={t.id}>
                    <td className="mono">{fmtTime(t.recorded_at)}</td>
                    <td>{t.zone_slug}</td>
                    <td className="mono">{t.external_id}</td>
                    <td>{t.temperature_c?.toFixed?.(1) ?? "—"}</td>
                    <td>{t.smoke_ppm?.toFixed?.(0) ?? "—"}</td>
                    <td>{t.flame === null ? "—" : t.flame ? "yes" : "no"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="panel alarm-panel" id="alarms">
          <div className="panel-head">
            <h2>Alarms</h2>
            <span className="pill warn">{activeAlarms.length} active</span>
          </div>
          <div className="alarm-list">
            {alarms.length === 0 && (
              <p className="muted-p">No alarm history yet.</p>
            )}
            {alarms.map((a) => (
              <article
                key={a.id}
                className={`alarm-card ${a.level} ${a.status !== "active" ? "inactive" : ""}`}
              >
                <div className="alarm-top">
                  <span className={`alarm-level ${a.level}`}>{a.level}</span>
                  <span className="alarm-status">{a.status}</span>
                </div>
                <p className="alarm-msg">{a.message}</p>
                <p className="alarm-meta">
                  {a.zone_slug} · {a.external_id} · {fmtTime(a.created_at)}
                </p>
                {a.status === "active" && (
                  <button
                    type="button"
                    className="btn ghost small"
                    disabled={ackBusy === a.id}
                    onClick={() => acknowledge(a.id)}
                  >
                    {ackBusy === a.id ? "Acknowledging…" : "Acknowledge"}
                  </button>
                )}
              </article>
            ))}
          </div>
        </section>

        <section className="panel" id="export">
          <div className="panel-head">
            <h2>Data export</h2>
          </div>
          <p className="muted-p" style={{ marginTop: 0 }}>
            Download CSV snapshots for reporting and compliance. Rows are capped server-side (
            default 5000).
          </p>
          <div className="hero-actions" style={{ marginTop: "0.75rem" }}>
            <a
              className="btn primary"
              href={apiUrl("/api/v1/export/alarms.csv")}
              download="ims-alarms.csv"
            >
              Alarms CSV
            </a>
            <a
              className="btn ghost"
              href={apiUrl("/api/v1/export/telemetry.csv")}
              download="ims-telemetry.csv"
            >
              Telemetry CSV
            </a>
          </div>
        </section>

        <section className="panel" id="audit">
          <div className="panel-head">
            <h2>Audit trail</h2>
          </div>
          <p className="muted-p" style={{ marginTop: 0 }}>
            Alarm lifecycle events and acknowledgements (optional operator name via API).
          </p>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Time</th>
                  <th>Event</th>
                  <th>Summary</th>
                  <th>Actor</th>
                </tr>
              </thead>
              <tbody>
                {auditLog.length === 0 && (
                  <tr>
                    <td colSpan={4} className="muted-p">
                      No audit entries yet — trigger an alarm or acknowledge one.
                    </td>
                  </tr>
                )}
                {auditLog.map((ev) => (
                  <tr key={ev.id}>
                    <td className="mono">{fmtTime(ev.created_at)}</td>
                    <td>{ev.event_type}</td>
                    <td>{ev.summary}</td>
                    <td>{ev.actor ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="panel muted" id="roadmap">
          <h2>Deliverables coverage</h2>
          <ul className="roadmap">
            <li>
              <span className="dot done" />
              REST API, PostgreSQL schema, Alembic migrations
            </li>
            <li>
              <span className="dot done" />
              Telemetry ingestion (HTTP + MQTT worker), multi-sensor alarm rules
            </li>
            <li>
              <span className="dot done" />
              Audit trail, CSV export, optional SMTP alerts for critical alarms
            </li>
            <li>
              <span className="dot progress" />
              Authenticated operators (JWT), SMS/push gateways, live charts
            </li>
            <li>
              <span className="dot" />
              ECE hardware integration &amp; controlled extinguishing tests
            </li>
          </ul>
        </section>
      </main>

      <footer className="footer">
        <span>IMS prototype</span>
        <span className="footer-meta">
          Contract: <code>docs/mqtt-contract-v1.md</code> · Worker:{" "}
          <code>services/worker/main.py</code>
        </span>
      </footer>
    </div>
  );
}
