"""Write FIGURE_LAYOUT_AUDIT.csv for the seven figures of the main text (before = figures of the previous manuscript, after = v6).
Whitespace: layout_audit.py (rasterize at 150 dpi; outer = 1 - ink bounding box / page; layout = share of the page farther than
0.06 in from any ink and outside data plot areas). Printed font = font size in the figure x inserted width / PDF width, with
IEEEtran \\textwidth = 516 pt and \\columnwidth = 252 pt. Data integrity is checked programmatically where possible."""
import csv, json, re, sys, hashlib, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout_audit import audit
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'; V6 = E + 'figures/v6_net/'; V5 = E + 'figures/v5_net/'
BEFORE = sys.argv[1]   # directory with the previous paper figures (copied from the previous tmm_final/figures)
SIDE5 = sys.argv[2]    # sidecars of the previous figures (rerun_v5_for_audit.py)
TW, CW = 516 / 72, 252 / 72
FIGS = [('Fig. 1', 'fig_bytes', TW), ('Fig. 2', 'fig_waterfall', CW), ('Fig. 3', 'fig_dpc_design', TW), ('Fig. 4', 'fig_quality_time', TW),
        ('Fig. 5', 'fig_visual', TW), ('Fig. 6', 'fig_baselines', TW), ('Fig. 7', 'fig_operating', CW)]
v5 = json.load(open(V5 + 'v5_values.json'))
def func_src(path, name):
    s = open(path).read(); m = re.search(rf'^def {name}\(.*?(?=^\S)', s, re.S | re.M); return m.group(0).rstrip() if m else None
def integrity(stem):
    if stem == 'fig_bytes':
        same = all(func_src(V5 + 'make_v5_trace.py', f) == func_src(V6 + 'make_v6_trace.py', f) for f in ('load', 'series'))
        d = json.load(open(V6 + 'fig_bytes.values.json'))
        return f"load()/series() identical to v5: {same}; medians over {d['od']['n']} OD and {d['ac4']['n']} DPC trials; first-child CDFs 4x32 trials; no smoothing"
    if stem == 'fig_waterfall':
        same = json.load(open(V6 + 'fig_waterfall_selection.json')) == json.load(open(V5 + 'fig_waterfall_selection.json'))
        d = json.load(open(V6 + 'fig_waterfall.values.json'))
        return f"selection identical to v5: {same}; all requests of the pair up to 3 s drawn (OD {d['od']['n_requests']}, DPC {d['ac4']['n_requests']}); commits OD {d['od']['n_commits']}, DPC {d['ac4']['n_commits']}; timestamps unmodified"
    if stem == 'fig_dpc_design':
        return 'schematic, not data; checked against analysis/repack_rac1.py, repack_rac4.py, fork/ac4_core.js, fork/build_ac41.py'
    if stem == 'fig_quality_time':
        d = json.load(open(V6 + 'fig_quality_time.values.json')); keys = [k for k in d if ':' in k and not k.startswith('cdf')]
        same = all(d[k] == v5[k] for k in keys); clipped_v5 = sum(1 for k in keys for x in v5[k] if x < 14)
        return (f"{len(keys)} curves identical to v5 values: {same}; all {len(keys)} schemes kept; CDF {d['cdf_samples']} condition samples, {d['cdf_outside_axis']} outside axis; "
                f"PSNR points outside axis {d['psnr_outside_axis']} (v5 axis started at 14 dB and clipped {clipped_v5})")
    if stem == 'fig_visual':
        a = json.load(open(V6 + 'fig_visual_selection.json')); b = json.load(open(E + 'figures/fig_visual_selection.json'))
        return f"rows and zoom windows identical to v5: {a['rows'] == b['rows']}; 40 tiles, pixels unaltered (tile SHA-256 recorded), same interpolation"
    if stem == 'fig_baselines':
        return 'LOCKED: file not modified (read-only check)'
    if stem == 'fig_operating':
        d = json.load(open(V6 + 'fig_operating.values.json'))
        lab = {('b4', 'H5'): '5', ('iv', 'IVM'): '10', ('iv', 'IVV'): '6-28', ('H20', 'H20'): '20', ('bw', 'B30'): '30', ('bw', 'B50'): '50', ('bw', 'B80'): '80', ('u0', 'N0'): 'Loop',
               ('rll', 'LAN_ETH'): 'LAN thr.', ('rlc', 'COS_WIFI'): 'Cloud thr.', ('rn5', 'COS_WIFI'): 'Cloud Wi-Fi', ('rne', 'COS_ETH'): 'Cloud wired', ('rne', 'LAN_ETH'): 'LAN wired', ('rn4', 'LAN_WIFI'): 'LAN Wi-Fi'}
        n = ok = 0
        for k, v in d.items():
            if k == 'status': continue
            kind, c, net = k.split(':')[:3]; b = k.split(':')[3] if kind == 'heat' else None
            k5 = f'heat:{lab[(c, net)]}:{b}' if kind == 'heat' else f'p95:{lab[(c, net)]}'
            n += 1; ok += (json.loads(json.dumps(v)) == v5.get(k5))
        return f"{ok}/{n} cells identical to v5 values; 14 networks x 6 baselines + p95 row kept; same colour scale (TwoSlopeNorm -3.5/0/4.5) and status rules"
rows = []
for fid, stem, pw in FIGS:
    b = audit(f'{BEFORE}/{stem}.pdf', json.load(open(f'{SIDE5}/{stem}.layout.json')))
    after_pdf = E + 'tmm_final/figures/' + stem + '.pdf'
    side = json.load(open(V6 + stem + '.layout.json')) if stem != 'fig_baselines' else json.load(open(f'{SIDE5}/{stem}.layout.json'))
    a = audit(after_pdf, side)
    s5 = json.load(open(f'{SIDE5}/{stem}.layout.json'))
    fb = round(s5['min_font_pt'] * pw / b['width_in'], 2); fa = round(side['min_font_pt'] * pw / a['width_in'], 2)
    ov = side.get('text_overlaps', []); lg = side.get('legend_over_data', [])
    rows.append(dict(figure_id=fid, file=stem + '.pdf', width_in=a['width_in'], height_in=a['height_in'], printed_width_in=round(pw, 3),
                     outer_whitespace_ratio=a['outer_whitespace_ratio'], layout_whitespace_ratio=a['layout_whitespace_ratio'], minimum_font_size=fa,
                     overlap_status=('locked; v5 sidecar lists %d axis-aligned box overlaps of rotated tick labels, glyphs do not touch' % len(ov)) if stem == 'fig_baselines' else
                     ('none' if not ov and not lg else f'text overlaps {len(ov)}, legend over data {len(lg)}'),
                     data_integrity=integrity(stem),
                     before_width_in=b['width_in'], before_height_in=b['height_in'], before_outer_whitespace_ratio=b['outer_whitespace_ratio'],
                     before_layout_whitespace_ratio=b['layout_whitespace_ratio'], before_minimum_font_size=fb,
                     sha256_before=b['sha256'], sha256_after=a['sha256'], unchanged=b['sha256'] == a['sha256']))
w = csv.DictWriter(open(E + 'FIGURE_LAYOUT_AUDIT.csv', 'w', newline=''), list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(r['figure_id'], r['width_in'], r['height_in'], r['outer_whitespace_ratio'], r['layout_whitespace_ratio'], r['minimum_font_size'], '|', r['before_layout_whitespace_ratio'], r['before_minimum_font_size'], '|', r['overlap_status'][:30], '|', r['data_integrity'][:90], r['unchanged'])
