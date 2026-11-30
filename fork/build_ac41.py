"""Build the Anytime-Chunks fork from frozen Spark. usage: build_ac.py <version> <out>"""
import hashlib,sys,os
SRC="/home/ruonanchai/research/DLS/spark-main/dist/spark.module.js"; V,OUT=sys.argv[1],sys.argv[2]
t=open(SRC,encoding="utf-8").read(); assert hashlib.sha256(t.encode()).hexdigest()=="5e273c4ef22fea45e91b289d1afd989b25ed61efee96623c0be7f0ea32fd4515"
core=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),os.environ.get("AC_CORE","ac_core.js")),encoding="utf-8").read().replace("@@VERSION@@",V)
def rep(a,b,n=1):
    global t
    assert t.count(a)==n,(t.count(a),a[:90]); t=t.replace(a,b)
rep("class PagedSplats {\n  constructor(options) {",core+"\nclass PagedSplats {\n  constructor(options) {")
# --- header: one streaming request whose tail already carries the root chunk prefix
rep("      for (const tryBytes of [65536, 256 * 1024, 1024 * 1024]) {\n        const bytes = await fetchRange({",
"""      if (__AC.enabled && __AC.headStream) {
        const ms = await this.acHead();
        if (ms) return ms;
      }
      for (const tryBytes of [65536, 256 * 1024, 1024 * 1024]) {
        const bytes = await fetchRange({""")
