/** Local origin with user-space link shaping. One shared downlink (processor sharing over active bodies, as CDP and
 *  equal-RTT TCP flows do), per-request RTT, plus one extra RTT for the first request on a new TCP socket (handshake). */
import http from "node:http"; import fs from "node:fs"; import path from "node:path";
const now = () => performance.timeOrigin + performance.now();
export async function startServer({ roots, net, moduleMap, onUpload }) {
  const log = []; const active = new Set(); const seenSockets = new WeakSet(); let last = now(); let rr = 0;
  let shaped = net && net.mbps > 0; const capBps = () => { // bytes per ms
    if (net.trace) { const t = (now() - state.t0) % (net.trace[net.trace.length - 1][0] || 1); let v = net.trace[0][1]; for (const [a, b] of net.trace) if (a <= t) v = b; return v * 125; } // mbps -> bytes/ms
    return net.mbps * 125; };
  const state = { t0: now(), bytes: [], log };
  let credit = 0;
  const tick = setInterval(() => {
    const n = now(); const dt = Math.min(50, n - last); last = n;
    const list = [...active].filter((a) => a.left > 0 && !a.closed);
    if (!list.length) { credit = 0; return; }
    let budget = shaped ? capBps() * dt + credit : Infinity; credit = 0;
    if (!shaped) { for (const a of list) { if (a.res.writableLength < 4 << 20) send(a, Math.min(a.left, 1 << 20), n); } return; }
    // equal share; unused share is redistributed
    let pend = list; while (budget >= 256 && pend.length) {
      const share = Math.max(256, Math.floor(budget / pend.length)); const nxt = [];
      for (const a of pend) { const k = Math.min(a.left, share, Math.floor(budget)); if (k <= 0) continue; send(a, k, n); budget -= k; if (a.left > 0) nxt.push(a); }
      if (nxt.length === pend.length) break; pend = nxt;
    }
    credit = Math.min(budget, 4096);
  }, 2);
  function send(a, k, n) {
    const b = Buffer.allocUnsafe(k); fs.readSync(a.fd, b, 0, k, a.pos); a.pos += k; a.left -= k; a.sent += k;
    if (a.rec.first == null) a.rec.first = n; a.res.write(b); state.bytes.push([n, a.rec.id, k]);
    if (a.left <= 0) { a.rec.end = n; a.rec.sent = a.sent; a.res.end(); active.delete(a); fs.closeSync(a.fd); a.fd = null; }
  }
  let id = 0;
  const server = http.createServer((req, res) => {
    const u = new URL(req.url, "http://x"); const p = decodeURIComponent(u.pathname);
    res.setHeader("Access-Control-Allow-Origin", "*");
    if (req.method === "POST") { const parts = []; req.on("data", (d) => parts.push(d)); req.on("end", () => { onUpload?.(u, Buffer.concat(parts)); res.end("ok"); }); return; }
    if (p.startsWith("/mod/")) { const f = moduleMap[p.slice(5)]; if (!f) { res.writeHead(404); return res.end(); } res.setHeader("Content-Type", "text/javascript"); res.setHeader("Cache-Control", "no-store"); return fs.createReadStream(f).pipe(res); }
    for (const [prefix, dir] of Object.entries(roots)) if (p.startsWith(prefix)) {
      const f = path.join(dir, path.normalize(p.slice(prefix.length)).replace(/^(\.\.[/\\])+/, ""));
      let st; try { st = fs.statSync(f); } catch { res.writeHead(404); return res.end(); }
      if (!/\.rad$/.test(f)) { res.setHeader("Content-Type", /\.html$/.test(f) ? "text/html" : /\.js$|\.mjs$/.test(f) ? "text/javascript" : "application/octet-stream"); res.setHeader("Cache-Control", "no-store"); return fs.createReadStream(f).pipe(res); }
      const m = /^bytes=(\d+)-(\d*)$/.exec(req.headers.range || ""); const start = m ? Number(m[1]) : 0; const end = m && m[2] !== "" ? Math.min(Number(m[2]), st.size - 1) : st.size - 1;
      const fresh = !seenSockets.has(req.socket); seenSockets.add(req.socket);
      const rec = { id: id++, path: p, range: req.headers.range || null, start, end, len: end - start + 1, t_req: now(), first: null, end_t: null, end: null, sent: 0, aborted: false, new_socket: fresh, sport: req.socket.remotePort };
      if (!log.length) state.t0 = now(); log.push(rec); req.socket.setNoDelay(true);
      const rtt = net?.rtt_ms || 0; const delay = rtt * (fresh ? 2 : 1);
      const a = { res, rec, fd: null, pos: start, left: rec.len, sent: 0, closed: false };
      const go = () => { if (a.closed) return; a.fd = fs.openSync(f, "r");
        res.writeHead(m ? 206 : 200, { "Content-Type": "application/octet-stream", "Content-Length": rec.len, ...(m ? { "Content-Range": `bytes ${start}-${end}/${st.size}` } : {}), "Accept-Ranges": "bytes", ETag: `"${st.size}-${Math.floor(st.mtimeMs)}"`, "Last-Modified": new Date(st.mtimeMs).toUTCString(), "Access-Control-Expose-Headers": "*" });
        res.flushHeaders(); active.add(a); };
      res.on("close", () => { if (a.left > 0) { a.closed = true; rec.aborted = true; rec.sent = a.sent; rec.end = now(); active.delete(a); if (a.fd != null) { fs.closeSync(a.fd); a.fd = null; } } });
      delay > 0 ? setTimeout(go, delay) : go(); return;
    }
    res.writeHead(404); res.end();
  });
  server.keepAliveTimeout = 60000;
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  state.port = server.address().port; state.close = () => { clearInterval(tick); server.closeAllConnections(); server.close(); };
  state.mark = () => { state.t0 = now(); };
  return state;
}
