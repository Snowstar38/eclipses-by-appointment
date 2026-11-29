"""Does the eclipse's shape fit the light it removes?

For every kind-0 Gaia-fold system in gaia-geometry/companion-size.csv (the companion Gaia
measured eclipses the visible star) with retained raw TESS windows (raw-windows.csv and
measurements.json in its review folder), the primary-eclipse windows are stacked on each
event's own fitted mid-time, each window divided by a straight line through its
out-of-eclipse points, and a limb-darkened two-sphere eclipse fitted to the stack:

    flux = 1 - D * blocked(z(t); k, u1, u2)
    z^2  = b^2 + (v (t - t0))^2

k = R2/R1, b = impact parameter, v = transverse speed in R1 per day and D = the share of
the light in the aperture that comes from the eclipsed star. Quadratic limb darkening
from the TIC/Gaia temperature (TESS band, fixed). Each point is integrated over its
cadence. The fit has a log-normal prior on v from the host (TIC radius, house m1, Gaia
minimum m2 at i = 90 deg, Gaia e and omega at the observed conjunction; width 0.15), and
is repeated with v free.

The shape fixes k and b where ingress and egress are resolved, and then D follows from
the depth. If the eclipse is on the target and the only other light is the companion,
D is at most D_ms = 1/(1 + L2/L1), with L2 the light of a main-sequence star of mass m2
(Planck ratio at 800 nm). D well below that means light the binary cannot supply: a
neighbour in the photometric aperture (harmless) or an eclipse that is not on the
target. The raw windows are the house's own aperture sums, not crowding-corrected.

Fits whose reduced chi^2 exceeds 1 have their errors scaled up to it before the D profile.

usage: python3 eclipse_shape.py [repo-root=.] [R1,R2,... to fit only these]   (needs SciPy)
writes eclipse-shape.csv beside this script; BASE_DEG=2 SHAPE_TAG=-quadbase (quadratic
baseline per window) and LD_SHIFT=0.1 SHAPE_TAG=-ldplus give the robustness files;
shape_summary.py prints the summary (eclipse-shape-output.txt).
"""
import csv, glob, json, math, os, sys
import numpy as np
from scipy.optimize import least_squares

root = sys.argv[1] if len(sys.argv) > 1 else '.'
here = os.path.dirname(os.path.abspath(__file__))
gg = os.path.join(root, 'reviews/duet-findings/gaia-geometry')

NR = 80
BASE_DEG = int(os.environ.get('BASE_DEG', '1'))  # 2: quadratic baseline per window (robustness)
LD_SHIFT = float(os.environ.get('LD_SHIFT', '0'))  # added to u1 (robustness)
rr = (np.arange(NR) + 0.5) / NR
dr = 1.0 / NR

def blocked(z, k, u1, u2):
    mu = np.sqrt(1 - rr ** 2)
    I = 1 - u1 * (1 - mu) - u2 * (1 - mu) ** 2
    w = I * 2 * np.pi * rr * dr
    out = np.zeros_like(z)
    m = z < 1 + k
    if not m.any():
        return out
    zz = z[m][:, None]
    with np.errstate(divide='ignore', invalid='ignore'):
        c = (rr[None, :] ** 2 + zz ** 2 - k ** 2) / (2 * rr[None, :] * zz)
    f = np.arccos(np.clip(np.nan_to_num(c, nan=-2.0, posinf=2.0, neginf=-2.0), -1, 1)) / np.pi
    f = np.where(zz == 0, (rr[None, :] < k).astype(float), f)
    out[m] = (f * w).sum(1) / w.sum()
    return out

def ld(teff):
    T = [3500, 4000, 4500, 5000, 5500, 6000, 6500, 7000, 8000]
    U1 = [0.30, 0.48, 0.47, 0.42, 0.36, 0.31, 0.27, 0.23, 0.18]
    U2 = [0.32, 0.17, 0.17, 0.19, 0.22, 0.24, 0.26, 0.29, 0.30]
    t = min(max(teff, T[0]), T[-1])
    return float(np.interp(t, T, U1)) + LD_SHIFT, float(np.interp(t, T, U2))

