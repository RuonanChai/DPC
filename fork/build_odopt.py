"""APPROVED 2026-11-27 (GOAL.md; audit H draft, unchanged code): build "Spark-Optimized OD" (od-opt) from FROZEN Spark.
usage: python3 -I build_odopt.DRAFT.py <out.module.js>

Precedent: fork/spark.od-nostore.module.js (= frozen 5e273c4e + 2 lines: no-store in fetchRange).
od-opt = frozen Spark + the three format-independent "easy fixes" ONLY:
  (1) no-store on every Range request (the od-nostore line, plus the new requests below);
  (2) one-RTT start: one streamed Range request [0, headBytes) carries the RAD header AND the first headBytes-header
      bytes of root chunk 0; the header is decoded as soon as it is complete; chunk 0 reuses those bytes and requests
      only its remainder (same scheme and same 1 MiB default as AC4.1 acHead, copied from fork/build_ac41.py);
      the head request occupies one of the 3 fetch slots (same slot rule as AC4.1, without the enhancement term);
  (3) decoder-worker / texture warm-up (the two AC4.1 warm hunks, verbatim).
NOT included: prefix commit, RAC1 sub-block parsing, AcLod masks, display-clocked pacing, early slot release,
non-awaited LoD update pipeline, enhancement layer. Chunk 0 is decoded by the UNCHANGED native whole-chunk path.
Every anchor is asserted to occur exactly once (verified offline against 5e273c4e)."""
import hashlib, sys
SRC = "/home/ruonanchai/research/DLS/spark-main/dist/spark.module.js"; OUT = sys.argv[1]
t = open(SRC, encoding="utf-8").read()
assert hashlib.sha256(t.encode()).hexdigest() == "5e273c4ef22fea45e91b289d1afd989b25ed61efee96623c0be7f0ea32fd4515"
def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a[:90]); t = t.replace(a, b)
CORE = r'''// ==== od-opt: frozen Spark + {one-RTT head, no-store, warm-up}; no prefix commit, native RAD only ====
const __OPT = (typeof window !== "undefined" && (window.__optCfg = Object.assign({ headStream: true, noStore: true, warm: true, headBytes: 1048576 }, window.__optCfg || {}))) || {};
const __optStats = { version: "od-opt-1", head_bytes: 0, head_reqs: 0, rest_bytes: 0, gap_bytes: 0, errors: [] };
if (typeof window !== "undefined") { window.__optStats = __optStats; window.__dlsForkVersion = "od-opt-1"; }
function __optFetch(url, start, endInclusive) {
  const req = new Request(url, { credentials: "same-origin", cache: __OPT.noStore ? "no-store" : "default" });
  req.headers.set("Range", `bytes=${start}-${endInclusive}`);
  return fetch(req);
}
'''
rep("class PagedSplats {\n  constructor(options) {", CORE + "class PagedSplats {\n  constructor(options) {")
# (1) no-store in the native fetchRange (identical to fork/spark.od-nostore.module.js)
rep('    console.log("[SPARK DEBUG] Range header NOT SET - offset or bytes undefined");\n  }\n  const response = await fetch(request);',
    '    console.log("[SPARK DEBUG] Range header NOT SET - offset or bytes undefined");\n  }\n  const response = await fetch(request, { cache: __OPT.noStore ? "no-store" : "default" });')
# (2a) one streamed header request (fallback: the frozen probe loop)
rep("      for (const tryBytes of [65536, 256 * 1024, 1024 * 1024]) {\n        const bytes = await fetchRange({",
"""      if (__OPT.headStream) {
        const ms = await this.optHead();
        if (ms) return ms;
      }
      for (const tryBytes of [65536, 256 * 1024, 1024 * 1024]) {
        const bytes = await fetchRange({""")
