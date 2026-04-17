import { type FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { apiUrl } from "./api";
import {
  bearerHeaders,
  clearAccessToken,
  getAccessToken,
  setAccessToken,
} from "./auth";
import TelemetryChart, { type ChartPoint } from "./TelemetryChart";
import { connectionStatus, DEVICE_STALE_MS, relativeAgo } from "./deviceStatus";
import { POLL_HIDDEN_MS, POLL_VISIBLE_MS } from "./pollConfig";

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

type UserMe = {
  id: number;
  username: string;
  role: string;
};

type DeviceRow = {
  id: number;
  zone_slug: string;
  external_id: string;
  label: string | null;
  last_seen_at: string | null;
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
  const [sessionToken, setSessionToken] = useState<string | null>(() => getAccessToken());
  const [user, setUser] = useState<UserMe | null>(null);
  const [loginUser, setLoginUser] = useState("");
  const [loginPass, setLoginPass] = useState("");
  const [loginBusy, setLoginBusy] = useState(false);

  const [status, setStatus] = useState<StatusPayload | null>(null);
  const [overview, setOverview] = useState<OverviewPayload | null>(null);
  const [zones, setZones] = useState<ZoneRow[]>([]);
  const [telemetry, setTelemetry] = useState<TelemetryRow[]>([]);
  const [devices, setDevices] = useState<DeviceRow[]>([]);
  const [lastFetchedAt, setLastFetchedAt] = useState<string | null>(null);
  const [chartPoints, setChartPoints] = useState<ChartPoint[]>([]);
  const [chartDevice, setChartDevice] = useState("");
  const [alarms, setAlarms] = useState<AlarmRow[]>([]);
  const [auditLog, setAuditLog] = useState<AuditRow[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [ackBusy, setAckBusy] = useState<number | null>(null);

  const [cmdDevice, setCmdDevice] = useState("");
  const [cmdAction, setCmdAction] = useState("extinguisher_arm");
  const [cmdBusy, setCmdBusy] = useState(false);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const t = getAccessToken();
      if (!t) {
        setUser(null);
        return;
      }
      try {
        const res = await fetch(apiUrl("/api/v1/auth/me"), { headers: bearerHeaders(t) });
        if (!res.ok) throw new Error("session");
        const me = (await res.json()) as UserMe;
        if (!cancelled) setUser(me);
      } catch {
        clearAccessToken();
        setSessionToken(null);
        if (!cancelled) setUser(null);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [sessionToken]);

  const load = useCallback(async () => {
    setError(null);
    const t = sessionToken ?? getAccessToken();
    try {
      const sq = new URLSearchParams({ limit: "120" });
      if (chartDevice) sq.set("device", chartDevice);

      const [st, ov, zn, dv, tel, ser, al, au] = await Promise.all([
        fetch(apiUrl("/api/v1/status")),
        fetch(apiUrl("/api/v1/overview")),
        fetch(apiUrl("/api/v1/zones")),
        fetch(apiUrl("/api/v1/devices")),
        fetch(apiUrl("/api/v1/telemetry/recent?limit=40")),
        fetch(apiUrl(`/api/v1/telemetry/series?${sq}`)),
        fetch(apiUrl("/api/v1/alarms?limit=50")),
        t
          ? fetch(apiUrl("/api/v1/audit/recent?limit=35"), { headers: bearerHeaders(t) })
          : Promise.resolve(new Response(null, { status: 401 })),
      ]);
      if (!st.ok) throw new Error(`status HTTP ${st.status}`);
      setStatus((await st.json()) as StatusPayload);

      if (ov.ok) setOverview((await ov.json()) as OverviewPayload);
      else setOverview(null);

      if (zn.ok) setZones((await zn.json()) as ZoneRow[]);
      else setZones([]);

      if (dv.ok) setDevices((await dv.json()) as DeviceRow[]);
      else setDevices([]);

      if (tel.ok) setTelemetry((await tel.json()) as TelemetryRow[]);
      else setTelemetry([]);

      if (ser.ok) {
        const rows = (await ser.json()) as TelemetryRow[];
        setChartPoints(
          rows.map((r) => ({
            t: new Date(r.recorded_at).toLocaleTimeString(undefined, {
              hour: "2-digit",
              minute: "2-digit",
              second: "2-digit",
            }),
            temperature_c: r.temperature_c,
            smoke_ppm: r.smoke_ppm,
            flame_yn: r.flame === null ? null : r.flame ? 1 : 0,
          })),
        );
      } else setChartPoints([]);

      if (al.ok) setAlarms((await al.json()) as AlarmRow[]);
      else setAlarms([]);

      if (au.ok) setAuditLog((await au.json()) as AuditRow[]);
      else setAuditLog([]);
    } catch (e) {
      setStatus(null);
      setOverview(null);
      setDevices([]);
      setAuditLog([]);
      setChartPoints([]);
      setError(e instanceof Error ? e.message : "Could not reach API");
    } finally {
      setLoading(false);
      setLastFetchedAt(new Date().toISOString());
    }
  }, [sessionToken, chartDevice]);

  useEffect(() => {
    load();
    let intervalId = 0;
    const armInterval = () => {
      window.clearInterval(intervalId);
      const ms = typeof document !== "undefined" && document.hidden ? POLL_HIDDEN_MS : POLL_VISIBLE_MS;
      intervalId = window.setInterval(load, ms);
    };
    armInterval();
    const onVisibility = () => {
      armInterval();
      if (!document.hidden) load();
    };
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      window.clearInterval(intervalId);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [load]);

  const uniqueDeviceIds = useMemo(() => {
    const fromDev = devices.map((d) => d.external_id);
    const fromTel = telemetry.map((x) => x.external_id);
    return [...new Set([...fromDev, ...fromTel])].sort();
  }, [devices, telemetry]);

  useEffect(() => {
    if (uniqueDeviceIds.length === 0) return;
    if (cmdDevice && !uniqueDeviceIds.includes(cmdDevice)) {
      setCmdDevice(uniqueDeviceIds[0] ?? "");
    }
    if (!cmdDevice && uniqueDeviceIds[0]) setCmdDevice(uniqueDeviceIds[0]);
  }, [uniqueDeviceIds, cmdDevice]);

  const onLogin = async (e: FormEvent) => {
    e.preventDefault();
    setLoginBusy(true);
    setError(null);
    try {
      const res = await fetch(apiUrl("/api/v1/auth/login"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: loginUser.trim(),
          password: loginPass,
        }),
      });
      if (!res.ok) throw new Error("Invalid username or password");
      const body = (await res.json()) as { access_token: string };
      setAccessToken(body.access_token);
      setSessionToken(body.access_token);
      setLoginPass("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setLoginBusy(false);
    }
  };

  const onLogout = () => {
    clearAccessToken();
    setSessionToken(null);
    setUser(null);
    setAuditLog([]);
  };

  const downloadCsv = async (path: string, filename: string) => {
    const tok = sessionToken ?? getAccessToken();
    if (!tok) {
      setError("Sign in to download CSV exports.");
      return;
    }
    try {
      const res = await fetch(apiUrl(path), { headers: bearerHeaders(tok) });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Download failed");
    }
  };

  const acknowledge = async (alarmId: number) => {
    const tok = sessionToken ?? getAccessToken();
    if (!tok) {
      setError("Sign in as operator or admin to acknowledge alarms.");
      return;
    }
    setAckBusy(alarmId);
    try {
      const res = await fetch(apiUrl(`/api/v1/alarms/${alarmId}/acknowledge`), {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          ...bearerHeaders(tok),
        },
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

  const sendCommand = async (e: FormEvent) => {
    e.preventDefault();
    const tok = sessionToken ?? getAccessToken();
    if (!tok || user?.role !== "admin") return;
    if (!cmdDevice.trim()) {
      setError("Choose a device for the command.");
      return;
    }
    setCmdBusy(true);
    setError(null);
    try {
      const res = await fetch(
        apiUrl(`/api/v1/control/devices/${encodeURIComponent(cmdDevice.trim())}/command`),
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            ...bearerHeaders(tok),
          },
          body: JSON.stringify({ action: cmdAction }),
        },
      );
      if (!res.ok) {
        const detail = await res.text();
        throw new Error(detail || `HTTP ${res.status}`);
      }
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Command failed");
    } finally {
      setCmdBusy(false);
    }
  };

  const apiDocsBase =
    import.meta.env.VITE_API_BASE?.replace(/\/$/, "") ||
    (typeof window !== "undefined" ? window.location.origin : "http://127.0.0.1:8000");

  const activeAlarms = alarms.filter((a) => a.status === "active");
  const canExport = Boolean(sessionToken ?? getAccessToken());
  const canAckRoles = user && (user.role === "admin" || user.role === "operator");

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
          <a href="#zones">Zones</a>
          <a href="#devices">Devices</a>
          <a href="#charts">Charts</a>
          <a href="#live">Live data</a>
          <a href="#alarms">Alarms</a>
          <a href="#audit">Audit</a>
          <a href="#export">Export</a>
          {user?.role === "admin" && <a href="#control">Control</a>}
        </nav>

        <div className="auth-bar">
          {user ? (
            <>
              <span className="auth-user" title={user.role}>
                {user.username}
                <span className="auth-role"> · {user.role}</span>
              </span>
              <button type="button" className="btn ghost small" onClick={onLogout}>
                Sign out
              </button>
            </>
          ) : (
            <form className="auth-form" onSubmit={onLogin}>
              <input
                className="auth-input"
                name="username"
                autoComplete="username"
                placeholder="User"
                value={loginUser}
                onChange={(e) => setLoginUser(e.target.value)}
              />
              <input
                className="auth-input"
                name="password"
                type="password"
                autoComplete="current-password"
                placeholder="Password"
                value={loginPass}
                onChange={(e) => setLoginPass(e.target.value)}
              />
              <button type="submit" className="btn primary small" disabled={loginBusy}>
                {loginBusy ? "…" : "Sign in"}
              </button>
            </form>
          )}
        </div>
      </header>

      <main>
        <section className="hero" id="overview">
          <p className="eyebrow">Centralized monitoring</p>
          <h1>
            IoT fire module <span className="accent">dashboard</span>
          </h1>
          <p className="lede">
            Zones, sensor telemetry, and alarm workflow backed by PostgreSQL. MQTT ingestion runs via
            the worker; HTTP <code>POST /api/v1/telemetry</code> works for simulators and tests.
            Operators sign in for acknowledgements, audit, and CSV export; admins can publish remote
            commands over MQTT.
          </p>
          <div className="hero-actions">
            <button type="button" className="btn primary" onClick={load}>
              Refresh all
            </button>
            <a className="btn ghost" href={`${apiDocsBase}/docs`} target="_blank" rel="noreferrer">
              API docs
            </a>
          </div>
        </section>

        <section className="panel" id="status">
          <div className="panel-head">
            <h2>Platform status</h2>
            <div className="panel-head-meta">
              <span className={`pill ${loading ? "warn" : error ? "bad" : "ok"}`}>
                {loading ? "Connecting…" : error ? "Degraded" : "Live"}
              </span>
              {lastFetchedAt && !loading && (
                <span className="meta-refresh" title={lastFetchedAt}>
                  Refreshed {relativeAgo(lastFetchedAt)}
                </span>
              )}
            </div>
          </div>

          {error && (
            <div className="banner error">
              <strong>Issue.</strong> Check API logs, Postgres, and migrations (
              <code>alembic upgrade head</code>).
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
            {zones.length === 0 && (
              <p className="muted-p">No zones yet (seed runs on first API start).</p>
            )}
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

        <section className="panel" id="devices">
          <div className="panel-head">
            <h2>Devices</h2>
            <span className="pill ok">last seen</span>
          </div>
          <p className="muted-p" style={{ marginTop: 0 }}>
            Registered in the database. <strong>Online</strong> means telemetry (or contact) within
            the last {Math.round(DEVICE_STALE_MS / 1000)}s
            (configurable via <code>VITE_DEVICE_STALE_MS</code>).
          </p>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Device</th>
                  <th>Zone</th>
                  <th>Label</th>
                  <th>Status</th>
                  <th>Last seen</th>
                </tr>
              </thead>
              <tbody>
                {devices.length === 0 && (
                  <tr>
                    <td colSpan={5} className="muted-p">
                      No devices — they are created when the first reading is ingested for a device
                      id in a zone.
                    </td>
                  </tr>
                )}
                {devices.map((d) => {
                  const st = connectionStatus(d.last_seen_at);
                  return (
                    <tr key={d.id}>
                      <td className="mono">{d.external_id}</td>
                      <td>{d.zone_slug}</td>
                      <td>{d.label ?? "—"}</td>
                      <td>
                        <span className={`pill tiny ${st === "online" ? "ok" : st === "offline" ? "bad" : ""}`}>
                          {st === "online" ? "online" : st === "offline" ? "offline" : "unknown"}
                        </span>
                      </td>
                      <td className="mono">
                        {relativeAgo(d.last_seen_at)}
                        <span className="table-sub">{d.last_seen_at ? fmtTime(d.last_seen_at) : ""}</span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>

        <section className="panel" id="charts">
          <div className="panel-head">
            <h2>Trend charts</h2>
            <span className="pill ok">Recent series</span>
          </div>
          <p className="muted-p" style={{ marginTop: 0 }}>
            Temperature, smoke, and flame (step line 0–1 when present). Filter by device or show the
            most recent readings across all devices.
          </p>
          <div className="chart-controls">
            <label className="chart-label">
              Device filter
              <select
                className="chart-select"
                value={chartDevice}
                onChange={(e) => setChartDevice(e.target.value)}
              >
                <option value="">All recent (any device)</option>
                {uniqueDeviceIds.map((id) => (
                  <option key={id} value={id}>
                    {id}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <TelemetryChart
            data={chartPoints}
            emptyHint="No series data yet — ingest telemetry via HTTP or MQTT."
          />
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
                      No readings — POST sample JSON to <code>/api/v1/telemetry</code> or run the MQTT
                      worker.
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
            {alarms.length === 0 && <p className="muted-p">No alarm history yet.</p>}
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
                    disabled={ackBusy === a.id || !canAckRoles}
                    title={!canAckRoles ? "Sign in as operator or admin" : undefined}
                    onClick={() => acknowledge(a.id)}
                  >
                    {ackBusy === a.id ? "Acknowledging…" : "Acknowledge"}
                  </button>
                )}
              </article>
            ))}
          </div>
        </section>

        {user?.role === "admin" && (
          <section className="panel control-panel" id="control">
            <div className="panel-head">
              <h2>Remote control</h2>
              <span className="pill warn">Admin · MQTT</span>
            </div>
            <p className="muted-p" style={{ marginTop: 0 }}>
              Publishes JSON to <code>ims/device/&lt;id&gt;/cmd</code>. The ECE firmware must enforce
              safety interlocks before actuating pumps or relays.
            </p>
            <form className="control-form" onSubmit={sendCommand}>
              <label className="chart-label">
                Device
                <select
                  className="chart-select"
                  value={cmdDevice}
                  onChange={(e) => setCmdDevice(e.target.value)}
                  required
                >
                  <option value="" disabled>
                    Select device…
                  </option>
                  {uniqueDeviceIds.map((id) => (
                    <option key={id} value={id}>
                      {id}
                    </option>
                  ))}
                </select>
              </label>
              <label className="chart-label">
                Action
                <select
                  className="chart-select"
                  value={cmdAction}
                  onChange={(e) => setCmdAction(e.target.value)}
                >
                  <option value="extinguisher_arm">extinguisher_arm</option>
                  <option value="extinguisher_release">extinguisher_release</option>
                  <option value="relay_test">relay_test</option>
                </select>
              </label>
              <button type="submit" className="btn primary" disabled={cmdBusy || uniqueDeviceIds.length === 0}>
                {cmdBusy ? "Sending…" : "Send command"}
              </button>
            </form>
          </section>
        )}

        <section className="panel" id="export">
          <div className="panel-head">
            <h2>Data export</h2>
          </div>
          <p className="muted-p" style={{ marginTop: 0 }}>
            Download CSV snapshots for reporting and compliance. Requires viewer, operator, or admin
            session (JWT).
          </p>
          <div className="hero-actions" style={{ marginTop: "0.75rem" }}>
            <button
              type="button"
              className="btn primary"
              disabled={!canExport}
              title={!canExport ? "Sign in to export" : undefined}
              onClick={() => downloadCsv("/api/v1/export/alarms.csv", "ims-alarms.csv")}
            >
              Alarms CSV
            </button>
            <button
              type="button"
              className="btn ghost"
              disabled={!canExport}
              title={!canExport ? "Sign in to export" : undefined}
              onClick={() => downloadCsv("/api/v1/export/telemetry.csv", "ims-telemetry.csv")}
            >
              Telemetry CSV
            </button>
          </div>
        </section>

        <section className="panel" id="audit">
          <div className="panel-head">
            <h2>Audit trail</h2>
          </div>
          <p className="muted-p" style={{ marginTop: 0 }}>
            Alarm lifecycle events, acknowledgements, and device commands. Sign in to load this
            table.
          </p>
          {!sessionToken && (
            <p className="muted-p" style={{ marginTop: "0.5rem" }}>
              Not signed in — audit entries are hidden.
            </p>
          )}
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
                      {sessionToken
                        ? "No audit entries yet — trigger an alarm or acknowledge one."
                        : "—"}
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
              <span className="dot done" />
              Authenticated operators (JWT), MQTT remote commands, live charts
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
