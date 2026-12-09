// traces_v2 unchanged (imported) + three independent-validation traces written 2026-11-25 before any trial on them. Never used in development, sims or tuning.
import { pose as pose2, HOLD_MS } from "/h/traces_v2.mjs"; export { HOLD_MS };
// seeded control points (mulberry32, seed 20261125) for the spline trace
function rng(a) { return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const R = rng(20261125), CP = []; for (let i = 0; i < 14; i++) { const a = i * 0.83 + R() * 0.6, r = 4.2 + R() * 3.2; CP.push([Math.sin(a) * r, 1.4 + R() * 2.4, Math.cos(a) * r - 1.1]); }
function spline(t) { const u = Math.max(0, t) / 1800; const i = Math.min(Math.floor(u), CP.length - 4), f = Math.min(1, u - i); const [p0, p1, p2, p3] = [CP[i], CP[i + 1], CP[i + 2], CP[i + 3]];
  return [0, 1, 2].map((k) => 0.5 * (2 * p1[k] + (p2[k] - p0[k]) * f + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * f * f + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * f * f * f)); }
export function pose(mode, t) {
  if (mode === "iv_figure8") { const a = (t / 9000) * 2 * Math.PI; return [6.5 * Math.sin(a), 2.0 + 0.8 * Math.sin(a * 2), 3.2 * Math.sin(a) * Math.cos(a) - 1.1 + 4.5 * Math.cos(a)]; }
  if (mode === "iv_dolly") { const c = ((t % 5000) + 5000) % 5000, s = c < 2000 ? c / 2000 : c < 3000 ? 1 : c < 4500 ? 1 - (c - 3000) / 1500 : 0; const e = s * s * (3 - 2 * s), r = 7 - 4 * e, a = 0.6 + 0.00009 * t; return [Math.sin(a) * r, 1.8 + 0.6 * e, Math.cos(a) * r - 1.1]; }
  if (mode === "iv_spline") return spline(t);
  return pose2(mode, t);
}