# (2b) optHead = AC4.1 acHead (fork/build_ac41.py) with renamed state; optChunk0 = chunk-0 reuse, whole-chunk bytes out
rep("  chunkUrl(chunk) {\n    return this.rootUrl", """  optHead() {
    return new Promise((resolve) => {
      (async () => {
        try {
          this.optHeadActive = true; __optStats.head_reqs += 1;
          const want = __OPT.headBytes; const resp = await __optFetch(this.rootUrl, 0, want - 1);
          if (resp.status !== 206 || !resp.body) throw new Error(`head ${resp.status}`);
          const rd = resp.body.getReader(); const acc = new Uint8Array(want); let n = 0; let meta = null; this.optHeadBuf = { acc, n: 0, want, listeners: [], ended: false };
          for (;;) { const { done, value } = await rd.read(); if (done) break; const k = Math.min(value.length, want - n); acc.set(k === value.length ? value : value.subarray(0, k), n); n += k; this.optHeadBuf.n = n; __optStats.head_bytes = n;
            if (!meta && n >= 8) { const len = new DataView(acc.buffer).getUint32(4, true); if (n >= 8 + ((len + 7) & ~7)) { meta = decode_rad_header(acc.slice(0, 8 + ((len + 7) & ~7))); if (!meta) throw new Error("header decode"); resolve(meta); } }
            for (const f of this.optHeadBuf.listeners) f(); }
          if (!meta) resolve(null);
        } catch (e) { __optStats.errors.push("head:" + e); resolve(null); }
        finally { this.optHeadActive = false; if (this.optHeadBuf) { this.optHeadBuf.ended = true; for (const f of this.optHeadBuf.listeners) f(); } if (this.pager && this.pager.autoDrive) this.pager.driveFetchers(); }
      })();
    });
  }
  async optChunk0(offset, bytes) { // offset is absolute (chunksStart already added); returns the complete native chunk bytes
    const hb = this.optHeadBuf; const take = Math.min(bytes, hb.want - offset); const out = new Uint8Array(bytes);
    const range = async (s, e) => { const resp = await __optFetch(this.rootUrl, s, e - 1); if (resp.status !== 206) throw new Error(`range ${resp.status}`); const u8 = new Uint8Array(await resp.arrayBuffer()); if (u8.length !== e - s) throw new Error(`range length ${u8.length}`); return u8; };
    const restP = bytes > take ? range(offset + take, offset + bytes).then((u8) => { out.set(u8, take); __optStats.rest_bytes += u8.length; }) : Promise.resolve();
    await new Promise((res) => { const tick = () => { if (hb.n >= offset + take || hb.ended) res(); }; hb.listeners.push(tick); tick(); });
    const have = Math.max(0, Math.min(take, hb.n - offset)); out.set(hb.acc.subarray(offset, offset + have), 0);
    if (have < take) { const g = await range(offset + have, offset + take); out.set(g, have); __optStats.gap_bytes += g.length; __optStats.errors.push(`head short ${have}/${take}`); }
    await restP; return out;
  }
  chunkUrl(chunk) {
    return this.rootUrl""")
# (2c) chunk 0 of a single-file RAD: reuse the head bytes, then the UNCHANGED native whole-chunk decode
rep("          } else {\n            decodeBytes = await fetchRange({\n              url: this.rootUrl,\n              requestHeader: this.requestHeader,\n              withCredentials: this.withCredentials,\n              offset,\n              bytes\n            });\n          }",
    "          } else if (chunk === 0 && this.optHeadBuf && this.optHeadBuf.want > offset) {\n            decodeBytes = await this.optChunk0(offset, bytes);\n          } else {\n            decodeBytes = await fetchRange({\n              url: this.rootUrl,\n              requestHeader: this.requestHeader,\n              withCredentials: this.withCredentials,\n              offset,\n              bytes\n            });\n          }")
# (2d) slot accounting: the streaming head occupies one of numFetchers (AC4.1 rule without the enhancement term)
rep("      if (numPages < this.maxPages && this.fetchers.length < this.numFetchers) {\n        numPages += 1;",
    "      if (numPages < this.maxPages && this.fetchers.length + (splats.optHeadActive ? 1 : 0) < this.numFetchers) {\n        numPages += 1;")
# (3) warm-up: verbatim AC4.1 hunks (worker pool pre-spawn during the header RTT; GPU texture init)
rep("    if (this.fileType === SplatFileType.RAD) {\n      this.radMetaPromise = this.getRadMeta();",
    "    if (__OPT.warm !== false) {\n      for (let i = 0; i < 4; i += 1) workerPool.withWorker(() => new Promise((r) => setTimeout(r, 0)));\n    }\n    if (this.fileType === SplatFileType.RAD) {\n      this.radMetaPromise = this.getRadMeta();")
rep("        this.pagerId = lodId;",
    "        this.pagerId = lodId;\n        if (__OPT.warm !== false) { try { for (const tx of [this.pager.packedTexture.value, this.pager.extTexture.value]) if (tx) this.renderer.initTexture(tx); } catch (e) { __optStats.errors.push(`warm:${e}`); } }")
open(OUT, "w", encoding="utf-8").write(t); print(OUT, hashlib.sha256(t.encode()).hexdigest())