def r_ms(m):
    return m ** 0.8 if m < 1 else m ** 0.57

def t_ms(m):
    return 5772 * (m ** 0.55 if m < 1 else m ** 0.5)

def planck(T, lam=800e-9):
    return 1.0 / (math.exp(6.626e-34 * 2.998e8 / (lam * 1.381e-23 * T)) - 1)

def teff_from(dirn):
    for g in glob.glob(os.path.join(dirn, '**/*gaia.json'), recursive=True) + glob.glob(os.path.join(dirn, '..', 'gaia.json')):
        try:
            s = json.load(open(g)).get('src', [])
            if s and s[0].get('teff_gspphot'):
                return float(s[0]['teff_gspphot'])
            if s and s[0].get('bp_rp'):
                x = float(s[0]['bp_rp'])
                return 8000 / (x + 1.0) + 1800  # rough colour-temperature
        except Exception:
            pass
    return None

def find_dir(tic, source):
    base = os.path.join(root, source.split('/')[0], source.split('/')[1])
    hits = glob.glob(os.path.join(base, '**', str(tic), 'raw-windows.csv'), recursive=True)
    return os.path.dirname(hits[0]) if hits else None

def load(dirn):
    W = list(csv.DictReader(open(os.path.join(dirn, 'raw-windows.csv'))))
    M = json.load(open(os.path.join(dirn, 'measurements.json')))
    ev = {(int(e['sector']), int(e['cycle'])): e for e in M.get('events', [])}
    dur = M.get('search_duration_days') or 0.1
    durs = [e.get('duration_days') for e in ev.values() if e.get('duration_days')]
    if durs:
        dur = float(np.median(durs))
    groups = {}
    for w in W:
        groups.setdefault((int(w['sector']), int(w['cycle'])), []).append((float(w['btjd']), float(w['normalized_raw_sap'])))
    T, F, C, S = [], [], [], []
    for key, pts in groups.items():
        e = ev.get(key)
        if not e or not e.get('mid_btjd'):
            continue
        t = np.array([p[0] for p in pts]); f = np.array([p[1] for p in pts])
        ok = np.isfinite(f)
        t, f = t[ok], f[ok]
        dt = t - float(e['mid_btjd'])
        oot = np.abs(dt) > 0.8 * dur
        if oot.sum() < 8 or (np.abs(dt) < 0.4 * dur).sum() < 2 or (dt[oot] < 0).sum() < 3 or (dt[oot] > 0).sum() < 3:
            continue
        keep = np.abs(dt) < 3.0 * dur
        p = np.polyfit(dt[oot], f[oot], BASE_DEG)
        base = np.polyval(p, dt)
        fn = f / base
        sc = 1.4826 * np.median(np.abs(fn[oot] - np.median(fn[oot])))
        cad = float(e.get('cadence_days') or np.median(np.diff(t)))
        dt, fn = dt[keep], fn[keep]
        T.append(dt); F.append(fn); C.append(np.full(dt.size, cad)); S.append(np.full(dt.size, max(sc, 1e-5)))
    if not T:
        return None
    t, f, c, s = np.concatenate(T), np.concatenate(F), np.concatenate(C), np.concatenate(S)
    # bin the stack, per cadence, in steps of max(duration/40, cadence/3); the bin width joins the exposure
    Tb, Fb, Cb, Sb = [], [], [], []
    for cv in np.unique(np.round(c, 5)):
        m = np.round(c, 5) == cv
        w = max(dur / 40, cv / 3)
        idx = np.floor(t[m] / w).astype(int)
        wt = 1 / s[m] ** 2
        for i in np.unique(idx):
            j = idx == i
            W = wt[j].sum()
            Tb.append((t[m][j] * wt[j]).sum() / W); Fb.append((f[m][j] * wt[j]).sum() / W)
            Sb.append(1 / math.sqrt(W)); Cb.append(math.sqrt(cv ** 2 + w ** 2))
    return np.array(Tb), np.array(Fb), np.array(Cb), np.array(Sb), dur, len(T)

SUB = np.linspace(-0.4, 0.4, 5)

