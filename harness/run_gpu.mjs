/** GPU-timing runner (copy of run_v6: page_gpu, no captures, per-thread CPU snapshots). Queue runner (one Chrome at a time under the machine-wide lock). usage: node run.mjs queue.jsonl outdir */
import fs from "node:fs"; import os from "node:os"; import path from "node:path"; import crypto from "node:crypto"; import { createRequire } from "node:module";
import { acquirePhysLock } from "../../../DLS_V4/AUTO_20261125/work/DLS_NEXT/lib/global_phys_lock.mjs"; import { startServer } from "./server_dyn.mjs";
const E = "/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125"; const WK = "/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/work";
const require = createRequire(`${WK}/spark-main/package.json`); const { chromium } = require("playwright");
const { NVIDIA_CHROME_ARGS } = await import(`${WK}/spark-main/scripts/lib/local_stutter_nvidia_chrome.mjs`);
const sha = (f) => crypto.createHash("sha256").update(fs.readFileSync(f)).digest("hex");
const FROZEN = "/home/ruonanchai/research/DLS/spark-main/dist/spark.module.js"; const FROZEN_SHA = "5e273c4ef22fea45e91b289d1afd989b25ed61efee96623c0be7f0ea32fd4515";
if (sha(FROZEN) !== FROZEN_SHA) throw new Error("frozen sha");
export const ARMS = JSON.parse(fs.readFileSync(`${E}/harness/arms_v5.json`, "utf8"));
const NETS = JSON.parse(fs.readFileSync(`${E}/harness/nets_v5.json`, "utf8"));
const SCENES = { cozy: { asset: "cozy-spaceship_2-lod.rad", position: [0, -6.5, 0], background: "#000000" }, hobbiton: { asset: "tijerin_w6_hobbiton-lod.rad", quaternion: [1, 0, 0, 0], background: "#cafefe" }, coit: { asset: "coit-40m-sh1-lod.rad", quaternion: [1, 0, 0, 0], scale: 10.0, background: "#cafefe", lodSplatScale: 1.5 }, poland: { asset: "poland-lod.rad", quaternion: [1, 0, 0, 0], scale: 0.05, background: "#cafefe" } };
const CPS = [500, 1000, 1500, 2000, 3000, 4000, 5000, 6500, 8000, 10000];
const procTree = (udd) => { const all = {}; for (const p of fs.readdirSync("/proc")) { if (!/^\d+$/.test(p)) continue; try { const st = fs.readFileSync(`/proc/${p}/stat`, "utf8"); const f = st.slice(st.lastIndexOf(")") + 2).split(" "); all[p] = { ppid: f[1], cmd: fs.readFileSync(`/proc/${p}/cmdline`, "utf8") }; } catch {} }
  const set = new Set(Object.keys(all).filter((p) => all[p].cmd.includes(udd))); let ch = true; while (ch) { ch = false; for (const p in all) if (!set.has(p) && set.has(all[p].ppid)) { set.add(p); ch = true; } } return [...set].map((p) => [p, all[p].cmd]); };
