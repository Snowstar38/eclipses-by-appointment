"""Primary-eclipse duration in every TESS sector on MAST's public bucket (QLP, TESS-SPOC and SPOC light curves), for
the systems whose depth and duration move together in `timing/depth-survey-shapes.csv` and for the light-travel
triples. A dilution error (deblending, aperture) scales depth only; a duration that drifts over years needs a
changing inclination. Per sector and product: events cut at +-max(0.55 d, 1.6 T14) on the timing survey's
ephemeris, each divided by a line fitted outside the eclipse, one trapezoid (depth, T14, centre; ingress fraction
fixed at the target's all-sector value) fitted with exposure smearing; the error is the larger of the formal error
and the event-to-event scatter. A weighted line of T14 against time gives the drift (with errors scaled by the
reduced chi2 about the line when that is above 1).
Run from the repository root (network on first run; numpy, scipy, astropy):
  python3 reviews/duet-findings/triples/duration_history.py > reviews/duet-findings/triples/duration-history-output.txt
Writes duration-history.csv next to this script.
"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
import ruwe_all_sectors as ra
from scipy.optimize import least_squares
from astropy.io import fits

NSUB = 9
SYS = {'R417': 131731452, 'R547': 123220066, 'R549': 65709882, 'R252': 309558046, 'R220': 442662494, 'R675': 214901783,
       'R299': 341118777, 'R327': 240786248, 'R350': 11176109, 'R631': 31816149, 'R478': 238126968, 'R596': 18558131,
       'R409': 229308711, 'R461': 102052526, 'R617': 297956126, 'R355': 257483992, 'R677': 187202091,
       'R423': 37531624, 'R630': 165992260, 'R623': 165793290, 'R371': 74717164, 'R225': 325787864}


def trap(dt, D, T14, f12):
    a = np.abs(dt); t12 = f12 * T14; flat = T14 / 2 - t12
    return D * np.where(a <= flat, 1.0, np.where(a < T14 / 2, (T14 / 2 - a) / max(t12, 1e-9), 0.0))


def sm(dt, cad, D, T14, f12, t0):
    n = NSUB if cad > 0.004 else 3
    off = (np.arange(n) + 0.5) / n - 0.5
    return trap(dt[:, None] - t0 + cad * off[None, :], D, T14, f12).mean(axis=1)


def lc(k):
    r = ra.load(k)
    f = os.path.join(ra.CACHE, k.split('/')[-1]); d = fits.open(f)[1].data
    col = 'SAP_FLUX' if 'qlp' in k else 'PDCSAP_FLUX'
    t = np.array(d['TIME'], float); fl = np.array(d[col], float); q = np.array(d['QUALITY'])
    m = np.isfinite(t) & np.isfinite(fl) & (q == 0)
    return t[m], fl[m] / np.nanmedian(fl[m])


def events(t, f, P, T0, T14):
    half = max(0.55, 1.6 * T14); out = []
    for n in range(int(np.floor((t.min() - T0) / P)) - 1, int(np.ceil((t.max() - T0) / P)) + 2):
        tc = T0 + n * P; m = np.abs(t - tc) < half
        if m.sum() < 15: continue
        dt = t[m] - tc; y = f[m]; oot = np.abs(dt) > 0.65 * T14
        if (dt[oot] < 0).sum() < 4 or (dt[oot] > 0).sum() < 4 or (np.abs(dt) < 0.3 * T14).sum() < 3: continue
        c = np.polyfit(dt[oot], y[oot], 1)
        out.append((dt, y / np.polyval(c, dt)))
    return out


def fit(evs, cad, D0, T0_, f12=None):
    dt = np.concatenate([e[0] for e in evs]); y = np.concatenate([e[1] for e in evs])
    if f12 is None:
        r = lambda p: 1 - sm(dt, cad, p[0], p[1], p[2], p[3]) - y
        s = least_squares(r, [D0, T0_, 0.3, 0], bounds=([0, 0.3 * T0_, 0.03, -0.1 * T0_], [1, 2 * T0_, 0.5, 0.1 * T0_]))
    else:
        r = lambda p: 1 - sm(dt, cad, p[0], p[1], f12, p[2]) - y
        s = least_squares(r, [D0, T0_, 0], bounds=([0, 0.3 * T0_, -0.1 * T0_], [1, 2 * T0_, 0.1 * T0_]))
    dof = max(len(y) - len(s.x), 1); s2 = np.sum(s.fun**2) / dof
    try:
        C = s2 * np.linalg.inv(s.jac.T @ s.jac)
    except np.linalg.LinAlgError:
        return s.x, np.full(len(s.x), np.nan)
    return s.x, np.sqrt(np.diag(C))


def main():
    sm_ = pd.read_csv('reviews/duet-findings/timing/etv-summary.csv', dtype={'tic': str})
    ev = pd.read_csv('reviews/duet-findings/timing/etv-events.csv', dtype={'tic': str})
    shp = pd.read_csv('reviews/duet-findings/timing/depth-survey-shapes.csv', dtype={'tic': str})
    rows = []
    for rid, tic in SYS.items():
        key = str(tic) if str(tic) in set(sm_.tic) else rid
        if key not in set(sm_.tic):
            print(f'{rid}: not in the timing survey'); continue
        s = sm_[sm_.tic == key].iloc[0]; P = s.P_d
        e = ev[ev.tic == key]; T0 = np.average(e.t_mid - e.cycle * P, weights=1 / e.err_d**2)
        g = shp[shp.tic == key]
        T14g = float(np.median(g.T14_h)) / 24; Dg = float(np.median(g.depth)); f12 = float(g.f12.iloc[0])
        if tic is None:
            print(f'{rid}: no TIC given'); continue
        print(f'{rid} (TIC {tic}): P {P:.7f} d, T14 {T14g*24:.2f} h, ingress fraction {f12:.2f}')
        for k in sorted(ra.keys(tic), key=lambda k: (ra.sector(k), ra.product(k))):
            try:
                t, f = lc(k)
            except Exception:
                continue
            cad = np.median(np.diff(t)); evs = events(t, f, P, T0, T14g)
            if not evs: continue
            x, err = fit(evs, cad, Dg, T14g, f12)
            if not np.all(np.isfinite(err)): continue
            eT = err[1]
            if len(evs) > 1:
                one = [fit([v], cad, x[0], x[1], f12)[0][1] for v in evs]
                eT = max(eT, np.std(one, ddof=1) / np.sqrt(len(one)))
            tm = np.mean([np.mean(v[0]) for v in evs])  # unused offset
            tmid = T0 + P * np.round((np.mean(t) - T0) / P)
            rows.append(dict(review_id=rid, tic=tic, sector=ra.sector(k), product=ra.product(k), btjd=round(tmid, 2), n_events=len(evs),
                             cadence_min=round(cad * 1440, 1), depth=round(x[0], 5), depth_err=round(err[0], 5), T14_h=round(x[1] * 24, 4), T14_err_h=round(eT * 24, 4)))
            r = rows[-1]
            print(f"   s{r['sector']:3d} {r['product']:9s} n={r['n_events']} cad {r['cadence_min']:4.1f}  depth {r['depth']*1e3:7.1f} ppt  T14 {r['T14_h']:.3f} +- {r['T14_err_h']:.3f} h")
        d = pd.DataFrame([r for r in rows if r['review_id'] == rid])
        if len(d) >= 3 and d.sector.nunique() >= 3:
            yr = (d.btjd - d.btjd.mean()) / 365.25; W = 1 / d.T14_err_h**2
            A = np.vstack([np.ones(len(d)), yr]).T; C = np.linalg.inv(A.T @ (A * W.values[:, None])); c = C @ (A.T @ (W * d.T14_h))
            chi = float(np.sum(W * (d.T14_h - A @ c)**2)); sc = max(1, chi / (len(d) - 2))
            mu = np.average(d.T14_h, weights=W); chi0 = float(np.sum(W * (d.T14_h - mu)**2))
            print(f'   drift {c[1]*60:+.2f} +- {np.sqrt(C[1,1]*sc)*60:.2f} min/yr ({c[1]/np.sqrt(C[1,1]*sc):+.1f} sigma); chi2 constant {chi0:.1f}, '
                  f'line {chi:.1f} for {len(d)-2}; span {(d.btjd.max()-d.btjd.min())/365.25:.1f} yr')
    pd.DataFrame(rows).to_csv('reviews/duet-findings/triples/duration-history.csv', index=False)


if __name__ == '__main__':
    main()
