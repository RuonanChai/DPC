/** run_laptop = run_v7 (Thor) ported to Windows: paths from laptop.config.json, local lock file instead of the machine-wide lock, D3D11 Chrome args, no /proc CPU sampling. Page, server, modules unchanged. usage: node harness/run_laptop.mjs queues/<queue>.jsonl <outdir> */
import fs from "node:fs"; import os from "node:os"; import path from "node:path"; import crypto from "node:crypto"; import { createRequire } from "node:module";
import { startServer } from "./server_dyn.mjs"; import { fileURLToPath } from "node:url";
const E = path.resolve(path.dirname(fileURLToPath(import.meta.url)), ".."); const C = JSON.parse(fs.readFileSync(path.join(E, "laptop.config.json"), "utf8"));
const LOCK = path.join(E, "PHYSICAL_EXECUTOR.lock"); const acquirePhysLock = async ({ trialId }) => { for (let i = 0; fs.existsSync(LOCK); i += 1) { if (i > 7200) throw new Error("lock busy: " + LOCK); await new Promise((r) => setTimeout(r, 500)); } const token = crypto.randomUUID(); fs.writeFileSync(LOCK, JSON.stringify({ trialId, pid: process.pid, token, acquired_at: new Date().toISOString() })); return { token, record: { acquired_at: new Date().toISOString() }, release: () => { try { fs.unlinkSync(LOCK); } catch {} } }; };
const require = createRequire(C.playwright_package_json); const { chromium } = require("playwright");
const NVIDIA_CHROME_ARGS = ["--disable-dev-shm-usage", "--enable-gpu", "--ignore-gpu-blocklist", ...(process.platform === "win32" ? ["--force-high-performance-gpu", "--use-angle=d3d11"] : ["--use-angle=vulkan", "--ozone-platform=x11"]), "--disable-software-rasterizer", "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--disable-web-security", "--allow-running-insecure-content", "--no-proxy-server"];
const sha = (f) => crypto.createHash("sha256").update(fs.readFileSync(f)).digest("hex");
const FROZEN = C.frozen_module; const FROZEN_SHA = "5e273c4ef22fea45e91b289d1afd989b25ed61efee96623c0be7f0ea32fd4515";
if (sha(FROZEN) !== FROZEN_SHA) throw new Error("frozen sha");
export const ARMS = JSON.parse(fs.readFileSync(`${E}/harness/arms_laptop.json`, "utf8"));
const NETS = JSON.parse(fs.readFileSync(`${E}/harness/nets_v5.json`, "utf8"));
const SCENES = { cozy: { asset: "cozy-spaceship_2-lod.rad", position: [0, -6.5, 0], background: "#000000" }, hobbiton: { asset: "tijerin_w6_hobbiton-lod.rad", quaternion: [1, 0, 0, 0], background: "#cafefe" }, coit: { asset: "coit-40m-sh1-lod.rad", quaternion: [1, 0, 0, 0], scale: 10.0, background: "#cafefe", lodSplatScale: 1.5 }, poland: { asset: "poland-lod.rad", quaternion: [1, 0, 0, 0], scale: 0.05, background: "#cafefe" } };
const CPS = [500, 1000, 1500, 2000, 3000, 4000, 5000, 6500, 8000, 10000];
const [qf, outName] = process.argv.slice(2); const tasks = fs.readFileSync(qf, "utf8").trim().split("\n").filter(Boolean).map(JSON.parse);
const OUT = path.join(E, "runs", outName); fs.mkdirSync(OUT, { recursive: true });
const hb = (o) => fs.writeFileSync(`${E}/heartbeat.json`, JSON.stringify({ ts: new Date().toISOString(), pid: process.pid, queue: qf, ...o }));
for (const [ti, t] of tasks.entries()) {
  const id = t.id; const dir = `${OUT}/${id}`; if (fs.existsSync(`${dir}/DONE.json`)) continue; if (fs.existsSync(dir)) { fs.renameSync(dir, `${dir}.interrupted-${Date.now()}`); }
  fs.mkdirSync(dir, { recursive: true }); const arm = ARMS[t.arm]; if (!arm) throw new Error("arm " + t.arm); const S = SCENES[t.scene]; const net = NETS[t.net];
  const mod = arm.module === "FROZEN" ? FROZEN : `${E}/fork/${arm.module}`; const modSha = sha(mod); if (t.mod_sha && t.mod_sha !== modSha) throw new Error(`module sha ${modSha}`);
  const lease = await acquirePhysLock({ trialId: id, runDir: dir, waitMs: 3600e3 }); hb({ trial: id, i: ti, n: tasks.length });
  const udd = fs.mkdtempSync(path.join(os.tmpdir(), "dls-v5-")); let srv, ctx, cell = null, gpu = null, cpu = null, ev = [], ext = null; const load0 = os.loadavg();
  const cfg = { mode: t.mode || "trial", url: null, width: 1280, height: 720, trace: t.trace, cps: t.cps || CPS, dur_ms: t.dur_ms ?? 20000, cap_ms: t.cap_ms ?? 26000, obs_level: t.obs ?? 1, settle_ms: t.trace === "orbit_hold" ? 3000 : null, ablate: !!t.ablate, ablate_pages: t.ablate_pages ?? 6, ablate_pose: t.ablate_pose ?? 10000, fixed_dur: !!t.fixed_dur, warm_ms: 1500, pin_ms: 250, expose_cam: !!arm.sidecar_json, ...(t.max_pages ? { max_pages: t.max_pages } : {}), ...S };
  try {
    srv = await startServer({ roots: { "/h/": `${E}/harness`, "/three/": C.three_dir, "/native/": C.assets_native, "/rac4/": C.assets_rac4 }, net: t.mode === "ref" || t.cos ? NETS.N0 : net, moduleMap: { spark: mod }, onUpload: (u, b) => fs.writeFileSync(`${dir}/${path.basename(u.searchParams.get("name"))}`, b) });
    const base = `http://127.0.0.1:${srv.port}`; cfg.url = t.cos ? `${C.cos_base}/${arm.asset_dir === "rac4" ? "rac4/" : ""}${S.asset}` : `${base}/${arm.asset_dir}/${S.asset}`;
    ctx = await chromium.launchPersistentContext(udd, { headless: false, channel: "chrome", viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1, args: [...NVIDIA_CHROME_ARGS, "--window-size=1300,820"], ignoreDefaultArgs: ["--enable-unsafe-swiftshader"] });
    const page = ctx.pages()[0] || (await ctx.newPage()); const cdp = await ctx.newCDPSession(page); await cdp.send("Network.enable"); const rid = new Set();
    if (t.throttle) await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: t.throttle.latency_ms, downloadThroughput: t.throttle.mbps * 125000, uploadThroughput: -1 });
    cdp.on("Network.requestWillBeSent", (e) => { if (e.request.url.includes(".rad")) { rid.add(e.requestId); ev.push(["req", e.requestId, e.timestamp * 1000, e.request.headers.Range || e.request.headers.range || null, e.request.headers["Cache-Control"] || null]); } });
    cdp.on("Network.responseReceived", (e) => { if (rid.has(e.requestId)) ev.push(["resp", e.requestId, e.timestamp * 1000, e.response.status, e.response.fromDiskCache, e.response.connectionId]); });
    cdp.on("Network.loadingFinished", (e) => { if (rid.has(e.requestId)) ev.push(["fin", e.requestId, e.timestamp * 1000, e.encodedDataLength]); }); cdp.on("Network.loadingFailed", (e) => { if (rid.has(e.requestId)) ev.push(["fail", e.requestId, e.timestamp * 1000, e.errorText, e.canceled]); });
    await page.addInitScript(`(() => { const W = window.Worker; window.__workerLog = []; window.Worker = function (...a) { window.__workerLog.push(performance.now()); return new W(...a); }; window.Worker.prototype = W.prototype; })();`);
    await page.addInitScript(`window.__cfg=${JSON.stringify(cfg)};${arm.init || ""}${(t.init || "")}`); if (t.qc) await page.addInitScript(fs.readFileSync(`${E}/harness/qc_observe.js`, "utf8"));
    if (arm.sidecar_json) await page.addInitScript(`window.__dlsSidecarUrl=${JSON.stringify(`${base}/sidecar/${t.scene}.json`)};window.__dlsPreempt=0;`);
    await page.goto(`${base}/h/page_v4.html`); await page.bringToFront();
    await page.waitForFunction(() => window.__done === true, null, { timeout: t.mode === "ref" ? 1800e3 : 120e3 });
    ext = await page.evaluate(() => ({ opt: window.__optStats || null, workers: window.__workerLog || [], fork: window.__dlsForkVersion || null, ac_present: !!window.__acStats, t0_perf: window.__R ? window.__R.t0 : null })); cpu = { ticks: 0, procs: 0, heap: await page.evaluate(() => (performance.memory ? performance.memory.usedJSHeapSize : null)) };
    if (fs.existsSync("/proc")) for (const p of fs.readdirSync("/proc")) { if (!/^\d+$/.test(p)) continue; try { const c = fs.readFileSync(`/proc/${p}/cmdline`, "utf8"); if (!c.includes(udd)) continue; const st = fs.readFileSync(`/proc/${p}/stat`, "utf8"); const f = st.slice(st.lastIndexOf(")") + 2).split(" "); cpu.ticks += Number(f[11]) + Number(f[12]); cpu.procs += 1; } catch {} }
  } catch (e) { cell = String(e.stack || e).slice(0, 2000); }
  try { await ctx?.close(); } catch {}
  const rec = { platform: process.platform, cos: !!t.cos, throttle: t.throttle || null, id, arm: t.arm, scene: t.scene, trace: t.trace, net: t.net, rep: t.rep ?? null, pair: t.pair ?? null, mode: cfg.mode, module: mod, module_sha: modSha, asset_dir: arm.asset_dir, net_profile: net, cfg, lock_token: lease.token, pid: process.pid, harness_sha: Object.fromEntries(["run_laptop.mjs", "server_dyn.mjs", "page_v4.mjs", "traces_v3.mjs", "arms_laptop.json", "nets_v5.json"].map((f) => [f, sha(`${E}/harness/${f}`)])), cpu, ext, load_before: load0, load_after: os.loadavg(), error: cell, started: lease.record.acquired_at, ended: new Date().toISOString() };
  fs.writeFileSync(`${dir}/cdp.json`, JSON.stringify(ev)); fs.writeFileSync(`${dir}/net.json`, JSON.stringify({ log: srv?.log ?? [], bytes: srv?.state?.bytes ?? srv?.bytes ?? [] })); srv?.close(); fs.rmSync(udd, { recursive: true, force: true });
  fs.writeFileSync(`${dir}/DONE.json`, JSON.stringify(rec, null, 1)); lease.release(); console.log(new Date().toISOString(), id, cell ? "ERR " + cell.slice(0, 160) : "ok");
  await new Promise((r) => setTimeout(r, t.mode === "ref" ? 500 : 1500));
}
hb({ trial: null, done: true });