def model(p, t, cad, u1, u2):
    k, b, lnv, D, t0 = p
    v = math.exp(lnv)
    out = np.ones_like(t)
    near = np.abs(v * (t - t0)) < 1 + k + v * cad
    if not near.any():
        return out
    tt = (t[near][:, None] + SUB[None, :] * cad[near][:, None]) - t0
    z = np.sqrt(b ** 2 + (v * tt) ** 2).ravel()
    out[near] = 1 - D * blocked(z, k, u1, u2).reshape(tt.shape).mean(1)
    return out

def fit(t, f, cad, s, u1, u2, lnv0, prior, dur, depth):
    def res(p):
        r = (f - model(p, t, cad, u1, u2)) / s
        if prior:
            r = np.append(r, (p[2] - lnv0) / 0.15)
        return r
    best = None
    k0 = max(math.sqrt(max(depth, 1e-4)), 0.03)
    for kk in (k0, 2.0 * k0):
        for bb in (0.2, 0.8):
            for DD in (1.0, 0.5):
                x0 = [kk, bb, lnv0, DD, 0.0]
                lo = [0.01, 0.0, lnv0 - 3, 0.005, -0.3 * dur]
                hi = [2.0, 2.5, lnv0 + 3, 1.0, 0.3 * dur]
                x0 = [min(max(a, l + 1e-6), h - 1e-6) for a, l, h in zip(x0, lo, hi)]
                try:
                    r = least_squares(res, x0, bounds=(lo, hi), x_scale=[0.05, 0.1, 0.1, 0.1, 0.002], max_nfev=150)
                except Exception:
                    continue
                if best is None or r.cost < best.cost:
                    best = r
    return best

def profile_D(t, f, cad, s, u1, u2, lnv0, prior, p_best, dur):
    """chi2 profile over D (k, b, v, t0 refitted, warm-started outward from the best fit) -> 95% range."""
    chi_best = 2 * least_cost(t, f, cad, s, u1, u2, lnv0, prior, p_best)
    grid = np.array([0.03, 0.05, 0.07, 0.1, 0.14, 0.2, 0.28, 0.4, 0.55, 0.7, 0.85, 1.0])
    out = {}
    for direction in (grid[grid < p_best[3]][::-1], grid[grid >= p_best[3]]):
        q = [p_best[0], p_best[1], p_best[2], p_best[4]]
        Dprev = p_best[3]
        for D in direction:
            def res(qq):
                p = [qq[0], qq[1], qq[2], D, qq[3]]
                r = (f - model(p, t, cad, u1, u2)) / s
                if prior:
                    r = np.append(r, (qq[2] - lnv0) / 0.15)
                return r
            starts = [[min(1.99, max(0.011, q[0] * math.sqrt(Dprev / D))), q[1], q[2], q[3]], q]
            best = None
            for x0 in starts:
                x0 = [min(max(x0[0], 0.011), 1.99), min(max(x0[1], 0), 2.49), x0[2], x0[3]]
                try:
                    r = least_squares(res, x0, bounds=([0.01, 0, lnv0 - 3, -0.3 * dur], [2.0, 2.5, lnv0 + 3, 0.3 * dur]),
                                      x_scale=[0.05, 0.1, 0.1, 0.002], max_nfev=80)
                except Exception:
                    continue
                if best is None or r.cost < best.cost:
                    best = r
            out[D] = 2 * best.cost - chi_best
            q = list(best.x); Dprev = D
            if out[D] > 30:
                break
    out[p_best[3]] = 0.0
    D = np.array(sorted(out)); c = np.array([max(out[x], 0.0) for x in D])
    ib = int(np.argmin(np.abs(D - p_best[3])))
    lo = D[0]
    for i in range(ib, 0, -1):
        if c[i - 1] >= 3.84:
            lo = D[i - 1] + (3.84 - c[i - 1]) / (c[i] - c[i - 1]) * (D[i] - D[i - 1]); break
    hi = D[-1]
    for i in range(ib, len(D) - 1):
        if c[i + 1] >= 3.84:
            hi = D[i] + (3.84 - c[i]) / (c[i + 1] - c[i]) * (D[i + 1] - D[i]); break
    return float(lo), float(hi), D, c

