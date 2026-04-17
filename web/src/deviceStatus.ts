/** Age after which a device counts as offline (no telemetry). */
export const DEVICE_STALE_MS = Number(
  import.meta.env.VITE_DEVICE_STALE_MS ?? 120_000,
);

export type ConnectionStatus = "online" | "offline" | "unknown";

export function connectionStatus(lastSeenIso: string | null | undefined): ConnectionStatus {
  if (lastSeenIso == null || lastSeenIso === "") return "unknown";
  const age = Date.now() - new Date(lastSeenIso).getTime();
  if (Number.isNaN(age)) return "unknown";
  return age <= DEVICE_STALE_MS ? "online" : "offline";
}

/** Short relative label e.g. "45s ago", "2m ago". */
export function relativeAgo(iso: string | null | undefined): string {
  if (iso == null || iso === "") return "never";
  const d = new Date(iso);
  const sec = Math.floor((Date.now() - d.getTime()) / 1000);
  if (Number.isNaN(sec)) return "—";
  if (sec < 5) return "just now";
  if (sec < 60) return `${sec}s ago`;
  const m = Math.floor(sec / 60);
  if (m < 60) return `${m}m ago`;
  const h = Math.floor(m / 60);
  if (h < 48) return `${h}h ago`;
  return d.toLocaleDateString();
}
