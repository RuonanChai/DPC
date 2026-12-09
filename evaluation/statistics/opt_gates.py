"""PREREG_OPT_OD canary/trial gates G1-G7 from logs only (no image metric). usage: opt_gates.py runs/<batch>"""
import json, glob, os, sys, hashlib, struct
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
P = json.load(open(E + 'prereg/PREREG_OPT_OD.json'))['harness']['sha_frozen']
FROZEN = '5e273c4ef22fea45e91b289d1afd989b25ed61efee96623c0be7f0ea32fd4515'
def radmeta(scene):
    f = {'coit': 'coit-40m-sh1-lod.rad', 'cozy': 'cozy-spaceship_2-lod.rad', 'hobbiton': 'tijerin_w6_hobbiton-lod.rad', 'poland': 'poland-lod.rad'}[scene]
    b = open(E + 'assets/native/' + f, 'rb').read(1 << 20); n = struct.unpack('<I', b[4:8])[0]; h = json.loads(b[8:8 + n].split(b'\x00')[0].decode('utf8', 'ignore').rstrip())
    cs = 8 + ((n + 7) & ~7); return cs, h['chunks'][0]['bytes'] if isinstance(h['chunks'][0], dict) else None, h
def maxconc(iv):
    ev = sorted([(a, 1) for a, b in iv] + [(b, -1) for a, b in iv]); c = m = 0
    for _, d in ev: c += d; m = max(m, c)
    return m
out = []
for d in sorted(glob.glob(E + sys.argv[1] + '/*/DONE.json')):
    D = json.load(open(d)); dirn = os.path.dirname(d); arm = D['arm']; g = {}; ext = D.get('ext') or {}
    exp = {'od': FROZEN, 'od-opt': P['fork/spark.od-opt.module.js']}.get(arm, P['fork/spark.dls-v5-ac41.module.js'])
    g['G1_module'] = D['module_sha'] == exp
    net = json.load(open(dirn + '/net.json')); L = net['log']
    srv = [(r['t_req'], r['end'] or r['t_req']) for r in L if not r['aborted']]  # A1: same as score.py max_wire
    cdp = json.load(open(dirn + '/cdp.json')) if os.path.exists(dirn + '/cdp.json') else []
    st = {}; en = {}
    for e in cdp:
        if e[0] == 'req': st[e[1]] = e[2]
        elif e[0] in ('fin', 'fail'): en[e[1]] = e[2]
    cli = [(st[k], en.get(k, st[k] + 1e9)) for k in st]
    g['G4_wire'] = maxconc(srv) <= 3 and maxconc(cli) <= 3; g['wire_srv'] = maxconc(srv); g['wire_cli'] = maxconc(cli)
    disk = [e for e in cdp if e[0] == 'resp' and e[4]]
    g['from_disk_cache'] = len(disk)
    if arm in ('od-opt', 'ac4'): g['G5_nostore'] = len(disk) == 0
    if arm == 'od-opt':
        o = ext.get('opt') or {}
        zero = [r for r in L if r['start'] == 0]
        g['G2_head'] = o.get('head_reqs') == 1 and o.get('head_bytes') == 1048576 and not o.get('errors') and len(zero) == 1 and zero[0]['len'] == 1048576
        cs, b0, h = radmeta(D['scene'])
        c0 = [r for r in L if r['start'] < cs + b0 and r['start'] + r['len'] > cs]
        cov = sorted((max(r['start'], cs), min(r['start'] + r['len'], cs + b0)) for r in c0)
        pos = cs; dup = 0; gap = 0
        for a, b in cov:
            if a > pos: gap += a - pos
            if a < pos: dup += pos - a
            pos = max(pos, b)
        gap += max(0, cs + b0 - pos)
        rest = [r for r in c0 if r['start'] != 0]
        g['G3_chunk0'] = gap == 0 and dup == 0 and len(rest) == 1 and o.get('gap_bytes') == 0 and o.get('rest_bytes') == cs + b0 - 1048576
        g['chunk0'] = dict(cs=cs, b0=b0, rest_reqs=len(rest), dup=dup, gap=gap, rest_bytes=o.get('rest_bytes'), expect=cs + b0 - 1048576)
        w = ext.get('workers') or []
        g['G6_warm'] = len(w) >= 4 and not any('warm' in str(x) for x in (o.get('errors') or []))
        g['workers'] = len(w)
        g['G7_native'] = ext.get('fork') == 'od-opt-1' and not ext.get('ac_present')
    g['harness_error'] = D.get('error')
    gates = [v for k, v in g.items() if k.startswith('G')]
    out.append(dict(id=D['id'], arm=arm, all_pass=all(gates) and not D.get('error'), **g))
for o in out: print(json.dumps(o))
json.dump(out, open(E + sys.argv[1] + '_GATES.json', 'w'), indent=1)
print('ALL PASS' if all(o['all_pass'] for o in out) else 'GATE FAILURE')
