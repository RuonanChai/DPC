"""fig_dependency.pdf (v3) from audits/G_model/TRIAL_MEASURES.csv, batch u1b (150 ms/20 Mb/s, 32 trials per arm).
(a) share of received bytes (excluding header, aborted and enhancement bytes) not yet in a committed unit at 1, 2, 5 s;
(b) time of the first child-chunk request (serial start-up chain). Median and IQR over trials (descriptive)."""
import csv, numpy as np, matplotlib
matplotlib.use('pdf'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.size': 7, 'font.family': 'DejaVu Sans', 'pdf.fonttype': 42})
E = '/home/ruonanchai/research/DLS/DLS_V5/ATLAS_20261125/'
R = [r for r in csv.DictReader(open(E + 'audits/G_model/TRIAL_MEASURES.csv')) if r['batch'] == 'u1b']
A = [('od', 'OD', '#555555'), ('rac4-od-noenh', 'PD-OD', '#7fa7d1'), ('ac4', 'DPC', '#c44e52')]
f = lambda x: float(x) if x not in ('', 'nan', None) else np.nan
fig, (a1, a2) = plt.subplots(1, 2, figsize=(3.5, 1.75), gridspec_kw={'width_ratios': [1.6, 1]})
T = [1000, 2000, 5000]
for j, (arm, lab, col) in enumerate(A):
    v = [[f(r[f'stranded_frac_{t}']) for r in R if r['arm'] == arm] for t in T]
    med = [np.nanmedian(x) * 100 for x in v]; lo = [np.nanpercentile(x, 25) * 100 for x in v]; hi = [np.nanpercentile(x, 75) * 100 for x in v]
    x = np.arange(len(T)) + (j - 1) * 0.25
    a1.bar(x, med, 0.24, color=col, label=lab); a1.errorbar(x, med, yerr=[np.array(med) - lo, np.array(hi) - med], fmt='none', ecolor='k', lw=0.5, capsize=1)
    c = [f(r['t_first_child_req']) for r in R if r['arm'] == arm]
    a2.bar(j, np.nanmedian(c), 0.6, color=col); a2.errorbar(j, np.nanmedian(c), yerr=[[np.nanmedian(c) - np.nanpercentile(c, 25)], [np.nanpercentile(c, 75) - np.nanmedian(c)]], fmt='none', ecolor='k', lw=0.5, capsize=1)
a1.set_xticks(range(len(T))); a1.set_xticklabels([f'{t // 1000} s' for t in T]); a1.set_ylabel('received bytes not yet\ncommitted (%)'); a1.set_ylim(0, 125); a1.set_title('(a) uncommitted bytes', fontsize=7); a1.legend(fontsize=4.8, frameon=False, loc='upper left', bbox_to_anchor=(0.30, 1.0), handlelength=1.0)
a2.set_xticks(range(3)); a2.set_xticklabels(['OD', 'PD-OD', 'DPC'], fontsize=6); a2.set_ylabel('first child request (ms)'); a2.set_title('(b) start-up chain', fontsize=7)
for a in (a1, a2): a.spines['top'].set_visible(False); a.spines['right'].set_visible(False)
fig.tight_layout(); fig.savefig(E + 'figures/fig_dependency.pdf', bbox_inches='tight')
for arm, _, _ in A:
    print(arm, [round(np.nanmedian([f(r[f'stranded_frac_{t}']) for r in R if r['arm'] == arm]) * 100, 1) for t in T], 'first child req', round(np.nanmedian([f(r['t_first_child_req']) for r in R if r['arm'] == arm])))
