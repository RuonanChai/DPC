// Read-only environment check for the laptop campaign. usage: node harness/verify_setup.mjs
import fs from "node:fs"; import path from "node:path"; import crypto from "node:crypto"; import { createRequire } from "node:module"; import { fileURLToPath } from "node:url";
const E = path.resolve(path.dirname(fileURLToPath(import.meta.url)), ".."); const out = { ok: true, checks: [] };
const add = (name, ok, info) => { out.checks.push({ name, ok, info }); if (!ok) out.ok = false; };
const shaFile = (f) => new Promise((res, rej) => { const h = crypto.createHash("sha256"); fs.createReadStream(f).on("data", (d) => h.update(d)).on("end", () => res(h.digest("hex"))).on("error", rej); });
let C; try { C = JSON.parse(fs.readFileSync(path.join(E, "laptop.config.json"), "utf8")); add("config", true, C); } catch (e) { add("config", false, "copy laptop.config.example.json to laptop.config.json and edit paths: " + e); }
add("node", Number(process.versions.node.split(".")[0]) >= 18, process.version);
const P = JSON.parse(fs.readFileSync(path.join(E, "prereg", "PREREG_LAPTOP.json"), "utf8"));
const loc = (f) => f === "fork/spark.frozen.module.js" ? C.frozen_module : f.startsWith("three/") ? path.join(C.three_dir, f.slice(6)) : path.join(E, f);
for (const f of ["fork/spark.frozen.module.js", "fork/spark.dls-v5-ac41.module.js", "fork/spark.od-opt.module.js", "harness/run_laptop.mjs", "harness/page_v4.mjs", "harness/server_dyn.mjs", "three/three.module.js", "three/three.core.js"]) { let got = null; try { got = await shaFile(loc(f)); } catch {} add("sha " + f, got === P.frozen[f], loc(f)); }
if (C) {
  for (const [k, want] of Object.entries(P.frozen.assets_sha256)) { const [kind, name] = k.split("/"); const f = path.join(kind === "native" ? C.assets_native : C.assets_rac4, name); try { const got = await shaFile(f); add("asset " + k, got === want, f); } catch (e) { add("asset " + k, false, "missing " + f); } }
  try { const require = createRequire(C.playwright_package_json); const { chromium } = require("playwright"); add("playwright", true, require("playwright/package.json").version);
    const b = await chromium.launch({ channel: "chrome", headless: false, args: ["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"] }); const pg = await b.newPage();
    const r = await pg.evaluate(() => { const g = document.createElement("canvas").getContext("webgl2"); const d = g && g.getExtension("WEBGL_debug_renderer_info"); return { ua: navigator.userAgent, gpu: d ? g.getParameter(d.UNMASKED_RENDERER_WEBGL) : null }; });
    await b.close(); add("chrome+webgl2", !!(r.gpu && r.gpu.includes("NVIDIA")), r);
  } catch (e) { add("playwright/chrome", false, String(e).slice(0, 300)); }
}
fs.writeFileSync(path.join(E, "SETUP_CHECK.json"), JSON.stringify(out, null, 1)); console.log(JSON.stringify(out, null, 1)); process.exit(out.ok ? 0 : 1);
