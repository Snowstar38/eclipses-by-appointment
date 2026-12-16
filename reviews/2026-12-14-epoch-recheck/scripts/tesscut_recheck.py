"""Re-time published Dec 13 rows on the vetting agents' own TESScut light curves (lc_tesscut.npy:
T, F, detrended F, sector), using each star's own half-width hw from phot.json for the window.

Two measures of the eclipse centre relative to the published epoch:
  sym   the mirror-symmetry centre of the folded template (r2lib.template_centre): the offset an
        uncentred template passes on to the fitted epoch;
  trap  a symmetric trapezoid with free centre and duration, window +-2.5 hw, bootstrap over events.

With --fwhm the window comes from the fold instead of phot.json's hw (which is the BLS box and can be far
wider than the eclipse): hw = the folded eclipse's full width at half depth.

python tesscut_recheck.py <host-stars.csv> <pervet dir> <out.json> [--tic a,b] [--fwhm] [--lc tic:file.npy,...]"""
import argparse, csv, glob, json, os, sys
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, 'C:/Home/Opus 5.5/made/dr4-pervet-dec13/kit')
import r2lib

def model(p, dt):
    D, t14, t23, t0, L, s = p
    a = np.abs(dt - t0); ramp = max(1e-6, (t14 - t23) / 2)
    y = np.where(a < t23 / 2, D, np.where(a < t14 / 2, D * (t14 / 2 - a) / ramp, 0))
    return (L + s * dt) * (1 - y)

def trap(dt, R, hw):
    best = None
    for f14 in (0.5, 1.0, 1.6):
        for c0 in (-0.15, 0.0, 0.15):
            t14 = f14 * hw
            core = R[np.abs(dt) < 0.3 * hw]
            D0 = max(1e-4, 1 - np.percentile(core, 10)) if core.size else 0.01
            lo = [0, 0.1 * hw, 0, -0.6 * hw, 0.8, -1]; hi = [0.95, 4 * hw, 4 * hw, 0.6 * hw, 1.2, 1]
            try:
                r = least_squares(lambda p: model(p, dt) - R, np.clip([D0, t14, 0.3 * t14, c0 * hw, 1, 0], lo, hi), bounds=(lo, hi))
            except Exception:
                continue
            if r.x[2] > r.x[1]: continue
            if best is None or r.cost < best.cost: best = r
    return best

ap = argparse.ArgumentParser(); ap.add_argument('csv'); ap.add_argument('dir'); ap.add_argument('out'); ap.add_argument('--tic', default=None)
ap.add_argument('--fwhm', action='store_true'); ap.add_argument('--lc', default='')
a = ap.parse_args()
LC = dict(x.split(':') for x in a.lc.split(',') if x)

def fwhm(T, FD, T0, P):
    """Full width at half depth of the folded primary, from a 10-min binned fold within +-0.25 P."""
    x = ((T - T0) / P + 0.5) % 1 - 0.5
    x = x * P; k = np.abs(x) < 0.25 * P
    bw = 10 / 1440; edges = np.arange(-0.25 * P, 0.25 * P + bw, bw); c = 0.5 * (edges[1:] + edges[:-1])
    idx = np.digitize(x[k], edges) - 1
    y = np.array([np.median(FD[k][idx == i]) if (idx == i).sum() > 2 else np.nan for i in range(len(c))])
    base = np.nanmedian(y[np.abs(c) > 0.15 * P]) if np.any(np.abs(c) > 0.15 * P) else 1.0
    near = np.abs(c) < 0.05 * P
    i0 = np.nanargmin(np.where(near, y, np.nan)); dep = base - y[i0]; half = base - dep / 2
    lo = i0
    while lo > 0 and (np.isnan(y[lo - 1]) or y[lo - 1] < half): lo -= 1
    hi = i0
    while hi < len(c) - 1 and (np.isnan(y[hi + 1]) or y[hi + 1] < half): hi += 1
    return float(c[hi] - c[lo] + bw)
rows = list(csv.DictReader(open(a.csv, encoding='utf-8')))
if a.tic: rows = [r for r in rows if r['tic'] in a.tic.split(',')]
rng = np.random.default_rng(2)
out = {}
for r in rows:
    t = r['tic']; P, T0 = float(r['period_days']), float(r['epoch_btjd'])
    d = glob.glob(os.path.join(a.dir, 'b*', t))
    npy = [x for x in (os.path.join(dd, LC.get(t, 'lc_tesscut.npy')) for dd in d) if os.path.exists(x)]
    if not npy:
        print(f"{r['review_id']} {t}: no lc_tesscut.npy"); continue
    ph = json.load(open(os.path.join(os.path.dirname(npy[0]), 'phot.json'), encoding='utf-8'))
    hw = float(ph['hw'])
    A = np.load(npy[0]); T, FD = A[0], (A[2] if A.shape[0] > 2 else A[1])
    ok = np.isfinite(T) & np.isfinite(FD); T, FD = T[ok], FD[ok]
    if a.fwhm: hw = fwhm(T, FD, T0, P)
    c, y = r2lib.template(T, FD, T0, P, hw, recentre=False)
    sym = r2lib.template_centre(c, y, hw) * 1440
    cyc = np.round((T - T0) / P); dt = T - T0 - cyc * P
    k = np.abs(dt) < 2.5 * hw
    b = trap(dt[k], FD[k], hw)
    off = b.x[3] * 1440 if b is not None else float('nan')
    ev = np.unique(cyc[k]); boots = []
    for _ in range(60):
        pick = rng.choice(ev, len(ev), replace=True)
        m = np.concatenate([np.where(k & (cyc == e))[0] for e in pick])
        bb = trap(dt[m], FD[m], hw)
        if bb is not None: boots.append(bb.x[3] * 1440)
    err = float(np.std(boots)) if len(boots) > 10 else float('nan')
    out[t] = dict(review_id=r['review_id'], hw_d=hw, sym_min=round(sym, 2), trap_min=round(off, 2), trap_err_min=round(err, 2),
                  depth_ppt=round(b.x[0] * 1e3, 2) if b is not None else None, row_depth_ppt=float(r['depth_ppt']),
                  t14_h=round(b.x[1] * 24, 2) if b is not None else None, events=int(len(ev)))
    v = out[t]
    print(f"{r['review_id']} {t:>10s} hw {hw:5.3f} d  sym {sym:+7.2f}  trap {off:+7.2f} +- {err:5.2f} min  depth {v['depth_ppt']}/{r['depth_ppt']}  t14 {v['t14_h']} h  ev {len(ev)}", flush=True)
    json.dump(out, open(a.out, 'w', encoding='utf-8', newline='\n'), indent=1)
