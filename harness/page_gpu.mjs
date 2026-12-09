import * as THREE from "three"; import { SparkRenderer, SplatMesh } from "@sparkjsdev/spark"; import { pose, HOLD_MS } from "/h/traces_v3.mjs"; /* page_gpu: instrumentation-only copy of page_v4 (GPU timer + upload accounting; no captures when cfg.nocap). Mechanism code untouched. */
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
const TQ = null; O.timer_note = "page_gpu: GPU time via window.__G (segmented TIME_ELAPSED queries), not O.gpu";
const G = (window.__G = (() => {
  const on = !!cfg.instr; let tq = on && cfg.gpu_timer !== false ? gl.getExtension("EXT_disjoint_timer_query_webgl2") : null;
  const S = { on, ext: !!tq, ext_listed: (gl.getSupportedExtensions() || []).includes("EXT_disjoint_timer_query_webgl2"), every: cfg.gpu_every || 1, frames: [], up: [], issued: 0, read: 0, frames_timed: 0, frames_skipped: 0, disjoint_events: 0, disjoint_frames_dropped: 0, incomplete: 0, standalone: 0, maxq: 0, glerr: [], unread_at_end: 0, bits: tq ? gl.getQuery(tq.TIMESTAMP_EXT, tq.QUERY_COUNTER_BITS_EXT) : null };
  let cur = null, fr = null, inR = false, outstanding = 0, fn = 0; const MAXQ = 96; let pend = [];
  S.ctx = []; S.exc = []; const cv = renderer.domElement; cv.addEventListener("webglcontextlost", () => { S.ctx.push(["lost", t0 == null ? -1 : +(performance.now() - t0).toFixed(0)]); });
  cv.addEventListener("webglcontextrestored", () => { S.ctx.push(["restored", t0 == null ? -1 : +(performance.now() - t0).toFixed(0)]); if (on && cfg.gpu_timer !== false) { tq = gl.getExtension("EXT_disjoint_timer_query_webgl2"); S.ext_after_restore = !!tq; } pend = []; cur = null; fr = null; outstanding = 0; S.resets = (S.resets || 0) + 1; });
  const begin = (kind) => { if (!tq || cur || outstanding >= MAXQ) return false; const q = gl.createQuery(); gl.beginQuery(tq.TIME_ELAPSED_EXT, q); cur = [q, kind]; outstanding += 1; S.issued += 1; if (outstanding > S.maxq) S.maxq = outstanding; return true; };
  const end = () => { if (!cur) return null; gl.endQuery(tq.TIME_ELAPSED_EXT); const c = cur; cur = null; return c; };
  const CH = { [gl.RGBA]: 4, [gl.RGBA_INTEGER]: 4, [gl.RGB]: 3, [gl.RGB_INTEGER]: 3, [gl.RG]: 2, [gl.RG_INTEGER]: 2, [gl.RED]: 1, [gl.RED_INTEGER]: 1 };
  const BP = { [gl.UNSIGNED_INT]: 4, [gl.INT]: 4, [gl.FLOAT]: 4, [gl.UNSIGNED_SHORT]: 2, [gl.SHORT]: 2, [gl.HALF_FLOAT]: 2, [gl.UNSIGNED_BYTE]: 1, [gl.BYTE]: 1 };
  const wrap = (name, kind, dims) => { const o = gl[name]; gl[name] = function (...a) { const [w, h, d] = dims(a); const fmt = a[name.startsWith("texImage") ? (kind === "u3" ? 7 : 6) : (kind === "u3" ? 8 : 6)]; const ty = a[name.startsWith("texImage") ? (kind === "u3" ? 8 : 7) : (kind === "u3" ? 9 : 7)];
      const b = (w * h * (d || 1)) * (CH[fmt] || 0) * (BP[ty] || 0); const c0 = performance.now(); let split = false, alone = false;
      if (tq) { if (fr) { if (cur) { fr.segs.push(end()); if (begin(kind)) split = true; else fr.incomplete = true; } else fr.incomplete = true; } else if (!inR && begin(kind)) alone = true; }
      try { return o.apply(gl, a); } finally { const c1 = performance.now();
        if (split) { fr.segs.push(end()); if (!begin("draw")) fr.incomplete = true; } else if (alone) { pend.push({ el: t0 == null ? -1 : c0 - t0, segs: [end()], alone: true }); S.standalone += 1; }
        S.up.push([t0 == null ? -1 : +(c0 - t0).toFixed(1), kind, b, +(c1 - c0).toFixed(3), fr ? 1 : 0, name]); } }; };
  if (on) { wrap("texSubImage3D", "u3", (a) => [a[5], a[6], a[7]]); wrap("texImage3D", "u3", (a) => [a[3], a[4], a[5]]); wrap("texSubImage2D", "u2", (a) => [a[4], a[5], 1]); wrap("texImage2D", "u2", (a) => (a.length >= 9 ? [a[3], a[4], 1] : [0, 0, 0])); }
  const frameBegin = (el) => { inR = true; if (!tq) return; if (S.pre_t0_err === undefined) S.pre_t0_err = gl.getError(); fn += 1; if ((fn - 1) % S.every !== 0) return; fr = { el, segs: [] }; if (!begin("draw")) { fr = null; S.frames_skipped += 1; } };
  const frameEnd = () => { inR = false; if (!fr) return; const c = end(); if (c) fr.segs.push(c); pend.push(fr); S.frames_timed += 1; fr = null; };
  const poll = (el) => { try { poll0(el); } catch (e) { if (S.exc.length < 5) S.exc.push(String(e && e.stack || e).slice(0, 300)); } };
  const poll0 = (el) => { if (!tq) return; if (on && fn % 120 === 0) { const e = gl.getError(); if (e) S.glerr.push([+el.toFixed(0), e]); }
    if (gl.getParameter(tq.GPU_DISJOINT_EXT)) { S.disjoint_events += 1; for (const p of pend) { for (const sg of p.segs) gl.deleteQuery(sg[0]); outstanding -= p.segs.length; if (!p.alone) S.disjoint_frames_dropped += 1; } pend = []; return; }
    while (pend.length) { const p = pend[0]; if (!p.segs.every((sg) => gl.getQueryParameter(sg[0], gl.QUERY_RESULT_AVAILABLE))) break; const acc = { draw: 0, u3: 0, u2: 0 }; for (const [q, k] of p.segs) { acc[k] += gl.getQueryParameter(q, gl.QUERY_RESULT); gl.deleteQuery(q); } outstanding -= p.segs.length; S.read += p.segs.length; if (p.incomplete) S.incomplete += 1;
      S.frames.push([+p.el.toFixed(1), +(acc.draw / 1e6).toFixed(4), +(acc.u3 / 1e6).toFixed(4), +(acc.u2 / 1e6).toFixed(4), p.segs.length, p.alone ? 1 : 0, p.incomplete ? 1 : 0]); pend.shift(); } };
  const close = () => { S.unread_at_end = pend.length; for (const p of pend) for (const sg of p.segs) gl.deleteQuery(sg[0]); pend = []; return S; };
  return { frameBegin, frameEnd, poll, close, S };
})()); let tqq = []; O.timer_ext = !!TQ; const dbg = gl.getExtension("WEBGL_debug_renderer_info");
const setPose = (t) => { const p = pose(cfg.trace, t); camera.position.set(p[0], p[1], p[2]); camera.lookAt(0, 0, 0); camera.updateMatrixWorld(true); };
let world = null; const start = () => { world = new SplatMesh({ url: cfg.url, paged: true }); world.quaternion.set(...(cfg.quaternion ?? [0, 0, 0, 1])).normalize(); world.position.set(...(cfg.position ?? [0, 0, 0])); world.scale.setScalar(cfg.scale ?? 1); scene.add(world); window.__world = world; };
const R = (window.__R = { frames: [], caps: {}, t0: null, t0_wall: null, gpu: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : null, w: W, h: H, cpu_render: [] });
const N = W * H * 4; const bufs = {};
let fvT = null; let warm = 0, t0 = null, lastRaf = null, done = false, refState = null;
const post = async (name, body) => { await fetch(`/upload?name=${encodeURIComponent(name)}`, { method: "POST", body }); };
const resident = () => { const p = spark.pager; if (!p) return []; const r = []; for (let i = 0; i < p.pageToSplatsChunk.length; i += 1) { const sc = p.pageToSplatsChunk[i]; if (sc) { let fr = 1; if (p.acLods) for (const l of p.acLods.values()) { const wm = l.partial && l.partial.get(sc.chunk); if (wm !== undefined) fr = +(wm / 65536).toFixed(3); } r.push(fr === 1 ? sc.chunk : [sc.chunk, fr]); } } return r; };
const histNow = () => { const p = spark.pager; const m = world?.paged; if (!p || !m) return null; const h = {}; const a = spark.lodIndicesCopy || null; return null; };
let idxWrapped = false; const wrapIdx = () => { if (idxWrapped || !spark.updateLodIndices) return; idxWrapped = true; const o = spark.updateLodIndices; spark.updateLodIndices = function (m, k) { try { for (const key of Object.keys(k)) window.__lastIndices = { a: k[key].indices, n: k[key].numSplats }; } catch {} return o.apply(this, arguments); }; };
O.up = []; O.evict = []; let upWrapped = false; const upPend = []; const upQ = [];
const wrapUp = () => { const P = spark.pager; if (upWrapped || !P) return; upWrapped = true; const o = P.uploadPage; P.uploadPage = function (page, pa, ex, ea, off) { const r = o.apply(this, arguments); try { const sc = this.pageToSplatsChunk[page]; upPend.push([sc ? sc.chunk : -1, off || 0, pa.length / 4, performance.now() - t0]); } catch {} return r; }; const rm = P.removeSplatsChunkPage; P.removeSplatsChunkPage = function (sp, chunk, page) { O.evict.push([+(performance.now() - t0).toFixed(1), chunk]); return rm.apply(this, arguments); }; };
const upPoll = () => { if (upPend.length) { const fs = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush(); upQ.push([fs, upPend.splice(0)]); } for (let i = upQ.length - 1; i >= 0; i -= 1) { const st = gl.clientWaitSync(upQ[i][0], 0, 0); if (st === gl.ALREADY_SIGNALED || st === gl.CONDITION_SATISFIED) { const t = performance.now() - t0; for (const u of upQ[i][1]) O.up.push([u[0], u[1], u[2], +u[3].toFixed(1), +t.toFixed(1)]); gl.deleteSync(upQ[i][0]); upQ.splice(i, 1); } } };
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
async function finish() { done = true; if (cfg.ablate && !window.__ablated) { window.__ablated = true; renderer.setAnimationLoop(null); try { R.ablation = await ablate(); } catch (e) { R.ablation = { error: String(e && e.stack || e) }; } } renderer.setAnimationLoop(null); R.errs = errs; R.sdl = window.__sdlStats ? JSON.parse(JSON.stringify(window.__sdlStats, (k, v) => (k === "admission_events" ? undefined : v))) : null; R.ac = window.__acStats || null; R.fork = window.__dlsForkVersion || null; R.dlsnext = window.__dlsNextStats || null; R.obs = window.__obs || null; R.O = O; R.G = G.close(); R.hold_ms = HOLD_MS; R.fv_run = fvT;
  try { R.res = performance.getEntriesByType("resource").filter((e) => e.name.includes(".rad")).map((e) => [e.startTime - t0, e.responseEnd - t0]); } catch {}
  for (const [cp, b] of Object.entries(bufs)) await post(`cap_${cp}.rgba`, b.px); await post("R.json", JSON.stringify(R)); window.__done = true; }
