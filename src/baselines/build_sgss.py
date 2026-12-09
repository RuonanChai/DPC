"""SGSS-style adapted arm v2 DEPENDENCY-CLOSED (Zhu et al., MMSys'25, eq. 9-10): waiting demanded chunks are reordered by P=log10(rho*V/(z+eps)).
rho = splats / AABB volume (asset only), V = fraction of the viewport covered by the projected AABB, z = view depth of the AABB centre, current camera only.
NOT reproduced: cuboid re-partitioning, within-cuboid importance sorting, HTTP/2-3 priorities, abort/resume. No prefetch, no extra request. usage: build_sgss.py native|rac4 version out"""
import hashlib,sys,subprocess,os
kind,V,OUT=sys.argv[1:4]
if kind=='native':
    t=open("/home/ruonanchai/research/DLS/spark-main/dist/spark.module.js",encoding="utf-8").read(); assert hashlib.sha256(t.encode()).hexdigest()=="5e273c4ef22fea45e91b289d1afd989b25ed61efee96623c0be7f0ea32fd4515"
else:
    tmp=OUT+'.tmp'; subprocess.run(['python3','build_ac41.py',V,tmp],check=True,env={**os.environ,'AC_CORE':'ac4_core.js'},capture_output=True); t=open(tmp,encoding='utf-8').read(); os.remove(tmp)
def rep(a,b):
    global t
    assert t.count(a)==1,(t.count(a),a[:80]); t=t.replace(a,b)
rep("    for (let priorityIndex = 0; priorityIndex < this.fetchPriority.length; priorityIndex += 1) {","""    if (window.__chunkBounds && window.__slDiagCam && window.__world) {
      const st = window.__sgssStats || (window.__sgssStats = { calls: 0, reorders: 0, head_changes: 0, scored: 0, invisible: 0, ms: 0 }); const t0s = performance.now(); st.calls += 1;
      const idx = []; this.fetchPriority.forEach((it, i) => { if (!it.sdlLookahead && it.chunk !== 0 && this.demandStillWaiting(it.splats, it.chunk)) idx.push(i); });
      if (idx.length > 1) {
        const cam = window.__slDiagCam; cam.updateMatrixWorld(); const M = cam.matrixWorldInverse.clone().multiply(window.__world.matrixWorld).elements; const tv = Math.tan(cam.fov * Math.PI / 360), th = tv * cam.aspect;
        const score = (c) => { const b = window.__chunkBounds[c]; if (!b) return -99; let x0 = 1, x1 = -1, y0 = 1, y1 = -1, any = false; const near = 0.01;
          for (let k = 0; k < 8; k += 1) { const X = k & 1 ? b[3] : b[0], Y = k & 2 ? b[4] : b[1], Z = k & 4 ? b[5] : b[2]; const vx = M[0] * X + M[4] * Y + M[8] * Z + M[12], vy = M[1] * X + M[5] * Y + M[9] * Z + M[13], d = -(M[2] * X + M[6] * Y + M[10] * Z + M[14]);
            if (d > near) any = true; const dd = Math.max(d, near); const nx = vx / (dd * th), ny = vy / (dd * tv); x0 = Math.min(x0, nx); x1 = Math.max(x1, nx); y0 = Math.min(y0, ny); y1 = Math.max(y1, ny); }
          if (!any) return -99; const w = Math.max(0, Math.min(1, x1) - Math.max(-1, x0)), h = Math.max(0, Math.min(1, y1) - Math.max(-1, y0)); const V = w * h / 4; if (V <= 0) return -99;
          const cx = (b[0] + b[3]) / 2, cy = (b[1] + b[4]) / 2, cz = (b[2] + b[5]) / 2; const z = Math.max(0, -(M[2] * cx + M[6] * cy + M[10] * cz + M[14])); return Math.log10(b[6] * V / (z + 1e-3)); };
        const par = window.__chunkParents; const ready = (it) => !par || !par[it.chunk] || par[it.chunk].every((p) => this.getSplatsChunk(it.splats, p) || (window.__sgssResidentOnly ? false : (this.getSplatsChunk(it.splats, p) || this.fetched.some(({ splats: s, chunk: c }) => s === it.splats && c === p) || this.fetchers.some(({ splats: s, chunk: c }) => s === it.splats && c === p)))); const items = idx.map((i, k) => { const it = this.fetchPriority[i]; return { it, k, s: ready(it) ? score(it.chunk) : -50 - k * 1e-6 }; }); st.scored += items.length; st.invisible += items.filter((x) => x.s === -99).length; st.gated = (st.gated || 0) + items.filter((x) => x.s > -60 && x.s <= -50).length;
        const head = items[0].it; items.sort((a, b2) => b2.s - a.s || a.k - b2.k); let moved = false; idx.forEach((i, k) => { if (this.fetchPriority[i] !== items[k].it) { moved = true; this.fetchPriority[i] = items[k].it; } });
        if (moved) st.reorders += 1; if (items[0].it !== head) st.head_changes += 1;
      }
      st.ms += performance.now() - t0s;
      sdlStats.sgss = st;
    }
    for (let priorityIndex = 0; priorityIndex < this.fetchPriority.length; priorityIndex += 1) {""")
if kind=='native': rep("const wasmInitialized = __wbg_init();","const wasmInitialized = __wbg_init();\nif (typeof window !== 'undefined') window.__dlsForkVersion = '"+V+"';")
open(OUT,'w',encoding='utf-8').write(t); print(OUT,hashlib.sha256(t.encode()).hexdigest())
