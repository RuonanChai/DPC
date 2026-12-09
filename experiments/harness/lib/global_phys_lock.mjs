/**
 * Machine-wide physical executor lock. One Chrome/GPU run at a time.
 *
 * Lock file: /home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/work/PHYSICAL_EXECUTOR.lock, created with O_EXCL ("wx").
 * Record: pid, process start time, argv, trial_id, run_dir, user_data_dir, token.
 * A lock is reclaimed only when its owner pid is gone or the pid was reused
 * (start time differs). A reclaimed record is renamed, never deleted.
 * Release only removes a file whose token matches.
 * A child process may run under its parent's lock by inheriting DLS_PHYS_LOCK_TOKEN.
 */
import crypto from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";

export const LOCK_PATH = "/home/ruonanchai/research/DLS/PHYSICAL_EXECUTOR.lock";
const LOCK_LOG = "/home/ruonanchai/research/DLS/DLS_V4/AUTO_20261125/logs/PHYSICAL_EXECUTOR.log";
const SELF_START_ISO = new Date(Date.now() - process.uptime() * 1000).toISOString();

function log(line) {
  try {
    fs.appendFileSync(LOCK_LOG, `${new Date().toISOString()} pid=${process.pid} ${line}\n`);
  } catch { /* log is best effort */ }
}

function readLock() {
  try {
    return JSON.parse(fs.readFileSync(LOCK_PATH, "utf8"));
  } catch (error) {
    if (error.code === "ENOENT") return null;
    return { unreadable: true, error: String(error.message || error) };
  }
}

function pidAlive(pid) {
  if (!Number.isInteger(pid) || pid <= 0) return false;
  try {
    process.kill(pid, 0);
    return true;
  } catch (error) {
    return error.code === "EPERM";
  }
}

function pidStartIso(pid) {
  try { // Linux: /proc/<pid>/stat field 22 (clock ticks since boot)
    const st = fs.readFileSync(`/proc/${pid}/stat`, "utf8");
    const ticks = Number(st.slice(st.lastIndexOf(")") + 2).split(" ")[19]);
    const btime = Number(/btime (\d+)/.exec(fs.readFileSync("/proc/stat", "utf8"))[1]);
    return new Date((btime + ticks / 100) * 1000).toISOString();
  } catch { return null; }
}

/** Owner identity: alive pid whose start time matches the record (pid reuse guard). */
export function ownerAlive(record) {
  if (!record || record.unreadable) return false;
  if (!pidAlive(record.pid)) return false;
  if (record.pid === process.pid) return record.process_start_iso === SELF_START_ISO;
  const started = pidStartIso(record.pid);
  if (!started || !record.process_start_iso) return true;
  return Math.abs(Date.parse(started) - Date.parse(record.process_start_iso)) < 3000;
}

/** Kill only residue that the stale record names: Chrome on its profile dir, monitor on its run dir. */
function cleanupResidue(record) {
  const killed = [];
  const needles = [record.user_data_dir, record.run_dir].filter(Boolean).map((x) => path.resolve(x));
  if (!needles.length) return killed;
  let out = "";
  try { out = execFileSync("ps", ["-eo", "pid=,args="], { encoding: "utf8", maxBuffer: 64 * 1024 * 1024 }); } catch { return killed; }
  for (const line of out.split("\n")) {
    const m = /^\s*(\d+)\s+(.*)$/.exec(line);
    if (!m || !/chrome/.test(m[2]) || !needles.some((n) => m[2].includes(n))) continue;
    try { process.kill(Number(m[1])); killed.push({ pid: Number(m[1]), name: "chrome" }); } catch { /* gone */ }
  }
  return killed;
}

function reclaimStale(record) {
  const stalePath = `${LOCK_PATH}.stale-${Date.now()}`;
  try {
    fs.renameSync(LOCK_PATH, stalePath);
  } catch (error) {
    if (error.code === "ENOENT") return;
    throw error;
  }
  const killed = record && !record.unreadable ? cleanupResidue(record) : [];
  log(`reclaim stale lock owner=${record && record.pid} trial=${record && record.trial_id} moved=${stalePath} killed=${JSON.stringify(killed)}`);
}

/**
 * Returns a lease, or throws PHYS_LOCK_BUSY after waitMs.
 * The caller must call lease.release() in a finally block.
 */
export async function acquirePhysLock({ trialId, runDir = null, userDataDir = null, runner = process.argv[1] || null, waitMs = 0 } = {}) {
  const token = crypto.randomBytes(12).toString("hex");
  const record = {
    pid: process.pid,
    ppid: process.ppid,
    process_start_iso: SELF_START_ISO,
    image: path.basename(process.execPath),
    argv: process.argv.slice(1),
    runner,
    trial_id: trialId || null,
    run_dir: runDir,
    user_data_dir: userDataDir,
    host: os.hostname(),
    acquired_at: new Date().toISOString(),
    token,
  };
  const deadline = Date.now() + waitMs;
  for (;;) {
    try {
      const fd = fs.openSync(LOCK_PATH, "wx");
      fs.writeSync(fd, `${JSON.stringify(record, null, 2)}\n`);
      fs.closeSync(fd);
      log(`acquire trial=${trialId} token=${token}`);
      let released = false;
      return {
        token,
        record,
        update(patch) {
          const cur = readLock();
          if (!cur || cur.token !== token) throw new Error("PHYS_LOCK_LOST");
          const next = { ...cur, ...patch, updated_at: new Date().toISOString() };
          const tmp = `${LOCK_PATH}.${process.pid}.tmp`;
          fs.writeFileSync(tmp, `${JSON.stringify(next, null, 2)}\n`);
          fs.renameSync(tmp, LOCK_PATH);
        },
        release() {
          if (released) return;
          released = true;
          const cur = readLock();
          if (cur && cur.token === token) {
            fs.rmSync(LOCK_PATH, { force: true });
            log(`release trial=${trialId} token=${token}`);
          } else {
            log(`release skipped, token mismatch trial=${trialId}`);
          }
        },
      };
    } catch (error) {
      if (error.code !== "EEXIST") throw error;
    }
    const cur = readLock();
    if (cur === null) continue;
    if (!ownerAlive(cur)) {
      reclaimStale(cur);
      continue;
    }
    if (Date.now() >= deadline) {
      const err = new Error(`PHYS_LOCK_BUSY owner pid=${cur.pid} trial=${cur.trial_id} since=${cur.acquired_at}`);
      err.code = "PHYS_LOCK_BUSY";
      err.owner = cur;
      throw err;
    }
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
}

/** True when the lock exists, its owner is alive, and its token is ours (own lease or inherited env token). */
export function callerHoldsLock(token = process.env.DLS_PHYS_LOCK_TOKEN) {
  const cur = readLock();
  if (!cur || cur.unreadable || !token || cur.token !== token) return false;
  return ownerAlive(cur);
}

export function lockStatus() {
  const cur = readLock();
  return { lock_path: LOCK_PATH, record: cur, owner_alive: cur ? ownerAlive(cur) : false };
}
