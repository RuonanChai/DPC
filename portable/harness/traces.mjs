// Same formulas as DLS_ADAPTIVE measurement_clock.poseForTrace (8 s period) + one C1-continuous walk; camera looks at origin.
export function pose(mode, t, dur = 8000) {
  const ph = t / dur, r = 6; let x = 0, y = 2.2, z = -1.1;
  if (mode === "orbit") { const a = ph * Math.PI * 2; x = Math.sin(a) * r; y = 2.2 + Math.sin(a * 0.5) * 0.5; z = Math.cos(a) * r - 1.1; }
  else if (mode === "stop_go") { const s = Math.floor(t / 2000) % 2, a = ph * Math.PI * 2; if (s === 0) { x = Math.sin(a) * r; z = Math.cos(a) * r - 1.1; } else { x = Math.sin(a * 0.1) * r * 0.2; z = Math.cos(a * 0.1) * r * 0.2 - 1.1; } }
  else if (mode === "burst_turn") { const b = Math.sin(ph * Math.PI * 8) > 0.3 ? 1 : 0.15, a = ph * Math.PI * 4; x = Math.sin(a) * r * b; z = Math.cos(a) * r * b - 1.1; }
  else if (mode === "random_walk") { const s = Math.sin(t * 0.0013) * 10000, a = (s - Math.floor(s)) * Math.PI * 2; x = Math.sin(a) * r * (0.5 + (s % 1) * 0.5); z = Math.cos(a * 1.3) * r - 1.1; }
  else if (mode === "smooth_walk") { const T = t / 1000; x = 3.2 * Math.sin(0.37 * T + 0.4) + 1.5 * Math.sin(0.91 * T + 1.7) + 0.4 * Math.sin(2.3 * T); y = 2.2 + 0.15 * Math.sin(1.9 * T) + 0.2 * Math.sin(0.5 * T + 1); z = -1.1 + 3.6 * Math.cos(0.29 * T + 0.2) + 1.2 * Math.sin(0.73 * T + 0.5); }
  else throw new Error("trace " + mode);
  return [x, y, z];
}
