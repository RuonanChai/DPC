// run a shell command while holding the machine-wide physical executor lock (offline scoring must not overlap physical trials)
import { acquirePhysLock } from "../../../DLS_V4/AUTO_20261125/work/DLS_NEXT/lib/global_phys_lock.mjs"; import { spawnSync } from "node:child_process";
const cmd = process.argv.slice(2).join(" "); const lease = await acquirePhysLock({ trialId: "offline-scoring", runDir: process.cwd(), waitMs: 6 * 3600e3 });
const r = spawnSync("bash", ["-c", cmd], { stdio: "inherit" }); lease.release(); process.exit(r.status ?? 1);
