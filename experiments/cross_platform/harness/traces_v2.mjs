// First 10 s identical to traces.mjs (imported, not re-implemented). After 10 s: same analytic function continued. Hold trace added (settle at 3000 ms).
import { pose as pose10 } from "/h/traces.mjs";
export const HOLD_MS = 3000;
export function pose(mode, t) { if (mode === "orbit_hold") return pose10("orbit", Math.min(t, HOLD_MS)); return pose10(mode, t); }
