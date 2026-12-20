"""R3241 (TIC 198181362): figure of the pair's |cos i| and primary eclipse times against the two best three-body
solutions of r3241_nbody.py (r3241-nbody-refined.json), 2019-2030.
Run from the repository root:  python3 reviews/duet-findings/triples/r3241_figure.py  -> r3241-nbody.png next to this script
(and the forecast table r3241-forecast.csv). Needs numpy, pandas, matplotlib, rebound."""
import os, sys, json
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.argv = sys.argv[:1]
import r3241_nbody as R
import r2347_nbody as N

ref = json.load(open(os.path.join(HERE, 'r3241-nbody-refined.json')))
best = []
for s in ref:
    if all(abs(s['x'][5] - b['x'][5]) > 20 for b in best): best.append(s)
    if len(best) == 2: break
ev, ep = R.ev, pd.read_csv(os.path.join(HERE, 'r3241-model-epochs.csv'))
yr = lambda t: 2014.94 + np.asarray(t)/365.25
P0, T00 = N.P0, N.T00
pr = ev[ev.kind == 'P']
w = 1/np.hypot(pr.t_err_min, 0.5)**2
A = np.c_[np.ones(len(pr)), pr.cycle]; c = np.linalg.lstsq(A*np.sqrt(w.values)[:, None], pr.t_mid*np.sqrt(w.values), rcond=None)[0]
cyc = np.arange(-170, 160)
tp = c[0] + cyc*c[1]
fig, ax = plt.subplots(2, 1, figsize=(8, 6.4), sharex=True)
ax[0].errorbar(yr(ep.btjd), np.abs(ep.cos_i), yerr=np.hypot(ep.cos_i_err, 0.001), fmt='o', color='k', ms=4, label='eclipse model, per epoch')
ax[0].axhspan(0.089, 0.1, xmin=0, xmax=1, color='0.9'); ax[0].annotate('no eclipse 2019-20: |cos i| >= 0.089', (2019.3, 0.0935), fontsize=8)
ax[0].axhline(0.087, color='0.5', lw=0.8, ls=':'); ax[0].annotate('eclipses need |cos i| < r1 + r2 = 0.087', (2025.3, 0.0885), fontsize=8, color='0.4')
ax[1].errorbar(yr(pr.t_mid), (pr.t_mid - c[0] - c[1]*pr.cycle)*1440, yerr=np.hypot(pr.t_err_min, 0.5), fmt='o', color='k', ms=3, label='primary eclipses (QLP)')
rows = []
for s, col in zip(best, ('C0', 'C3')):
    x = s['x']
    keep = (N.TOB, N.KIND, N.ERR, N.EPT)
    N.TOB, N.KIND, N.ERR, N.EPT = tp, np.array(['P']*len(tp)), np.ones(len(tp)), tp
    try: mt, mc, _ = N.model(x)
    finally: N.TOB, N.KIND, N.ERR, N.EPT = keep
    lab = f'P2 {x[5]:.0f} d, m3 {10**x[9]:.2f} Msun, mutual {R.summary(x, s["chi2"]).split("mutual")[1].split()[0]} deg'
    ax[0].plot(yr(tp), np.abs(mc), color=col, lw=1.2, label=lab)
    ax[1].plot(yr(mt), (mt - tp)*1440, color=col, lw=1.0, label=lab)
    for t, m, ci in zip(tp, mt, mc):
        rows.append(dict(solution=f'P2 {x[5]:.1f} d', cycle_btjd=round(t, 4), year=round(float(yr(t)), 3), model_btjd=round(m, 5), oc_min=round((m - t)*1440, 1), abs_cos_i=round(abs(ci), 4)))
ax[0].set_ylabel('|cos i| of the 11.14-d pair'); ax[0].set_ylim(0.03, 0.10); ax[0].legend(fontsize=7, loc='lower left')
ax[1].set_ylabel('primary O - C (min)'); ax[1].set_xlabel('year'); ax[1].set_ylim(-90, 90); ax[1].legend(fontsize=7, loc='lower left')
for a in ax:
    for y0, y1 in ((2027.33, 2027.50), (2027.58, 2027.90), (2028.00, 2028.47)): a.axvspan(y0, y1, color="C2", alpha=0.08)
ax[0].set_title('R3241 / TIC 198181362: a tilted third star turns the pair into eclipse\n(shaded: TESS sectors 117-118, 121-124, 126-131, approximate dates)', fontsize=9)
plt.tight_layout(); plt.savefig(os.path.join(HERE, 'r3241-nbody.png'), dpi=130)
pd.DataFrame(rows).to_csv(os.path.join(HERE, 'r3241-forecast.csv'), index=False)
print('wrote r3241-nbody.png, r3241-forecast.csv')
