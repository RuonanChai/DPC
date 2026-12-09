// ==== DLS-V5 Anytime Chunks (AC): prefix-decodable delivery with LoD-consistent partial residency (isolated fork) ====
// No camera future, demand trace, reference or quality information is used. Wire concurrency stays <= numFetchers.
const __AC = (typeof window !== "undefined" && (window.__acCfg = Object.assign({ enabled: true, noStore: true, headStream: true, earlySlot: true, headBytes: 1048576 }, window.__acCfg || {}))) || {};
const __acStats = { version: "@@VERSION@@", commits: 0, subs: 0, mask_updates: 0, mask_ranges: 0, resumed: 0, stream_errors: 0, dup_bytes: 0, head_bytes: 0, first_commit_ms: null, decode_ms: 0, mask_ms: 0, partial_at: [], chunks: {}, max_wire: 0, errors: [] };
if (typeof window !== "undefined") { window.__acStats = __acStats; window.__dlsForkVersion = "@@VERSION@@"; }
let __acWire = 0; const __acWireInc = () => { __acWire += 1; if (__acWire > __acStats.max_wire) __acStats.max_wire = __acWire; };
function __acFetch(url, start, endInclusive) {
  const req = new Request(url, { credentials: "same-origin", cache: __AC.noStore ? "no-store" : "default" });
  req.headers.set("Range", `bytes=${start}-${endInclusive}`);
  return fetch(req);
}
/** Append-only byte sink: fed by one or more consecutive responses, parsed as soon as bytes arrive. */
class AcSink {
  constructor(total) { this.buf = new Uint8Array(total); this.n = 0; this.total = total; this.onData = null; }
  push(u8) { const k = Math.min(u8.length, this.total - this.n); this.buf.set(k === u8.length ? u8 : u8.subarray(0, k), this.n); this.n += k; if (k && this.onData) this.onData(); return k; }
}
/** Turn one RAC1 prefix block into a stand-alone RADC chunk for the unmodified wasm decoder. */
function __acBuildRadc(tmpl, sub, count) {
  const nc = tmpl.props.length; const dv = new DataView(sub.buffer, sub.byteOffset, sub.byteLength); let q = nc * 4; let off = 0; const props = []; const cols = [];
  for (let i = 0; i < nc; i += 1) { const len = dv.getUint32(i * 4, true); props.push({ offset: off, bytes: len, ...tmpl.props[i] }); cols.push([q, len, off]); q += len; off += (len + 7) & ~7; }
  const meta = new TextEncoder().encode(JSON.stringify({ version: 1, base: 0, count, payloadBytes: off, maxSh: tmpl.maxSh, lodTree: true, splatEncoding: tmpl.splatEncoding, properties: props }));
  const ml = (meta.length + 7) & ~7; const out = new Uint8Array(8 + ml + 8 + off); const o = new DataView(out.buffer);
  o.setUint32(0, 0x43444152, true); o.setUint32(4, meta.length, true); out.set(meta, 8); o.setUint32(8 + ml, off, true); o.setUint32(12 + ml, 0, true);
  const p0 = 16 + ml; for (const [s, len, of] of cols) out.set(sub.subarray(s, s + len), p0 + of);
  return out;
}
/** LoD residency bookkeeping for one PagedSplats: partial chunks, watermarks, parent masks. */
class AcLod {
  constructor(pager, splats) { this.pager = pager; this.splats = splats; this.pages = new Map(); this.partial = new Map(); this.refs = new Map(); this.dirty = new Map(); }
  blocked(node) { for (const c of [node.c1, node.c2]) { const wm = this.partial.get(c); if (wm !== undefined && (c === node.c2 ? node.need : 65536) > wm) return true; } return false; }
  commit(chunk, page, off, lod, count, isLast) {
    const m0 = performance.now(); let P = this.pages.get(chunk);
    if (!P) { P = { chunk, page, full: new Uint32Array(65536 * 4), out: new Uint32Array(65536 * 4), blockedSet: new Uint8Array(65536) }; this.pages.set(chunk, P); }
    P.full.set(lod, off * 4); P.out.set(lod, off * 4);
    // 1) advance the watermark of this chunk (first commit makes it partial)
    const prev = this.partial.get(chunk); const wmOld = prev === undefined ? 0 : prev; const wmNew = off + count;
    const wasTracked = prev !== undefined; if (isLast) this.partial.delete(chunk); else this.partial.set(chunk, wmNew);
    // 2) register children references of the new nodes, masking those whose children are not complete yet
    for (let i = 0; i < count; i += 1) {
      const w = (off + i) * 4; const cc = P.full[w + 2] & 0xffff; if (cc === 0) continue; const cs = P.full[w + 3]; const ce = cs + cc; const c1 = cs >>> 16; const c2 = (ce - 1) >>> 16;
      const need = ce - c2 * 65536; let r = this.refs.get(c2); if (!r) this.refs.set(c2, (r = [])); r.push(chunk, off + i, need);
      if (c1 !== c2) { let r1 = this.refs.get(c1); if (!r1) this.refs.set(c1, (r1 = [])); r1.push(chunk, off + i, 65536); }
      if (this.partial.size && this.blocked({ c1, c2, need })) { P.out[w + 2] = 0; P.blockedSet[off + i] = 1; }
    }
    // 3) nodes elsewhere that point into this chunk: mask on first commit, unmask as the watermark passes them
    const refs = this.refs.get(chunk);
    if (refs) for (let k = 0; k < refs.length; k += 3) {
      const need = refs[k + 2]; const first = !wasTracked; if (first ? false : need <= wmOld) continue;
      const Q = this.pages.get(refs[k]); if (!Q) continue; const idx = refs[k + 1]; const w = idx * 4; const cc = Q.full[w + 2] & 0xffff; const cs = Q.full[w + 3]; const ce = cs + cc; const c1 = cs >>> 16; const c2 = (ce - 1) >>> 16;
      const b = this.blocked({ c1, c2, need: ce - c2 * 65536 });
      if (b && !Q.blockedSet[idx]) { Q.blockedSet[idx] = 1; Q.out[w + 2] = 0; this.mark(Q, idx); } else if (!b && Q.blockedSet[idx]) { Q.blockedSet[idx] = 0; Q.out[w + 2] = Q.full[w + 2]; this.mark(Q, idx); }
    }
    // 4) the new block itself
    this.mark(P, off); this.mark(P, off + count - 1, off);
    __acStats.mask_ms += performance.now() - m0;
  }
  recommit(chunk, off, lod, count) { const P = this.pages.get(chunk); if (!P) return; for (let i = 0; i < count; i += 1) { const w = (off + i) * 4; P.full[w] = P.out[w] = lod[i * 4]; P.full[w + 1] = P.out[w + 1] = lod[i * 4 + 1]; } this.mark(P, off); this.mark(P, off + count - 1, off); }
  mark(P, idx, from) { let d = this.dirty.get(P.chunk); if (!d) this.dirty.set(P.chunk, (d = new Uint8Array(1024))); if (from === undefined) d[idx >> 6] = 1; else for (let b = from >> 6; b <= idx >> 6; b += 1) d[b] = 1; }
  flush() {
    if (!this.dirty.size) return; const m0 = performance.now(); __acStats.mask_updates += 1;
    for (const [chunk, d] of this.dirty) { const P = this.pages.get(chunk); if (!P) continue; let b = 0;
      while (b < 1024) { if (!d[b]) { b += 1; continue; } let e = b + 1; let gap = 0; let last = b; while (e < 1024 && gap < 8) { if (d[e]) { last = e; gap = 0; } else gap += 1; e += 1; }
        const s = b * 64; const n = (last + 1) * 64 - s; __acStats.mask_ranges += 1;
        this.pager.lodTreeUpdates.push({ splats: this.splats, page: P.page, chunk, offset: s, numSplats: n, lodTree: P.out.slice(s * 4, (s + n) * 4) }); b = last + 1; } }
    this.dirty.clear(); __acStats.mask_ms += performance.now() - m0;
  }
  evict(chunk) { const P = this.pages.get(chunk); if (!P) return; this.pages.delete(chunk); this.dirty.delete(chunk); const was = this.partial.has(chunk); this.partial.delete(chunk); if (this.pager.acPendingSet) this.pager.acPendingSet.delete(chunk);
    for (const [c, r] of this.refs) { const o = []; for (let k = 0; k < r.length; k += 3) if (r[k] !== chunk) o.push(r[k], r[k + 1], r[k + 2]); this.refs.set(c, o); }
    if (was) { const r = this.refs.get(chunk) || []; for (let k = 0; k < r.length; k += 3) { const Q = this.pages.get(r[k]); if (!Q) continue; const i = r[k + 1]; if (Q.blockedSet[i]) { Q.blockedSet[i] = 0; Q.out[i * 4 + 2] = Q.full[i * 4 + 2]; this.mark(Q, i); } } } }
}
