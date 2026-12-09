import * as THREE from "three"; import { SparkRenderer, SplatMesh } from "@sparkjsdev/spark"; import { pose } from "/h/traces.mjs";
const cfg = window.__cfg; const W = cfg.width, H = cfg.height; const errs = (window.__errs = []);
window.addEventListener("error", (e) => errs.push(String(e.message))); window.addEventListener("unhandledrejection", (e) => errs.push("rej:" + String(e.reason)));
const warn0 = console.warn; console.warn = (...a) => { try { errs.push("warn:" + a.map(String).join(" ").slice(0, 200)); } catch {} warn0(...a); };
const log0 = console.log; console.log = (...a) => { if (String(a[0]).startsWith("[SPARK DEBUG]")) return; log0(...a); };
const scene = new THREE.Scene(); scene.background = new THREE.Color(cfg.background);
const camera = new THREE.PerspectiveCamera(75, W / H, 0.01, 1000);
const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById("canvas") }); renderer.setPixelRatio(1); renderer.setSize(W, H, false);
const spark = new SparkRenderer({ renderer, pagedExtSplats: true, enableLod: true, enableDriveLod: true, enableLodFetching: true, coneFov0: 70.0, coneFov: 120.0, behindFoveate: 0.2, coneFoveate: 0.4, ...(cfg.max_pages ? { maxPagedSplats: cfg.max_pages * 65536 } : {}) });
spark.lodSplatScale = cfg.lodSplatScale ?? 1.0; scene.add(spark); window.__spark = spark;
const gl = renderer.getContext(); const dbg = gl.getExtension("WEBGL_debug_renderer_info");
const setPose = (t) => { const p = pose(cfg.trace, t); camera.position.set(p[0], p[1], p[2]); camera.lookAt(0, 0, 0); camera.updateMatrixWorld(true); };
let world = null; const start = () => { world = new SplatMesh({ url: cfg.url, paged: true }); world.quaternion.set(...(cfg.quaternion ?? [0, 0, 0, 1])).normalize(); world.position.set(...(cfg.position ?? [0, 0, 0])); world.scale.setScalar(cfg.scale ?? 1); scene.add(world); window.__world = world; };
const R = (window.__R = { frames: [], caps: {}, t0: null, t0_wall: null, gpu: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : null, w: W, h: H, cpu_render: [] });
const N = W * H * 4; const bufs = {};
let warm = 0, t0 = null, lastRaf = null, done = false, refState = null;
const post = async (name, body) => { await fetch(`/upload?name=${encodeURIComponent(name)}`, { method: "POST", body }); };
const qs = () => { const p = spark.pager; return p ? [p.fetchers.length, p.fetched.length, p.pageLru ? p.pageLru.size : -1, p.newUploads.length + p.readyUploads.length] : [0, 0, 0, 0]; };
async function finish() { done = true; renderer.setAnimationLoop(null); R.errs = errs; R.sdl = window.__sdlStats ? JSON.parse(JSON.stringify(window.__sdlStats, (k, v) => (k === "admission_events" ? undefined : v))) : null; R.ac = window.__acStats || null; R.fork = window.__dlsForkVersion || null; R.dlsnext = window.__dlsNextStats || null; R.obs = window.__obs || null;
  try { R.res = performance.getEntriesByType("resource").filter((e) => e.name.includes(".rad")).map((e) => [e.startTime - t0, e.responseEnd - t0]); } catch {}
  for (const [cp, b] of Object.entries(bufs)) await post(`cap_${cp}.rgba`, b.px); await post("R.json", JSON.stringify(R)); window.__done = true; }
function read() { gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); const px = new Uint8Array(N); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, px); return px; }
function runFrame() {
  const n = performance.now();
  if (t0 == null) { setPose(0); renderer.render(scene, camera); warm += 1; if (warm === 1) window.__warmStart = n; if (n - window.__warmStart > cfg.warm_ms) { t0 = performance.now(); R.t0 = t0; R.t0_wall = performance.timeOrigin + t0; if (cfg.expose_cam) { window.__slDiagCam = camera; window.__measT0 = t0; } start(); } lastRaf = n; return; }
  const el = n - t0; let tp = el; let cp = null; for (const c of cfg.cps) if (el >= c - cfg.pin_ms && el < c) { tp = c; cp = c; break; }
  setPose(tp); const rs = performance.now() - t0; renderer.render(scene, camera); const re = performance.now() - t0;
  let cap = 0;
  if (cp != null && rs >= cp - 100 && re < cp) { gl.finish(); const gc = performance.now() - t0; const e0 = gl.getError(); const px = read(); const e1 = gl.getError(); const ce = performance.now() - t0; cap = ce - re;
    if (gc < cp && e0 === 0 && e1 === 0) { bufs[cp] = { px }; R.caps[cp] = { rs, re, gc, ce, frame: renderer.info.render.frame, pos: camera.position.toArray(), quat: camera.quaternion.toArray(), drawn: world?.paged?.numSplats ?? 0, active: spark.activeSplats, sorting: !!spark.sorting, last_sort: spark.lastSortTime != null ? spark.lastSortTime - t0 : null }; } }
  const q = qs(); R.frames.push([+el.toFixed(1), +(n - lastRaf).toFixed(1), world?.paged?.numSplats ?? 0, spark.activeSplats, q[0], q[1], q[2], +(re - rs).toFixed(1), +cap.toFixed(1), spark.lastSortTime != null ? +(spark.lastSortTime - t0).toFixed(0) : null, spark.display === spark.current ? 1 : 0]); lastRaf = n;
  if (el > cfg.dur_ms) { finish(); }
}
// reference mode: hold each checkpoint pose until the paging system is quiescent, then read the presented frame
async function refLoop() {
  const raf = () => new Promise((r) => requestAnimationFrame(r)); t0 = performance.now(); R.t0 = t0; start(); const out = [];
  for (const cp of cfg.cps) { let lastN = -1, lastChange = performance.now(); const begin = performance.now(); let v0 = null;
    while (true) { setPose(cp); renderer.render(scene, camera); const q = qs(); const d = world?.paged?.numSplats ?? 0; const p = spark.pager;
      const missing = p ? p.fetchPriority.filter(({ splats, chunk }) => !p.getSplatsChunk(splats, chunk)).length : 1;
      const active = (p ? p.fetchers.length + p.fetched.length + p.newUploads.length + p.readyUploads.length + (p.acEnhQ ? p.acEnhQ.length : 0) + (p.acEnhBusy ? 1 : 0) : 1) > 0;
      if (Math.abs(d - lastN) > 0 || active) { lastN = d; lastChange = performance.now(); } R.refdbg = { cp, d, missing, q, sorting: spark.sorting, pages: p ? p.pageLru.size : 0, maxPages: p ? p.maxPages : 0, w: performance.now() - begin };
      if (performance.now() - lastChange > 2000 && d > 0 && !spark.sorting) break; if (performance.now() - begin > 120000) { out.push({ cp, timeout: true }); break; } await raf(); }
    setPose(cp); renderer.render(scene, camera); gl.finish(); const px = read(); out.push({ cp, missing: R.refdbg.missing, pages: R.refdbg.pages, maxPages: R.refdbg.maxPages, drawn: lastN, active: spark.activeSplats, pos: camera.position.toArray(), quat: camera.quaternion.toArray(), wait: performance.now() - begin, glerr: gl.getError() }); await post(`ref_${cp}.rgba`, px); }
  R.refs = out; await finish();
}
if (cfg.mode === "ref") refLoop(); else renderer.setAnimationLoop(runFrame);
