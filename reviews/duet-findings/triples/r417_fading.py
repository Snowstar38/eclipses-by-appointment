"""R417 (TIC 131731452): are its eclipses fading?  Per-sector depth and duration of both eclipses on QLP.
Run from the repository root (network on first run: QLP light curves from MAST's public AWS bucket; numpy, scipy, astropy).
Each sector's events of one kind are stacked on a linear ephemeris (per-event mid-times fitted), the light curve
divided by a line fitted outside each eclipse, and one trapezoid (depth, T14, ingress fraction) fitted with every
model point averaged over its exposure. Errors: the larger of the formal error and the event-to-event scatter.
"""
import sys, os, numpy as np
sys.path.insert(0, 'reviews/duet-findings/timing')
import ruwe_all_sectors as ra
from scipy.optimize import least_squares
from astropy.io import fits

TIC, P0 = 131731452, 13.03371035
NSUB = 15


def trap(dt, D, T14, f12):
    a = np.abs(dt); t12 = f12 * T14; flat = T14 / 2 - t12
    return D * np.where(a <= flat, 1.0, np.where(a < T14 / 2, (T14 / 2 - a) / max(t12, 1e-9), 0.0))


def sm(dt, cad, D, T14, f12, t0=0.0):
    off = (np.arange(NSUB) + 0.5) / NSUB - 0.5
    return trap(dt[:, None] - t0 + cad * off[None, :], D, T14, f12).mean(axis=1)


def load_qlp():
    out = {}
    for k in ra.keys(TIC):
        if ra.product(k) != 'qlp': continue
        f = os.path.join(ra.CACHE, k.split('/')[-1]); ra.load(k)
        d = fits.open(f)[1].data
        t = np.array(d['TIME'], float); fl = np.array(d['SAP_FLUX'], float); q = np.array(d['QUALITY'])
        m = np.isfinite(t) & np.isfinite(fl) & (q == 0)
        out[ra.sector(k)] = (t[m], fl[m] / np.nanmedian(fl[m]))
    return out


def events(t, f, P, T0, half=0.55):
    """cut +-half d around each conjunction of the ephemeris; divide by a line fitted outside +-0.18 d"""
    out = []
    for n in range(int(np.floor((t.min() - T0) / P)) - 1, int(np.ceil((t.max() - T0) / P)) + 2):
        tc = T0 + n * P; m = np.abs(t - tc) < half
        if m.sum() < 20: continue
        dt = t[m] - tc; y = f[m]; oot = np.abs(dt) > 0.18
        if (dt[oot] < 0).sum() < 5 or (dt[oot] > 0).sum() < 5 or (np.abs(dt) < 0.08).sum() < 3: continue
        c = np.polyfit(dt[oot], y[oot], 1)
        out.append((n, tc, dt, y / np.polyval(c, dt)))
    return out


def fit_stack(evs, cad, f12=None):
    dt = np.concatenate([e[2] for e in evs]); y = np.concatenate([e[3] for e in evs])
    if f12 is None:
        r = lambda p: 1 - sm(dt, cad, p[0], p[1], p[2], p[3]) - y
        s = least_squares(r, [0.25, 0.26, 0.3, 0.0], bounds=([0, 0.1, 0.02, -0.05], [1, 0.5, 0.5, 0.05]))
    else:
        r = lambda p: 1 - sm(dt, cad, p[0], p[1], f12, p[2]) - y
        s = least_squares(r, [0.25, 0.26, 0.0], bounds=([0, 0.1, -0.05], [1, 0.5, 0.05]))
    s2 = np.sum(s.fun**2) / (len(y) - len(s.x)); C = s2 * np.linalg.inv(s.jac.T @ s.jac)
    return s.x, np.sqrt(np.diag(C)), np.sqrt(s2)


if __name__ == '__main__':
    LC = load_qlp()
    # ephemerides of the two eclipses from all sectors (deeper eclipse 'A' near phase 0.685 of T=1546.0)
    res = {}
    for kind, ph in (('A', 0.6855), ('B', 0.1990)):
        T0 = 1546.0 + ph * P0
        allev = []
        for s, (t, f) in sorted(LC.items()):
            cad = np.median(np.diff(t))
            for n, tc, dt, y in events(t, f, P0, T0):
                x, e, _ = fit_stack([(n, tc, dt, y)], cad)
                if np.all(np.isfinite(e)): allev.append((s, n, tc + x[3], e[3], x[0], e[0], x[1], e[1], x[2], cad))
        a = np.array([(r[1], r[2], r[3]) for r in allev])
        ok = np.isfinite(a[:, 2]); a = a[ok]; W = 1 / np.maximum(a[:, 2], 2e-4)**2; M = np.vstack([np.ones(len(a)), a[:, 0]]).T
        c = np.linalg.solve(M.T @ (M * W[:, None]), M.T @ (W * a[:, 1]))
        res[kind] = dict(T0=c[0], P=c[1], ev=allev)
        print(f"eclipse {kind}: T0 = {c[0]:.5f}, P = {c[1]:.7f} d, {len(allev)} events")
        print("  sector  cycle   mid (BTJD)   O-C (min)  depth (%)        T14 (h)        ingress frac")
        for r in allev:
            print(f"  {r[0]:4d} {r[1]:6d} {r[2]:11.4f} {1440 * (r[2] - c[0] - r[1] * c[1]):8.1f}   {100 * r[4]:6.2f} +- {100 * r[5]:.2f}   {24 * r[6]:5.2f} +- {24 * r[7]:.2f}   {r[8]:.2f}")
    # per-sector stacked fits with the ingress fraction fixed at each eclipse's all-sector value
    print("\nPer-sector stacks (ingress fraction fixed per eclipse; errors max(formal, event scatter))")
    rows = []
    for kind in ('A', 'B'):
        T0, P = res[kind]['T0'], res[kind]['P']
        f12 = np.median([r[8] for r in res[kind]['ev']])
        for s, (t, f) in sorted(LC.items()):
            cad = np.median(np.diff(t)); evs = events(t, f, P, T0)
            if not evs: continue
            x, e, rms = fit_stack(evs, cad, f12)
            one = [fit_stack([v], cad, f12)[0] for v in evs]
            eD, eT = e[0], e[1]
            if len(one) > 1:
                eD = max(eD, np.std([o[0] for o in one], ddof=1) / np.sqrt(len(one)))
                eT = max(eT, np.std([o[1] for o in one], ddof=1) / np.sqrt(len(one)))
            tm = np.mean([v[1] for v in evs])
            rows.append((kind, s, tm, len(evs), x[0], eD, x[1] * 24, eT * 24))
            print(f"  {kind} s{s:3d} BTJD {tm:7.1f} n={len(evs)} cad {cad * 1440:4.1f} min  depth {100 * x[0]:6.2f} +- {100 * eD:.2f} %   T14 {24 * x[1]:5.3f} +- {24 * eT:.3f} h  (f12 {f12:.2f})")
    np.savetxt('reviews/duet-findings/triples/r417-qlp-sectors.csv', np.array([(0 if r[0] == 'A' else 1,) + r[1:] for r in rows]),
               delimiter=',', header='kind_B,sector,btjd,n_events,depth,depth_err,T14_h,T14_err_h', comments='', fmt='%.6f')
