import * as THREE from "three"; import { SparkRenderer, SplatMesh } from "@sparkjsdev/spark"; import { pose, HOLD_MS } from "/h/traces_v2.mjs";
const cfg = window.__cfg; const W = cfg.width, H = cfg.height; const errs = (window.__errs = []);
window.addEventListener("error", (e) => errs.push(String(e.message))); window.addEventListener("unhandledrejection", (e) => errs.push("rej:" + String(e.reason)));
const warn0 = console.warn; console.warn = (...a) => { try { errs.push("warn:" + a.map(String).join(" ").slice(0, 200)); } catch {} warn0(...a); };
const log0 = console.log; console.log = (...a) => { if (String(a[0]).startsWith("[SPARK DEBUG]")) return; log0(...a); };
const scene = new THREE.Scene(); scene.background = new THREE.Color(cfg.background);
const camera = new THREE.PerspectiveCamera(75, W / H, 0.01, 1000);
const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById("canvas") }); renderer.setPixelRatio(1); renderer.setSize(W, H, false);
const spark = new SparkRenderer({ renderer, pagedExtSplats: true, enableLod: true, enableDriveLod: true, enableLodFetching: true, coneFov0: 70.0, coneFov: 120.0, behindFoveate: 0.2, coneFoveate: 0.4, ...(cfg.max_pages ? { maxPagedSplats: cfg.max_pages * 65536 } : {}) });
spark.lodSplatScale = cfg.lodSplatScale ?? 1.0; scene.add(spark); window.__spark = spark;
const gl = renderer.getContext(); const O = (window.__O = { ev: [], demand: {}, fr: [], fences: [], gpu: [], long: [], mem: [], hist: [], drv: 0, fenceq: [], upages: [] }); const OBS = cfg.obs_level ?? 1;
window.__sparkExpEvent = (e) => { const t = t0 == null ? -1 : performance.now() - t0; if (e.type === "scheduler_decision") { O.drv += 1; if (O.demand[e.chunk] === undefined) O.demand[e.chunk] = +t.toFixed(1); return; } if (e.type === "upload_complete") O.upages.push(e.page); O.ev.push([e.type, +t.toFixed(1), e.chunk ?? null, e.page ?? null, e.num_splats ?? null]); };
try { new PerformanceObserver((l) => { for (const e of l.getEntries()) O.long.push([+(e.startTime - (t0 ?? 0)).toFixed(1), +e.duration.toFixed(1)]); }).observe({ entryTypes: ["longtask"] }); } catch {}
const TQ = null; O.timer_note = "EXT_disjoint_timer_query_webgl2 present but bracketed queries broke framebuffer captures (GL error); GPU time UNAVAILABLE"; let tqq = []; O.timer_ext = !!TQ; const dbg = gl.getExtension("WEBGL_debug_renderer_info");
const setPose = (t) => { const p = pose(cfg.trace, t); camera.position.set(p[0], p[1], p[2]); camera.lookAt(0, 0, 0); camera.updateMatrixWorld(true); };
let world = null; const start = () => { world = new SplatMesh({ url: cfg.url, paged: true }); world.quaternion.set(...(cfg.quaternion ?? [0, 0, 0, 1])).normalize(); world.position.set(...(cfg.position ?? [0, 0, 0])); world.scale.setScalar(cfg.scale ?? 1); scene.add(world); window.__world = world; };
const R = (window.__R = { frames: [], caps: {}, t0: null, t0_wall: null, gpu: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : null, w: W, h: H, cpu_render: [] });
const N = W * H * 4; const bufs = {};
let fvT = null; let warm = 0, t0 = null, lastRaf = null, done = false, refState = null;
const post = async (name, body) => { await fetch(`/upload?name=${encodeURIComponent(name)}`, { method: "POST", body }); };
const resident = () => { const p = spark.pager; if (!p) return []; const r = []; for (let i = 0; i < p.pageToSplatsChunk.length; i += 1) { const sc = p.pageToSplatsChunk[i]; if (sc) { let fr = 1; if (p.acLods) for (const l of p.acLods.values()) { const wm = l.partial && l.partial.get(sc.chunk); if (wm !== undefined) fr = +(wm / 65536).toFixed(3); } r.push(fr === 1 ? sc.chunk : [sc.chunk, fr]); } } return r; };
const histNow = () => { const p = spark.pager; const m = world?.paged; if (!p || !m) return null; const h = {}; const a = spark.lodIndicesCopy || null; return null; };
let idxWrapped = false; const wrapIdx = () => { if (idxWrapped || !spark.updateLodIndices) return; idxWrapped = true; const o = spark.updateLodIndices; spark.updateLodIndices = function (m, k) { try { for (const key of Object.keys(k)) window.__lastIndices = { a: k[key].indices, n: k[key].numSplats }; } catch {} return o.apply(this, arguments); }; };
const qs = () => { const p = spark.pager; return p ? [p.fetchers.length, p.fetched.length, p.pageLru ? p.pageLru.size : -1, p.newUploads.length + p.readyUploads.length] : [0, 0, 0, 0]; };
async function ablate() {
  const raf = () => new Promise((r) => requestAnimationFrame(r)); const P = spark.pager; const m = world.paged; const out = []; spark.enableDriveLod = false; spark.enableLodFetching = false; P.autoDrive = false; P.processFetched = () => {};
  const pump = async (n) => { for (let i = 0; i < n; i += 1) { setPose(cfg.ablate_pose); renderer.render(scene, camera); await raf(); } };
  const settleSort = async () => { let k = 0; while (k < 90) { setPose(cfg.ablate_pose); spark.setDirty && spark.setDirty(); renderer.render(scene, camera); await raf(); k += 1; if (k > 40 && !spark.sorting) break; } };
  const cap = async (name) => { setPose(cfg.ablate_pose); renderer.render(scene, camera); gl.finish(); const px = read(); await post(name, px); let h = 2166136261; for (let i = 0; i < px.length; i += 4) { h ^= px[i] + (px[i + 1] << 8) + (px[i + 2] << 16); h = Math.imul(h, 16777619); } return h >>> 0; };
  await settleSort(); world.updateVersion(); await settleSort(); world.updateVersion(); await settleSort(); const b1 = await cap("abl_base1.rgba"); await pump(3); const b2 = await cap("abl_base2.rgba");
  const tex = P.packedTexture.value; const data = tex.image.data; const PS = P.pageSplats; const hist = {}; const idxTex = m.dynoIndices.value; 
  const drawnPages = new Map(); const ix = window.__lastIndices; if (ix) for (let i = 0; i < ix.n; i += 1) { const pg = ix.a[i] >>> 16; drawnPages.set(pg, (drawnPages.get(pg) || 0) + 1); }
  const la = new Set((window.__sdlStats && window.__sdlStats.lookahead_chunks) || []); const top = [...drawnPages.entries()].sort((a, b) => b[1] - a[1]).slice(0, cfg.ablate_pages ?? 6); for (let pg = 0; pg < P.pageToSplatsChunk.length; pg += 1) { const sc = P.pageToSplatsChunk[pg]; if (sc && la.has(sc.chunk) && !top.some((x) => x[0] === pg)) top.push([pg, drawnPages.get(pg) || 0]); } const occ = (h) => h; out.push({ base1: b1, base2: b2, noise_equal: b1 === b2, pages: top.length, blank_hash: (() => { let h = 2166136261; for (let i = 0; i < W * H * 4; i += 4) h = Math.imul(h ^ 0, 16777619); return h >>> 0; })() });
  for (const [pg, n] of top) { const chunk = P.pageToSplatsChunk[pg]?.chunk ?? null; const s = pg * PS * 4; const save = new Uint32Array(PS); for (let i = 0; i < PS; i += 1) { save[i] = data[s + i * 4 + 3]; data[s + i * 4 + 3] = 0; }
    tex.addLayerUpdate(pg); tex.needsUpdate = true; world.updateVersion(); await settleSort(); const masked = await cap(`abl_mask_${pg}.rgba`); for (let i = 0; i < PS; i += 1) data[s + i * 4 + 3] = save[i]; tex.addLayerUpdate(pg); tex.needsUpdate = true; world.updateVersion(); await settleSort(); const rest = await cap(`abl_rest_${pg}.rgba`); out.push({ page: pg, chunk, lookahead: la.has(chunk), drawn: n, masked_hash: masked, restored_hash: rest, restored_equals_base: rest === b1 }); }
  return out; }
