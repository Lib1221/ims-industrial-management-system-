/** Poll interval when the browser tab is visible (ms). */
export const POLL_VISIBLE_MS = Number(import.meta.env.VITE_POLL_MS ?? 6000);

/** Slower refresh when the tab is in the background (ms). */
export const POLL_HIDDEN_MS = Number(import.meta.env.VITE_POLL_HIDDEN_MS ?? 35_000);
