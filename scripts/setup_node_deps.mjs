// Check the pinned Node dependencies after `npm ci`.  usage: node scripts/setup_node_deps.mjs [--laptop-config]
// 1) asserts the exact Playwright and three.js versions, and the three.js build files and the vendored Spark build against
//    the hashes frozen in experiments/preregistration/PREREG_LAPTOP.json;
// 2) with --laptop-config, writes experiments/cross_platform/laptop.config.json with absolute paths into this clone.
import fs from "node:fs"; import path from "node:path"; import crypto from "node:crypto"; import { fileURLToPath } from "node:url";
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const NM = path.join(ROOT, "node_modules");
const sha = (f) => crypto.createHash("sha256").update(fs.readFileSync(f)).digest("hex");
const want = { playwright: "1.59.1", "playwright-core": "1.59.1", three: "0.180.0" }; let ok = true;
for (const [n, v] of Object.entries(want)) { const got = JSON.parse(fs.readFileSync(path.join(NM, n, "package.json"), "utf8")).version; console.log(`${got === v ? "OK  " : "FAIL"} ${n} ${got}`); ok &&= got === v; }
const F = JSON.parse(fs.readFileSync(path.join(ROOT, "experiments/preregistration/PREREG_LAPTOP.json"), "utf8")).frozen;
const threeBuild = path.join(NM, "three", "build");
for (const f of ["three.module.js", "three.core.js"]) { const got = sha(path.join(threeBuild, f)); const good = got === F[`three/${f}`]; ok &&= good; console.log(`${good ? "OK  " : "FAIL"} three/${f} ${got}`); }
const spark = path.join(ROOT, "third_party/spark/dist/spark.module.js"); const sgot = sha(spark); const sgood = sgot === F["fork/spark.frozen.module.js"]; ok &&= sgood;
console.log(`${sgood ? "OK  " : "FAIL"} third_party/spark/dist/spark.module.js ${sgot}${sgood ? "" : "  (CRLF checkout? see .gitattributes)"}`);
if (process.argv.includes("--laptop-config")) {
  const dir = path.join(ROOT, "experiments/cross_platform"); const out = path.join(dir, "laptop.config.json");
  const prev = JSON.parse(fs.readFileSync(fs.existsSync(out) ? out : path.join(dir, "laptop.config.example.json"), "utf8"));
  const C = { ...prev, playwright_package_json: path.join(ROOT, "package.json"), frozen_module: spark, three_dir: threeBuild };
  fs.writeFileSync(out, JSON.stringify(C, null, 1)); console.log("WROTE", out);
}
process.exit(ok ? 0 : 1);