function read() { gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null); const px = new Uint8Array(N); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, px); return px; }
function runFrame() {
  const n = performance.now();
  wrapIdx(); wrapUp(); if (t0 == null) { setPose(0); renderer.render(scene, camera); warm += 1; if (warm === 1) window.__warmStart = n; if (n - window.__warmStart > cfg.warm_ms) { t0 = performance.now(); R.t0 = t0; R.t0_wall = performance.timeOrigin + t0; if (cfg.expose_cam) { window.__slDiagCam = camera; window.__measT0 = t0; } start(); } lastRaf = n; return; }
  const el = n - t0; let tp = el; let cp = null; for (const c of cfg.cps) if (el >= c - cfg.pin_ms && el < c) { tp = c; cp = c; break; }
  setPose(tp); const rs = performance.now() - t0; G.frameBegin(el); renderer.render(scene, camera); G.frameEnd(); G.poll(el); const re = performance.now() - t0;
  let cap = 0;
  if (!cfg.nocap && cp != null && rs >= cp - 100 && re < cp) { gl.finish(); const gc = performance.now() - t0; const e0 = gl.getError(); const px = read(); const e1 = gl.getError(); const ce = performance.now() - t0; cap = ce - re;
    if (gc < cp && e0 === 0 && e1 === 0) { bufs[cp] = { px }; R.caps[cp] = { rs, re, gc, ce, frame: renderer.info.render.frame, pos: camera.position.toArray(), quat: camera.quaternion.toArray(), drawn: world?.paged?.numSplats ?? 0, active: spark.activeSplats, sorting: !!spark.sorting, last_sort: spark.lastSortTime != null ? spark.lastSortTime - t0 : null }; } }
  const q = qs(); if (OBS) upPoll();
  if (OBS && q[3] !== undefined) { const P = spark.pager; if (P && P.readyUploads) { } if (O.upages.length) { const pages = O.upages.splice(0); const fs = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0); gl.flush(); O.fenceq.push([fs, re, pages]); } for (let i = O.fenceq.length - 1; i >= 0; i -= 1) { const [fs, t1, pages] = O.fenceq[i]; const st = gl.clientWaitSync(fs, 0, 0); if (st === gl.ALREADY_SIGNALED || st === gl.CONDITION_SATISFIED) { O.fences.push([+t1.toFixed(1), +(performance.now() - t0).toFixed(1), pages]); gl.deleteSync(fs); O.fenceq.splice(i, 1); } } }
  if (OBS && (Math.floor(el / 1000) !== Math.floor((lastRaf - t0) / 1000)) && performance.memory) O.mem.push([+el.toFixed(0), performance.memory.usedJSHeapSize]);
  if (cfg.settle_ms != null && el >= cfg.settle_ms - 500 && el <= cfg.settle_ms + 2300) O.fr.push([+el.toFixed(1), resident()]);
  else if (OBS > 1 && R.frames.length % 10 === 0) O.fr.push([+el.toFixed(1), resident()]);
  R.frames.push([+el.toFixed(1), +(n - lastRaf).toFixed(1), world?.paged?.numSplats ?? 0, spark.activeSplats, q[0], q[1], q[2], +(re - rs).toFixed(1), +cap.toFixed(1), spark.lastSortTime != null ? +(spark.lastSortTime - t0).toFixed(0) : null, spark.display === spark.current ? 1 : 0, +camera.position.x.toFixed(12), +camera.position.y.toFixed(12), +camera.position.z.toFixed(12), spark.sorting ? 1 : 0]); lastRaf = n;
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