def least_cost(t, f, cad, s, u1, u2, lnv0, prior, p):
    r = (f - model(p, t, cad, u1, u2)) / s
    if prior:
        r = np.append(r, (p[2] - lnv0) / 0.15)
    return 0.5 * float((r ** 2).sum())

def one(args):
    r, k, d = args
    tic = r['tic']
    L = load(d)
    if L is None:
        return None
    t, f, cad, s, dur, nwin = L
    P = float(r['P']); e = float(r['e']); esw = float(k['esinw'])
    m1 = float(r['m1']); m2 = float(r['m2']); r1 = float(r['r1'])
    teff = teff_from(d) or 5500
    u1, u2 = ld(teff)
    a = (m1 + m2) ** (1 / 3) * (P / 365.25) ** (2 / 3) * 215.03  # Rsun
    v0 = 2 * math.pi / P * a / r1 * (1 + esw) / math.sqrt(max(1 - e * e, 1e-6))
    depth = float(r['depth_ppt']) / 1000
    b = fit(t, f, cad, s, u1, u2, math.log(v0), True, dur, depth)
    if b is None:
        return None
    nfree = t.size - 5
    red = max(1.0, 2 * b.cost / nfree)
    s2 = s * math.sqrt(red)  # red noise and spots: errors scaled to the best fit
    x = b.x
    lo, hi = profile_D(t, f, cad, s2, u1, u2, math.log(v0), True, x, dur)[:2]
    bf = fit(t, f, cad, s2, u1, u2, math.log(v0), False, dur, depth)
    xf = bf.x if bf is not None else x
    r2 = r_ms(m2)
    l21 = (r2 / r1) ** 2 * planck(t_ms(m2)) / planck(teff)
    Dms = 1 / (1 + l21)
    # how well the shape alone fixes D: depth-only fit width relative to the data
    row = dict(review_id=r['review_id'], tic=tic, tier=r['tier'], P=P, e=e, esinw=esw, teff=round(teff), r1=r1, m1=m1, m2=m2,
               n_windows=nwin, n_pts=t.size, depth_tab_ppt=r['depth_ppt'], red_chi2=round(red, 2),
               k=round(x[0], 4), b=round(x[1], 3), v_over_host=round(math.exp(x[2]) / v0, 3), D=round(x[3], 3),
               D_lo95=round(lo, 3), D_hi95=round(hi, 3),
               k_free=round(xf[0], 4), b_free=round(xf[1], 3), v_free_over_host=round(math.exp(xf[2]) / v0, 3), D_free=round(xf[3], 3),
               R2_shape=round(x[0] * r1, 3), R2_ms=round(r2, 3), D_ms=round(Dms, 3),
               source=os.path.relpath(d, root))
    print(row['review_id'], row['tier'], 'k', row['k'], 'b', row['b'], 'D', row['D'], (row['D_lo95'], row['D_hi95']), 'Dms', row['D_ms'],
          'v/host', row['v_over_host'], 'free', row['D_free'], row['v_free_over_host'], flush=True)
    return row

def main():
    from multiprocessing import Pool
    cs = {r['tic']: r for r in csv.DictReader(open(os.path.join(gg, 'companion-size.csv')))}
    ck = {r['tic']: r for r in csv.DictReader(open(os.path.join(gg, 'conjunction-kind.csv')))}
    only = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else None
    jobs = []
    for tic, r in cs.items():
        if only and r['review_id'] not in only:
            continue
        k = ck.get(tic)
        if not k or k['kind'] != '0':
            continue
        d = find_dir(tic, r['source'])
        if d:
            jobs.append((r, k, d))
    with Pool(4) as pool:
        rows = [x for x in pool.map(one, jobs, chunksize=1) if x]
    rows.sort(key=lambda x: (x['review_id'][0], int(x['review_id'][1:])))
    tag = os.environ.get('SHAPE_TAG', '')
    out = os.path.join(here, ('eclipse-shape' + tag + '.csv') if not only else 'eclipse-shape-subset.csv')
    with open(out, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()), lineterminator='\n')
        w.writeheader(); w.writerows(rows)

if __name__ == '__main__':
    main()
