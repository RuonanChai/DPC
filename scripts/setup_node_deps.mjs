// Post-install check for the pinned harness dependencies. usage: npm ci && node scripts/setup_node_deps.mjs [--laptop-config]
// 1) asserts exact versions and the three.js build hashes frozen in prereg/PREREG_LAPTOP.json
// 2) links external/work/spark-main/node_modules -> <repo>/node_modules (the path run_v6/run_v7 serve /three/ from)
// 3) optionally writes portable/laptop.config.json with absolute paths into this checkout
import fs from "node:fs"; import path from "node:path"; import crypto from "node:crypto"; import { fileURLToPath } from "node:url";
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const NM = path.join(ROOT, "node_modules");
const sha = (f) => crypto.createHash("sha256").update(fs.readFileSync(f)).digest("hex");
const want = { playwright: "1.59.1", "playwright-core": "1.59.1", three: "0.180.0" }; let ok = true;
for (const [n, v] of Object.entries(want)) { const got = JSON.parse(fs.readFileSync(path.join(NM, n, "package.json"), "utf8")).version; console.log(`${got === v ? "OK  " : "FAIL"} ${n} ${got}`); ok &&= got === v; }
const F = JSON.parse(fs.readFileSync(path.join(ROOT, "prereg/PREREG_LAPTOP.json"), "utf8")).frozen;
const threeBuild = path.join(NM, "three", "build");
for (const f of ["three.module.js", "three.core.js"]) { const got = sha(path.join(threeBuild, f)); const good = got === F[`three/${f}`]; ok &&= good; console.log(`${good ? "OK  " : "FAIL"} three/${f} ${got}`); }
const spark = path.join(ROOT, "vendor/spark/dist/spark.module.js"); const sgot = sha(spark); const sgood = sgot === F["fork/spark.frozen.module.js"]; ok &&= sgood;
console.log(`${sgood ? "OK  " : "FAIL"} vendor spark.module.js ${sgot}${sgood ? "" : "  (CRLF checkout? see .gitattributes)"}`);
const link = path.join(ROOT, "external/work/spark-main/node_modules"); const target = path.join(ROOT, "node_modules");
let st = null; try { st = fs.lstatSync(link); } catch {}
if (!st) { fs.mkdirSync(path.dirname(link), { recursive: true }); fs.symlinkSync(process.platform === "win32" ? target : path.relative(path.dirname(link), target), link, process.platform === "win32" ? "junction" : "dir"); console.log("LINK", link, "->", target); }
else if (!st.isSymbolicLink()) { console.log("FAIL", link, "exists and is not a link"); ok = false; }
if (process.argv.includes("--laptop-config")) {
  const out = path.join(ROOT, "portable/laptop.config.json"); const prev = fs.existsSync(out) ? JSON.parse(fs.readFileSync(out, "utf8")) : JSON.parse(fs.readFileSync(path.join(ROOT, "portable/laptop.config.example.json"), "utf8"));
  const C = { ...prev, playwright_package_json: path.join(ROOT, "package.json"), frozen_module: spark, three_dir: threeBuild };
  fs.writeFileSync(out, JSON.stringify(C, null, 1)); console.log("WROTE", out);
}
process.exit(ok ? 0 : 1);