const threadSnap = (udd) => { const out = {}; const t = performance.now(); for (const [p, cmd] of procTree(udd)) { const ty = (cmd.match(/--type=([a-z-]+)/) || [0, "browser"])[1]; const sub = (cmd.match(/--utility-sub-type=([\w.]+)/) || [0, ""])[1]; try { for (const tid of fs.readdirSync(`/proc/${p}/task`)) { try { const st = fs.readFileSync(`/proc/${p}/task/${tid}/stat`, "utf8"); const comm = st.slice(st.indexOf("(") + 1, st.lastIndexOf(")")); const f = st.slice(st.lastIndexOf(")") + 2).split(" "); const k = `${ty}${sub ? ":" + sub : ""}|${comm}`; out[k] = (out[k] || 0) + Number(f[11]) + Number(f[12]); } catch {} } } catch {} } return { ts: Date.now(), snap_ms: +(performance.now() - t).toFixed(1), ticks: out }; };
const [qf, outName] = process.argv.slice(2); const tasks = fs.readFileSync(qf, "utf8").trim().split("\n").filter(Boolean).map(JSON.parse);
const OUT = `${E}/runs/${outName}`; fs.mkdirSync(OUT, { recursive: true });
const hb = (o) => fs.writeFileSync(`${E}/heartbeat.json`, JSON.stringify({ ts: new Date().toISOString(), pid: process.pid, queue: qf, ...o }));
for (const [ti, t] of tasks.entries()) {
  const id = t.id; const dir = `${OUT}/${id}`; if (fs.existsSync(`${dir}/DONE.json`)) continue; if (fs.existsSync(dir)) { fs.renameSync(dir, `${dir}.interrupted-${Date.now()}`); }
  fs.mkdirSync(dir, { recursive: true }); const arm = ARMS[t.arm]; if (!arm) throw new Error("arm " + t.arm); const S = SCENES[t.scene]; const net = NETS[t.net];
  const mod = arm.module === "FROZEN" ? FROZEN : `${E}/fork/${arm.module}`; const modSha = sha(mod); if (t.mod_sha && t.mod_sha !== modSha) throw new Error(`module sha ${modSha}`);
  const lease = await acquirePhysLock({ trialId: id, runDir: dir, waitMs: 3600e3 }); hb({ trial: id, i: ti, n: tasks.length });
  const udd = fs.mkdtempSync(path.join(os.tmpdir(), "dls-v5-")); let srv, ctx, cell = null, gpu = null, cpu = null, th0 = null, th1 = null; const load0 = os.loadavg();
  const cfg = { mode: t.mode || "trial", url: null, width: 1280, height: 720, trace: t.trace, cps: t.cps || CPS, dur_ms: t.dur_ms ?? 20000, cap_ms: t.cap_ms ?? 26000, obs_level: t.obs ?? 1, settle_ms: t.trace === "orbit_hold" ? 3000 : null, ablate: !!t.ablate, ablate_pages: t.ablate_pages ?? 6, ablate_pose: t.ablate_pose ?? 10000, fixed_dur: !!t.fixed_dur, nocap: t.nocap ?? true, instr: t.instr ?? true, gpu_every: t.gpu_every ?? 1, warm_ms: 1500, pin_ms: 250, expose_cam: !!arm.sidecar_json, ...(t.max_pages ? { max_pages: t.max_pages } : {}), ...S };
  try {
    srv = await startServer({ roots: { "/h/": `${E}/harness`, "/three/": `${WK}/spark-main/node_modules/three/build`, "/native/": `${E}/assets/native`, "/sidecar/": `${E}/assets/sidecar`, [`/${arm.asset_dir}/`]: `${E}/assets/${arm.asset_dir}` }, net: t.mode === "ref" ? NETS.N0 : net, moduleMap: { spark: mod }, onUpload: (u, b) => fs.writeFileSync(`${dir}/${path.basename(u.searchParams.get("name"))}`, b) });
    const base = `http://127.0.0.1:${srv.port}`; cfg.url = `${base}/${arm.asset_dir}/${S.asset}`;
    ctx = await chromium.launchPersistentContext(udd, { headless: false, channel: "chrome", viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1, args: [...NVIDIA_CHROME_ARGS, "--window-size=1300,820"], ignoreDefaultArgs: ["--enable-unsafe-swiftshader"] });
    const page = ctx.pages()[0] || (await ctx.newPage()); await page.addInitScript(`window.__cfg=${JSON.stringify(cfg)};${arm.init || ""}${(t.init || "")}`); if (t.qc) await page.addInitScript(fs.readFileSync(`${E}/harness/qc_observe.js`, "utf8"));
    if (arm.sidecar_json) await page.addInitScript(`window.__dlsSidecarUrl=${JSON.stringify(`${base}/sidecar/${t.scene}.json`)};window.__dlsPreempt=0;`);
    await page.goto(`${base}/h/page_gpu.html`); await page.bringToFront(); await page.waitForFunction(() => window.__R && window.__R.t0 != null, null, { timeout: 60e3, polling: 50 }); th0 = threadSnap(udd);
    await page.waitForFunction(() => window.__done === true, null, { timeout: t.mode === "ref" ? 1800e3 : 120e3 });
    th1 = threadSnap(udd); cpu = { ticks: 0, procs: 0, heap: await page.evaluate(() => (performance.memory ? performance.memory.usedJSHeapSize : null)) };
    for (const p of fs.readdirSync("/proc")) { if (!/^\d+$/.test(p)) continue; try { const c = fs.readFileSync(`/proc/${p}/cmdline`, "utf8"); if (!c.includes(udd)) continue; const st = fs.readFileSync(`/proc/${p}/stat`, "utf8"); const f = st.slice(st.lastIndexOf(")") + 2).split(" "); cpu.ticks += Number(f[11]) + Number(f[12]); cpu.procs += 1; } catch {} }
  } catch (e) { cell = String(e.stack || e).slice(0, 2000); }
  try { await ctx?.close(); } catch {}
  const rec = { id, arm: t.arm, scene: t.scene, trace: t.trace, net: t.net, rep: t.rep ?? null, pair: t.pair ?? null, mode: cfg.mode, module: mod, module_sha: modSha, asset_dir: arm.asset_dir, net_profile: net, cfg, lock_token: lease.token, pid: process.pid, harness_sha: Object.fromEntries(["run_gpu.mjs", "server_dyn.mjs", "page_gpu.mjs", "traces_v3.mjs", "arms_v5.json", "nets_v5.json"].map((f) => [f, sha(`${E}/harness/${f}`)])), cpu, threads: { t0: th0, end: th1, hz: 100 }, load_before: load0, load_after: os.loadavg(), error: cell, started: lease.record.acquired_at, ended: new Date().toISOString() };
  fs.writeFileSync(`${dir}/net.json`, JSON.stringify({ log: srv?.log ?? [], bytes: srv?.state?.bytes ?? srv?.bytes ?? [] })); srv?.close(); fs.rmSync(udd, { recursive: true, force: true });
  fs.writeFileSync(`${dir}/DONE.json`, JSON.stringify(rec, null, 1)); lease.release(); console.log(new Date().toISOString(), id, cell ? "ERR " + cell.slice(0, 160) : "ok");
  await new Promise((r) => setTimeout(r, t.mode === "ref" ? 500 : 1500));
}
hb({ trial: null, done: true });
