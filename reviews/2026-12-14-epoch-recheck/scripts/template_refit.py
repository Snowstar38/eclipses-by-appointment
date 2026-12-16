"""Re-derive published ephemerides the way the vetting kit does (per-event template fits and a linear
ephemeris), once with the uncentred template the early batches used and once with the centred one.
The difference at the published reference epoch is the template-centre error in the published T0.

python template_refit.py <host-stars.csv> <pervet dir> <out.json> --tic a,b [--lc tic:file.npy] [--hw tic:days]"""
import argparse, csv, glob, json, os, sys
import numpy as np
sys.path.insert(0, 'C:/Home/Opus 5.5/made/dr4-pervet-dec13/kit')
import r2lib
ap = argparse.ArgumentParser(); ap.add_argument('csv'); ap.add_argument('dir'); ap.add_argument('out')
ap.add_argument('--tic', required=True); ap.add_argument('--lc', default=''); ap.add_argument('--hw', default='')
a = ap.parse_args()
LC = dict(x.split(':') for x in a.lc.split(',') if x); HW = {k: float(v) for k, v in (x.split(':') for x in a.hw.split(',') if x)}
rows = {r['tic']: r for r in csv.DictReader(open(a.csv, encoding='utf-8'))}
out = json.load(open(a.out, encoding='utf-8')) if os.path.exists(a.out) else {}

def linfit(ev, P0, T0):
    n = np.array([e['n'] for e in ev], float); t = np.array([e['t'] for e in ev]); s = np.array([e.get('et', np.nan) for e in ev])
    w = 1 / np.where(np.isfinite(s) & (s > 0), s, np.nanmedian(s[s > 0]) if np.any(s > 0) else 1e-3) ** 2
    A = np.vstack([np.ones_like(n), n]).T
    cov = np.linalg.inv(A.T @ (A * w[:, None])); sol = cov @ (A.T @ (w * t))
    res = t - A @ sol; chi2r = float(np.sum(w * res ** 2) / max(1, len(t) - 2))
    cov = cov * max(1.0, chi2r)
    return sol, np.sqrt(np.diag(cov)), float(np.std(res) * 1440), len(t)

for t in a.tic.split(','):
    r = rows[t]; P, T0 = float(r['period_days']), float(r['epoch_btjd'])
    d = glob.glob(os.path.join(a.dir, 'b*', t))[0]
    A = np.load(os.path.join(d, LC.get(t, 'lc_tesscut.npy'))); T, FD = A[0], (A[2] if A.shape[0] >= 4 else A[1])
    ok = np.isfinite(T) & np.isfinite(FD); T, FD = T[ok], FD[ok]
    hw = HW.get(t) or float(json.load(open(os.path.join(d, 'phot.json'), encoding='utf-8'))['hw'])
    res = {}
    for lab, rc in (('uncentred', False), ('centred', True)):
        tc, ty = r2lib.template(T, FD, T0, P, hw, recentre=rc)
        ev = r2lib.event_times(T, FD, T0, P, hw, tc, ty)
        if len(ev) < 2:
            res[lab] = None; continue
        (c0, p1), (e0, ep), rms, n = linfit(ev, P, T0)
        res[lab] = dict(T0=round(float(c0), 6), T0_err_min=round(float(e0) * 1440, 2), P=round(float(p1), 7), P_err=float(ep), oc_rms_min=round(rms, 1), n=n,
                        shift_min=round(float(c0 - T0) * 1440, 2))
    u, c = res['uncentred'], res['centred']
    out[t] = dict(review_id=r['review_id'], hw=hw, P_row=P, T0_row=T0, **{k: v for k, v in res.items()})
    if u and c:
        print(f"{r['review_id']} {t:>10s} hw {hw:.3f}  uncentred: T0 {u['shift_min']:+7.2f} min (rms {u['oc_rms_min']}, n {u['n']})  "
              f"centred: T0 {c['shift_min']:+7.2f} +- {c['T0_err_min']:.2f} min, P {c['P']:.7f} +- {c['P_err']:.7f} (row {P}), rms {c['oc_rms_min']}, n {c['n']}", flush=True)
    else:
        print(f"{r['review_id']} {t}: too few events {res}")
    json.dump(out, open(a.out, 'w', encoding='utf-8', newline='\n'), indent=1)
