"""Scheduler-comparison forks. (a) native: frozen Spark + optional ranked lookahead candidates (window.__rankOrder); (b) RAC4: AC4.1 source + same patch.
usage: build_rank.py native|rac4 version out"""
import hashlib,sys,subprocess,os
kind,V,OUT=sys.argv[1:4]
if kind=='native':
    t=open("/home/ruonanchai/research/DLS/spark-main/dist/spark.module.js",encoding="utf-8").read(); assert hashlib.sha256(t.encode()).hexdigest()=="5e273c4ef22fea45e91b289d1afd989b25ed61efee96623c0be7f0ea32fd4515"
else:
    tmp=OUT+'.tmp'; subprocess.run(['python3','build_ac41.py',V,tmp],check=True,env={**os.environ,'AC_CORE':'ac4_core.js'},capture_output=True); t=open(tmp,encoding='utf-8').read(); os.remove(tmp)
def rep(a,b):
    global t
    assert t.count(a)==1,(t.count(a),a[:80]); t=t.replace(a,b)
rep("            const lookaheadChunk = chunk + k;\n            if (lookaheadChunk >= maxChunk) {","""            let lookaheadChunk = chunk + k;
            if (window.__rankOrder) {
              lookaheadChunk = maxChunk; this.__rankIdx = this.__rankIdx || 0;
              while (this.__rankIdx < window.__rankOrder.length) { const c0 = window.__rankOrder[this.__rankIdx]; this.__rankIdx += 1; if (c0 >= maxChunk || this.getSplatsChunk(splats, c0) || this.fetched.some(({ splats: s, chunk: c }) => splats === s && c === c0) || this.fetchers.some(({ splats: s, chunk: c }) => splats === s && c === c0) || existingChunks.has(`${splats.rootUrl}#${c0}`)) continue; lookaheadChunk = c0; break; }
            }
            if (lookaheadChunk >= maxChunk) {""")
if kind=='native': rep("const wasmInitialized = __wbg_init();","const wasmInitialized = __wbg_init();\nif (typeof window !== 'undefined') window.__dlsForkVersion = '"+V+"';")
open(OUT,'w',encoding='utf-8').write(t); print(OUT,hashlib.sha256(t.encode()).hexdigest())