rep("  chunkUrl(chunk) {\n    return this.rootUrl","""  acHead() {
    return new Promise((resolve) => {
      (async () => {
        try {
          __acWireInc(); this.acHeadActive = true;
          const want = __AC.headBytes; const resp = await __acFetch(this.rootUrl, 0, want - 1);
          if (resp.status !== 206 || !resp.body) throw new Error(`head ${resp.status}`);
          const rd = resp.body.getReader(); const acc = new Uint8Array(want); let n = 0; let meta = null; this.acHeadBuf = { acc, start: 0, n: 0, want, listeners: [] };
          for (;;) { const { done, value } = await rd.read(); if (done) break; const k = Math.min(value.length, want - n); acc.set(k === value.length ? value : value.subarray(0, k), n); n += k; this.acHeadBuf.n = n; __acStats.head_bytes = n;
            if (!meta && n >= 8) { const len = new DataView(acc.buffer).getUint32(4, true); if (n >= 8 + ((len + 7) & ~7)) { meta = decode_rad_header(acc.slice(0, 8 + ((len + 7) & ~7))); if (!meta) throw new Error("header decode"); this.acHeadMeta = meta; resolve(meta); } }
            for (const f of this.acHeadBuf.listeners) f(); }
          if (!meta) resolve(null);
        } catch (e) { __acStats.errors.push("head:" + e); resolve(null); }
        finally { __acWire -= 1; this.acHeadActive = false; if (this.acHeadBuf) { this.acHeadBuf.ended = true; for (const f of this.acHeadBuf.listeners) f(); } if (this.pager && this.pager.autoDrive) this.pager.driveFetchers(); }
      })();
    });
  }
  async fetchDecodeChunkAC(chunk) {
    const { meta, chunksStart } = await this.getRadMeta(); const pager = this.pager; if (!pager) throw new Error("PagedSplats.pager not set");
    let { offset, bytes } = meta.chunks[chunk]; offset += chunksStart; const sink = new AcSink(bytes); const cs = __acStats.chunks[chunk] = { t_req: performance.now(), t_first: null, t_last: null, t_first_commit: null, t_last_commit: null, subs: 0 };
    let hdr = null; let pos = 0; const blobs = []; let subI = 0; const chain = { p: Promise.resolve() }; let total = 0; let failed = null; let decodesDone; const allDone = new Promise((r) => { decodesDone = r; }); let committed = 0;
    const parse = () => {
      if (cs.t_first == null) cs.t_first = performance.now();
      if (!hdr) { if (sink.n < 16) return; const dv = new DataView(sink.buf.buffer); if (dv.getUint32(0, true) !== 0x31434152) throw new Error("RAC1 magic"); const ns = dv.getUint16(8, true); const tl = dv.getUint32(12, true); const need = 16 + tl + ns * 4; if (sink.n < need) return;
        const sizes = []; for (let i = 0; i < ns; i += 1) sizes.push(dv.getUint32(16 + tl + i * 4, true)); hdr = { count: dv.getUint32(4, true), ns, sub: dv.getUint16(10, true), tmpl: JSON.parse(new TextDecoder().decode(sink.buf.subarray(16, 16 + tl))), sizes }; pos = need; total = ns; cs.ns = ns; }
      while (subI < hdr.ns && sink.n >= pos + hdr.sizes[subI]) {
        const i = subI; const cnt = Math.min(hdr.sub, hdr.count - i * hdr.sub); const blob = sink.buf.subarray(pos, pos + hdr.sizes[i]); if (hdr.tmpl.eprops) blobs.push([i * hdr.sub, cnt, blob]); const radc = __acBuildRadc(hdr.tmpl, blob, cnt); pos += hdr.sizes[i]; subI += 1; __acStats.subs += 1;
        const dec = workerPool.withWorker((worker) => { const d0 = performance.now(); return worker.call("loadExtSplats", { fileBytes: radc, pathName: this.chunkUrl(chunk) }).then((r) => { __acStats.decode_ms += performance.now() - d0; return r; }); });
        chain.p = chain.p.then(() => dec).then((r) => { const ls = r.lodSplats; if (!this.splatEncoding) { this.splatEncoding = DEFAULT_SPLAT_ENCODING; this.numSh = ls.extra.sh3a && ls.extra.sh3b ? 3 : ls.extra.sh2 ? 2 : ls.extra.sh1 ? 1 : 0; }
          if (__AC.prefix === false) { (cs.hold || (cs.hold = [])).push([i, ls]); if (i === hdr.ns - 1) { const hold = cs.hold; cs.hold = null; for (const [j, l] of hold) pager.acCommit(this, chunk, j * hdr.sub, l, j === hdr.ns - 1); } } else pager.acCommit(this, chunk, i * hdr.sub, ls, i === hdr.ns - 1); if (cs.t_first_commit == null) cs.t_first_commit = performance.now(); cs.t_last_commit = performance.now(); cs.subs += 1; committed += 1; if (committed === hdr.ns) decodesDone(); })
          .catch((e) => { failed = e; __acStats.errors.push(`decode ${chunk}:${e}`); decodesDone(); });
      }
    };
    let perr = null; sink.onData = () => { try { parse(); } catch (e) { perr = e; } };
    const stream = async (s, e) => { // [s,e) relative to chunk
      const resp = await __acFetch(this.rootUrl, offset + s, offset + e - 1); if (resp.status !== 206 || !resp.body) throw new Error(`range ${resp.status}`);
      const rd = resp.body.getReader(); for (;;) { const { done, value } = await rd.read(); if (done) break; sink.push(value); if (perr) throw perr; } };
    const hb = chunk === 0 ? this.acHeadBuf : null;
    if (hb && hb.want > offset) { // chunk 0 prefix rides on the header response; only the remainder is requested
      const take = Math.min(bytes, hb.want - offset); let fed = 0; const feed = () => { const avail = Math.min(hb.n - offset, take); if (avail > fed) { sink.push(hb.acc.slice(offset + fed, offset + avail)); fed = avail; } };
      const rest = bytes - take; let restBuf = []; let restErr = null; let restOpen = false;
      const restP = rest > 0 ? (async () => { __acWireInc(); try { const resp = await __acFetch(this.rootUrl, offset + take, offset + bytes - 1); if (resp.status !== 206) throw new Error(`range ${resp.status}`); const rd = resp.body.getReader(); for (;;) { const { done, value } = await rd.read(); if (done) break; if (restOpen) sink.push(value); else restBuf.push(value); } } catch (e) { restErr = e; } finally { __acWire -= 1; } })() : Promise.resolve();
      await new Promise((res) => { const tick = () => { feed(); if (fed >= take || hb.ended) res(); }; hb.listeners.push(tick); tick(); });
      if (perr) throw perr; restOpen = fed >= take; if (restOpen) { for (const b of restBuf) sink.push(b); restBuf = []; }
      await restP; if (restErr) __acStats.errors.push("rest:" + restErr);
    }
    for (let attempt = 0; sink.n < bytes && attempt < 6; attempt += 1) {
      __acWireInc(); try { if (attempt > 0) __acStats.resumed += 1; await stream(sink.n, bytes); } catch (e) { if (perr) throw perr; __acStats.stream_errors += 1; __acStats.errors.push(`stream ${chunk}:${e}`); await new Promise((r) => setTimeout(r, 100 + 100 * attempt)); } finally { __acWire -= 1; }
    }
    if (perr) throw perr; if (sink.n < bytes) throw new Error(`AC incomplete ${chunk}`); cs.t_last = performance.now();
    if (!__AC.earlySlot) { await allDone; if (failed) throw failed; }
    if (hdr.tmpl.eprops) allDone.then(() => { const next = chunk + 1 < meta.chunks.length ? meta.chunks[chunk + 1].offset : meta.allChunkBytes; (pager.acEnhQ || (pager.acEnhQ = [])).push({ splats: this, chunk, start: offset + bytes, bytes: next - meta.chunks[chunk].offset - bytes, hdr, blobs }); pager.driveFetchers(); });
    return { acDone: true, numSplats: hdr.count };
  }
  /** Enhancement layer: fetched only when no demanded chunk is waiting; restores the bit-exact native block and recommits it. */
  async acEnhance(job) {
    const { chunk, start, bytes, hdr, blobs } = job; const pager = this.pager; const resp = await __acFetch(this.rootUrl, start, start + bytes - 1); if (resp.status !== 206) throw new Error(`enh ${resp.status}`); const u8 = new Uint8Array(await resp.arrayBuffer()); __acStats.enh_bytes = (__acStats.enh_bytes || 0) + u8.length;
    const dv = new DataView(u8.buffer); let p = blobs.length * 4; const inflate = async (z) => new Uint8Array(await new Response(new Blob([z]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).arrayBuffer());
    for (let i = 0; i < blobs.length; i += 1) {
      const el = dv.getUint32(i * 4, true); const e = u8.subarray(p, p + el); p += el; const [off, cnt, blob] = blobs[i]; const E = {}, B = {}; const rd = (src, props, out) => { const d = new DataView(src.buffer, src.byteOffset, src.byteLength); let q = props.length * 4; props.forEach((pr, k) => { const n = d.getUint32(k * 4, true); out[pr.property] = [pr, src.subarray(q, q + n)]; q += n; }); };
      rd(e, hdr.tmpl.eprops, E); rd(blob, hdr.tmpl.props, B); const c = await inflate(B.center[1]); c.set(await inflate(E.center_b0[1]), 0);
      const cols = hdr.tmpl.order.map((name) => (name === "center" ? [{ property: "center", encoding: "f32_lebytes" }, c] : E[name] || B[name])); const lens = new Uint32Array(cols.map((x) => x[1].length)); const tot = lens.reduce((a, b) => a + b, 0) + lens.length * 4; const sub = new Uint8Array(tot); sub.set(new Uint8Array(lens.buffer), 0); let o = lens.length * 4; for (const x of cols) { sub.set(x[1], o); o += x[1].length; }
      const radc = __acBuildRadc({ ...hdr.tmpl, props: cols.map((x) => x[0]) }, sub, cnt); const r = await workerPool.withWorker((worker) => worker.call("loadExtSplats", { fileBytes: radc, pathName: this.chunkUrl(chunk) }));
      const pl = pager.getSplatsChunk(this, chunk); if (!pl) return; pager.acLod(this).recommit(chunk, off, r.lodSplats.extra.lodTree, cnt); pager.newUploads.push({ page: pl.page, offset: off, numSplats: cnt, packedArray: r.lodSplats.extArrays[0], extArray: r.lodSplats.extArrays[1], extra: r.lodSplats.extra });
    }
    __acStats.enhanced = (__acStats.enhanced || 0) + 1;
  }
  chunkUrl(chunk) {
    return this.rootUrl""")