async function finish() { done = true; if (cfg.ablate && !window.__ablated) { window.__ablated = true; renderer.setAnimationLoop(null); try { R.ablation = await ablate(); } catch (e) { R.ablation = { error: String(e && e.stack || e) }; } } renderer.setAnimationLoop(null); R.errs = errs; R.sdl = window.__sdlStats ? JSON.parse(JSON.stringify(window.__sdlStats, (k, v) => (k === "admission_events" ? undefined : v))) : null; R.ac = window.__acStats || null; R.fork = window.__dlsForkVersion || null; R.dlsnext = window.__dlsNextStats || null; R.obs = window.__obs || null; R.O = O; R.hold_ms = HOLD_MS; R.fv_run = fvT;
  try { R.res = performance.getEntriesByType("resource").filter((e) => e.name.includes(".rad")).map((e) => [e.startTime - t0, e.responseEnd - t0]); } catch {}
  for (const [cp, b] of Object.entries(bufs)) await post(`cap_${cp}.rgba`, b.px); await post("R.json", JSON.stringify(R)); window.__done = true; }
function read() { gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); const px = new Uint8Array(N); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, px); return px; }
function runFrame() {
  const n = performance.now();
  wrapIdx(); if (t0 == null) { setPose(0); renderer.render(scene, camera); warm += 1; if (warm === 1) window.__warmStart = n; if (n - window.__warmStart > cfg.warm_ms) { t0 = performance.now(); R.t0 = t0; R.t0_wall = performance.timeOrigin + t0; if (cfg.expose_cam) { window.__slDiagCam = camera; window.__measT0 = t0; } start(); } lastRaf = n; return; }
  const el = n - t0; let tp = el; let cp = null; for (const c of cfg.cps) if (el >= c - cfg.pin_ms && el < c) { tp = c; cp = c; break; }
  setPose(tp); const rs = performance.now() - t0; let tqOn = false; if (TQ && OBS > 1 && R.frames.length % 5 === 0 && tqq.length < 8) { const qr = gl.createQuery(); gl.beginQuery(TQ.TIME_ELAPSED_EXT, qr); tqq.push([qr, +el.toFixed(1)]); tqOn = true; } renderer.render(scene, camera); if (tqOn) gl.endQuery(TQ.TIME_ELAPSED_EXT); for (let i = tqq.length - 1; i >= 0; i -= 1) { const [qr, tt] = tqq[i]; if (gl.getQueryParameter(qr, gl.QUERY_RESULT_AVAILABLE)) { if (!gl.getParameter(TQ.GPU_DISJOINT_EXT)) O.gpu.push([tt, +(gl.getQueryParameter(qr, gl.QUERY_RESULT) / 1e6).toFixed(3)]); gl.deleteQuery(qr); tqq.splice(i, 1); } } const re = performance.now() - t0;
  let cap = 0;
  if (cp != null && rs >= cp - 100 && re < cp) { gl.finish(); const gc = performance.now() - t0; const e0 = gl.getError(); const px = read(); const e1 = gl.getError(); const ce = performance.now() - t0; cap = ce - re;
    if (gc < cp && e0 === 0 && e1 === 0) { bufs[cp] = { px }; R.caps[cp] = { rs, re, gc, ce, frame: renderer.info.render.frame, pos: camera.position.toArray(), quat: camera.quaternion.toArray(), drawn: world?.paged?.numSplats ?? 0, active: spark.activeSplats, sorting: !!spark.sorting, last_sort: spark.lastSortTime != null ? spark.lastSortTime - t0 : null }; } }
  const q = qs();
  if (OBS && q[3] !== undefined) { const P = spark.pager; if (P && P.readyUploads) { } if (O.upages.length) { const pages = O.upages.splice(0); const fs = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush(); O.fenceq.push([fs, re, pages]); } for (let i = O.fenceq.length - 1; i >= 0; i -= 1) { const [fs, t1, pages] = O.fenceq[i]; const st = gl.clientWaitSync(fs, 0, 0); if (st === gl.ALREADY_SIGNALED || st === gl.CONDITION_SATISFIED) { O.fences.push([+t1.toFixed(1), +(performance.now() - t0).toFixed(1), pages]); gl.deleteSync(fs); O.fenceq.splice(i, 1); } } }
  if (OBS && (Math.floor(el / 1000) !== Math.floor((lastRaf - t0) / 1000)) && performance.memory) O.mem.push([+el.toFixed(0), performance.memory.usedJSHeapSize]);
  if (cfg.settle_ms != null && el >= cfg.settle_ms - 500 && el <= cfg.settle_ms + 2300) O.fr.push([+el.toFixed(1), resident()]);
  else if (OBS > 1 && R.frames.length % 10 === 0) O.fr.push([+el.toFixed(1), resident()]);
  R.frames.push([+el.toFixed(1), +(n - lastRaf).toFixed(1), world?.paged?.numSplats ?? 0, spark.activeSplats, q[0], q[1], q[2], +(re - rs).toFixed(1), +cap.toFixed(1), spark.lastSortTime != null ? +(spark.lastSortTime - t0).toFixed(0) : null, spark.display === spark.current ? 1 : 0]); lastRaf = n;
  if (fvT == null && spark.activeSplats > 0) fvT = el; const need = cfg.fixed_dur ? cfg.dur_ms : Math.max(cfg.dur_ms, (fvT == null ? 0 : fvT + 10400)); if (el > need || el > cfg.cap_ms) { finish(); }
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
    setPose(cp); renderer.render(scene, camera); gl.finish(); const px = read(); const oracle = spark.pager ? [...new Set(spark.pager.fetchPriority.map((x) => x.chunk))] : null; out.push({ cp, oracle_chunks: oracle, missing: R.refdbg.missing, pages: R.refdbg.pages, maxPages: R.refdbg.maxPages, drawn: lastN, active: spark.activeSplats, pos: camera.position.toArray(), quat: camera.quaternion.toArray(), wait: performance.now() - begin, glerr: gl.getError() }); await post(`ref_${cp}.rgba`, px); }
  R.refs = out; await finish();
}
if (cfg.mode === "ref") refLoop(); else renderer.setAnimationLoop(runFrame);
