"""Adds role/eligibility columns to EXPERIMENT_TERMINAL_STATE.csv (output of terminal_state.py). Roles fixed by preregistration and audit history."""
import csv
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
ROLE = {
 'u1b': ('PAPER_CONFIRMATORY', 'PREREG_U1B named contrasts: rac4-od-noenh−rac4-od, ac4−rac4-od-noenh; ac4−od secondary here'),
 'opt': ('PAPER_CONFIRMATORY', 'PREREG_OPT_OD primary ac4−od-opt; secondaries Holm'),
 'u1': ('PAPER_PREREG_DESIGN', 'PREREG_U1+A1: endpoint fixed, contrasts not individually named'), 'iv': ('PAPER_PREREG_DESIGN', 'PREREG_V4 held-out traces and networks'),
 'u2b': ('PAPER_PREREG_DESIGN', 'SGSS-style dependency-closed adaptations'),
 'b2': ('PAPER_DESCRIPTIVE', '20 s captures: FV-aligned Q10, T1M'), 'b3': ('PAPER_DESCRIPTIVE', 'sub-block size ablation'), 'b4': ('PAPER_DESCRIPTIVE', 'H5 and VAR'),
 'abl2': ('PAPER_DESCRIPTIVE', 'AC4.1 prefix ablation'), 'bw': ('PAPER_DESCRIPTIVE', 'bandwidth sweep 30/50/80 Mb/s'), 'u0': ('PAPER_DESCRIPTIVE', 'unshaped loopback'),
 'rll': ('PAPER_DESCRIPTIVE', 'LAN Ethernet + browser throttle'), 'rlc': ('PAPER_DESCRIPTIVE_CONFOUNDED', 'COS Wi-Fi + throttle; cache/connection confound'),
 'rne': ('PAPER_DESCRIPTIVE', 'real LAN/COS over Ethernet (COS part cache-confounded)'), 'rn4': ('PAPER_DESCRIPTIVE', 'real LAN Wi-Fi'), 'rn5': ('PAPER_DESCRIPTIVE_CONFOUNDED', 'real COS Wi-Fi; cache confound'),
 'abl': ('PAPER_DESCRIPTIVE', 'AC4-build ablations (one-RTT, warm-up, cache, pacing, slot); 12 wire4 invalid'),
 'main': ('SUPPLEMENTARY_HISTORICAL', 'AC4 build; od-ns and od16k-ns vs od usable'), 'nets': ('SUPPLEMENTARY_HISTORICAL', 'early network sweep incl. od16k-ns'),
 'b1': ('DIAGNOSTIC_ONLY', 'page-ablation diagnostic, not quality-scored'), 'b5': ('DIAGNOSTIC_ONLY', 'MVCR diagnostic'),
 'smoke1': ('DIAGNOSTIC_ONLY', 'smoke'), 'smoke2': ('DIAGNOSTIC_ONLY', 'smoke'), 'h1': ('DIAGNOSTIC_ONLY', 'rejected variant AC5'), 'h2': ('DIAGNOSTIC_ONLY', 'rejected variant AC5.2'),
 'u3': ('SUPPLEMENTARY', 'AC4 vs AC4.1 equivalence + WAN-S'), 'rn2': ('SUPPLEMENTARY', 'real Wi-Fi pilot'), 'rn_cos': ('SUPPLEMENTARY', 'COS pilot'), 'rn_lan': ('SUPPLEMENTARY', 'LAN pilot'), 'rn3b': ('SUPPLEMENTARY', 'RN3b rerun subset'),
 'rn3': ('CONTAMINATED', 'overlapped an offline job; replaced by RN4'), 'uc2': ('BROKEN_ADAPTATION', 'SGSS-style v1 ignoring LoD parents; withdrawn'),
}
for b in ('diag2', 'diag3', 'diag4', 'diag5', 'diag6'): ROLE[b] = ('DIAGNOSTIC_ONLY', 'mechanism development builds')
R = list(csv.DictReader(open(E + 'EXPERIMENT_TERMINAL_STATE.csv'))); out = []
for r in R:
    b = r['batch']; role, why = ROLE.get(b, ('CANARY_REFERENCE_CORRECTNESS', 'canary, reference, correctness or instrumentation run') if r['kind'] != 'experiment' else ('UNCLASSIFIED', ''))
    val = int(r['valid'] or 0)
    out.append(dict(batch=b, role=role, trials=r['trials'], EXECUTION_VALID=r['run_ok'], METRIC_VALID=r['valid'] if role not in ('DIAGNOSTIC_ONLY', 'CANARY_REFERENCE_CORRECTNESS') or val else 'n/a',
                    DIAGNOSTIC_ONLY=int(role in ('DIAGNOSTIC_ONLY', 'CANARY_REFERENCE_CORRECTNESS')), BROKEN_ADAPTATION=int(role == 'BROKEN_ADAPTATION'), CONTAMINATED=int(role == 'CONTAMINATED'),
                    PAPER_ELIGIBLE=val if role.startswith('PAPER') else 0, CENSORED_Q10=r['q10_censored'], CENSORED_T1M=r['t1m_right_censored'], invalid_reasons=r['invalid_reasons'], note=why))
w = csv.DictWriter(open(E + 'EXPERIMENT_TERMINAL_STATE.csv', 'w', newline=''), list(out[0].keys())); w.writeheader(); [w.writerow(o) for o in out]
exp = [o for o in out if o['role'] != 'CANARY_REFERENCE_CORRECTNESS']
print('experiment trials', sum(int(o['trials']) for o in exp), 'paper eligible', sum(int(o['PAPER_ELIGIBLE']) for o in out), 'canary/ref', sum(int(o['trials']) for o in out if o['role'] == 'CANARY_REFERENCE_CORRECTNESS'), 'unclassified', [o['batch'] for o in out if o['role'] == 'UNCLASSIFIED'])