rep("  async fetchDecodeChunk(chunk) {\n    var _a2, _b2, _c, _d, _e, _f, _g, _h;","  async fetchDecodeChunk(chunk) {\n    if (__AC.enabled) return this.fetchDecodeChunkAC(chunk);\n    var _a2, _b2, _c, _d, _e, _f, _g, _h;")
# --- pager
rep("  processFetched() {\n    const now = performance.now();\n    while (true) {\n      const fetched = this.fetched.shift();\n      if (!fetched) {\n        break;\n      }\n      const { splats, chunk, data } = fetched;",
"""  acLod(splats) { if (!this.acLods) this.acLods = new Map(); let l = this.acLods.get(splats); if (!l) this.acLods.set(splats, (l = new AcLod(this, splats))); return l; }
  acCommit(splats, chunk, off, ls, isLast) {
    let pl = this.getSplatsChunk(splats, chunk);
    if (!pl) { let page = this.allocatePage(); if (page === void 0) page = this.allocateFreeable(); if (page === void 0) throw new Error("AC: no page"); this.insertSplatsChunkPage(splats, chunk, page, performance.now()); pl = this.getSplatsChunk(splats, chunk); }
    const lod = this.acLod(splats); __acStats.commits += 1; if (__acStats.first_commit_ms == null) __acStats.first_commit_ms = performance.now();
    lod.commit(chunk, pl.page, off, ls.extra.lodTree, ls.numSplats, isLast);
    this.newUploads.push({ page: pl.page, offset: off, numSplats: ls.numSplats, packedArray: ls.extArrays[0], extArray: ls.extArrays[1], extra: ls.extra });
  }
  processFetched() {
    const now = performance.now();
    while (true) {
      const fetched = this.fetched.shift();
      if (!fetched) {
        break;
      }
      const { splats, chunk, data } = fetched;
      if (data.acDone) { (this.acPendingSet || (this.acPendingSet = new Set())).add(chunk); continue; }""")
