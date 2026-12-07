"""The long-box search's candidate rule with one box set aside: how many eclipsing giants a single outlying control box
vetoed. `giant_long_box.py` calls a kind (A or B) a candidate when two or more of its boxes are deeper than 1 ppt and
than every box of the other set (conjunctions against the quarter-period controls, and the reverse for the false-alarm
count), on one period within 3 sigma_P of Gaia's. One sector-edge jump or scattered-light ramp in a single control
window sets that threshold for the whole star. Here the threshold is the other set's second-deepest box (its deepest is
set aside), scored symmetrically, so the control's count is again the false-alarm count.
Run from the repository root: python3 reviews/duet-findings/yield/longbox_robust.py  (reads giant-long-box-events.csv
and giant-long-box.csv; writes longbox-robust.csv and longbox-robust-output.txt)."""
import os, sys, numpy as np, pandas as pd
HERE = 'reviews/duet-findings/yield'; sys.path.insert(0, HERE)
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

def hits(ek, thr, P, perr):
    h = ek[ek.depth > thr]
    if len(h) < 2: return False, np.nan
    ns = np.round((h.t.values - h.t.values[0])/P)
    if np.ptp(ns) == 0: return False, np.nan
    Pf = np.polyfit(ns, h.t.values, 1)[0]
    return abs(Pf - P) < 3*max(perr, 0.01) + 0.5/np.ptp(ns), Pf

E = pd.read_csv(os.path.join(HERE, 'giant-long-box-events.csv'))
L = pd.read_csv(os.path.join(HERE, 'giant-long-box.csv'))
g = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv')[['tic', 'period_error']]
L = L.merge(g, on='tic', how='left')
rows = []
for r in L.itertuples():
    e = E[E.tic == r.tic]
    if not len(e): continue
    conj, ctl = e[e.kind.isin(['A', 'B'])], e[e.kind.isin(['Actl', 'Bctl'])]
    out = dict(tic=r.tic, P=r.P, G=r.G, sig=r.sig, R1=r.R1, M2=r.M2, dur_h=r.dur_h, model_depth=r.model_depth, table=r.table,
               orig=str(r.cand) if isinstance(r.cand, str) else '', orig_ctl=str(r.cand_ctl) if isinstance(r.cand_ctl, str) else '')
    for k, other in (('A', ctl), ('B', ctl), ('Actl', conj), ('Bctl', conj)):
        ek = e[e.kind == k]; dd = np.sort(other.depth.values)[::-1]
        thr = max(dd[1] if len(dd) > 1 else 1.0, 1.0)
        ok, Pf = hits(ek, thr, r.P, r.period_error)
        out['cand_' + k] = ok; out['P_' + k] = Pf; out['thr_' + k] = thr
        out['depths_' + k] = ' '.join(f'{x:.1f}' for x in ek.depth)
    out['cand'] = ''.join(k for k in 'AB' if out['cand_' + k]); out['cand_ctl'] = ''.join(k for k in ('Actl', 'Bctl') if out['cand_' + k])
    out['set_aside'] = float(np.max(ctl.depth)) if len(ctl) else np.nan
    rows.append(out)
R = pd.DataFrame(rows); R.round(4).to_csv(os.path.join(HERE, 'longbox-robust.csv'), index=False)
n_c, n_k = (R.cand != '').sum(), (R.cand_ctl != '').sum()
o_c, o_k = (R.orig != '').sum(), (R.orig_ctl != '').sum()
P_(f'{len(R)} giants with boxes; candidates at the conjunctions {o_c} -> {n_c} with the deepest opposing box set aside; '
   f'at the controls {o_k} -> {n_k}; both conjunctions {(R.orig == "AB").sum()} -> {(R.cand == "AB").sum()}, controls both '
   f'{(R.orig_ctl == "ActlBctl").sum()} -> {(R.cand_ctl == "ActlBctl").sum()}')
new = R[(R.cand != '') & (R.orig == '')].sort_values('sig', ascending=False)
P_(f'new conjunction candidates ({len(new)}; new control candidates {((R.cand_ctl != "") & (R.orig_ctl == "")).sum()}):')
for x in new.itertuples():
    P_(f'  TIC {x.tic}: P {x.P:.3f} d, G {x.G}, sig {x.sig}, R1 {x.R1}, M2 {x.M2}, model {x.model_depth} ppt over {x.dur_h} h; '
       f'kind {x.cand}; A boxes [{x.depths_A}] B [{x.depths_B}] vs controls [{x.depths_Actl}] [{x.depths_Bctl}] (deepest set aside {x.set_aside:.1f}) {x.table}')
open(os.path.join(HERE, 'longbox-robust-output.txt'), 'w').write('\n'.join(OUT) + '\n')