rep("  consumeLodTreeUpdates() {\n    const updates = this.lodTreeUpdates;","""  consumeLodTreeUpdates() {
    // display-ack clocked commits: batch arrived blocks until the previous batch has reached the display (and at least flushMs passed)
    if (this.acLods) {
      const n = performance.now();
      const fast = this.acT0 === void 0 || n - this.acT0 < (__AC.fastMs ?? 600);
      const ok = fast || n - (this.acLastFlush ?? 0) >= (__AC.flushMs ?? 200) && (!this.acGate || this.acGate() || n - (this.acLastFlush ?? 0) >= 600);
      if (!ok) return [];
      let any = false; for (const l of this.acLods.values()) if (l.dirty.size) any = true;
      if (any) { if (this.acT0 === void 0) this.acT0 = n; this.acLastFlush = n; __acStats.flushes = (__acStats.flushes || 0) + 1; }
      for (const l of this.acLods.values()) l.flush();
    }
    const updates = this.lodTreeUpdates;""")
rep("      if (this.pager) {\n        const updates = this.pager.consumeLodTreeUpdates();","      if (this.pager) {\n        this.pager.acGate = () => this.display.mappingVersion === this.current.mappingVersion && viewPos.distanceTo(this.sortedCenter) < 0.35;\n        const updates = this.pager.consumeLodTreeUpdates();")
rep('        await worker.call("updateLodTrees", { ranges: lodUpdates });\n        this.lodDirty = true;','        const __up = worker.call("updateLodTrees", { ranges: lodUpdates });\n        if (!__AC.enabled || __AC.pipeline === false) await __up; else __up.catch((e) => __acStats.errors.push(`upd:${e}`));\n        this.lodDirty = true;')
rep("      const { page, numSplats, packedArray, extArray, extra } = upload;\n      this.uploadPage(page, packedArray, extra, extArray);","      const { page, numSplats, packedArray, extArray, extra, offset } = upload;\n      this.uploadPage(page, packedArray, extra, extArray, offset ?? 0);")
rep("  uploadPage(page, packedArray, extra, extArray) {\n    const pageBase = page * this.pageSplats;","  uploadPage(page, packedArray, extra, extArray, __off = 0) {\n    const pageBase = page * this.pageSplats + __off;")
rep("    this.removeSplatsChunkPage(splats, chunk, page);\n    this.lodTreeUpdates.push({","    this.removeSplatsChunkPage(splats, chunk, page);\n    if (this.acLods) this.acLod(splats).evict(chunk);\n    this.lodTreeUpdates.push({")
# slot accounting: the streaming header occupies one of the wire slots; chunks being decoded after the last byte are not refetched
rep("      if (numPages < this.maxPages && this.fetchers.length < this.numFetchers) {\n        numPages += 1;","      if (__AC.enabled && this.acPendingSet && this.acPendingSet.has(chunk)) { numPages += 1; continue; }\n      if (numPages < this.maxPages && this.fetchers.length + (__AC.enabled ? (splats.acHeadActive ? 1 : 0) + (this.acEnhBusy ? 1 : 0) : 0) < this.numFetchers) {\n        numPages += 1;")
# --- renderer: offset-aware LoD updates
rep("        for (const { splats, page, chunk, numSplats, lodTree } of updates) {\n          const record","        for (const { splats, page, chunk, numSplats, lodTree, offset } of updates) {\n          const record")
rep("              pageBase: page * this.pager.pageSplats,\n              chunkBase: chunk * this.pager.pageSplats,","              pageBase: page * this.pager.pageSplats + (offset ?? 0),\n              chunkBase: chunk * this.pager.pageSplats + (offset ?? 0),")
rep("    this.freeablePages = Array.from(extraPages).map(({ page }) => page);\n  }","""    this.freeablePages = Array.from(extraPages).map(({ page }) => page);
    if (__AC.enabled && __AC.enh !== false && this.acEnhQ && this.acEnhQ.length && !this.acEnhBusy && this.fetchers.length < this.numFetchers) {
      const waiting = this.fetchPriority.some(({ splats, chunk }) => this.demandStillWaiting(splats, chunk));
      if (!waiting && this.fetchers.length === 0) { const job = this.acEnhQ.shift(); this.acEnhBusy = true; __acWireInc(); job.splats.acEnhance(job).catch((e) => __acStats.errors.push(`enh:${e}`)).finally(() => { __acWire -= 1; this.acEnhBusy = false; this.driveFetchers(); }); }
    }
  }""")
# --- RTT-shadow warm-up: start decode workers while the header request is in flight (no network, no scene information)
rep("    if (this.fileType === SplatFileType.RAD) {\n      this.radMetaPromise = this.getRadMeta();","    if (__AC.enabled && __AC.warm !== false) {\n      for (let i = 0; i < 4; i += 1) workerPool.withWorker(() => new Promise((r) => setTimeout(r, 0)));\n    }\n    if (this.fileType === SplatFileType.RAD) {\n      this.radMetaPromise = this.getRadMeta();")
rep("        this.pagerId = lodId;","        this.pagerId = lodId;\n        if (__AC.enabled && __AC.warm !== false) { try { for (const tx of [this.pager.packedTexture.value, this.pager.extTexture.value]) if (tx) this.renderer.initTexture(tx); } catch (e) { __acStats.errors.push(`warm:${e}`); } }")
open(OUT,"w",encoding="utf-8").write(t); print(OUT,hashlib.sha256(t.encode()).hexdigest())
