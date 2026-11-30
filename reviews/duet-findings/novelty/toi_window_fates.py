"""What became of the three TESS eclipsing binaries at Gaia's period that sit inside the search's windows
(TOI-586.01 = TIC 131979339, TOI-2008.01 = TIC 70887357, TOI-2544.01 = TIC 341419787), and whether TOI-2008's two
TESS dips are Gaia's orbit.

1. Fates, from files already in the repository: the main search's best-event z
   (reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv), the reconciliation revisit register
   (reviews/2026-11-05-baseline-reconciliation/C57/batch-shared/REVISIT-REGISTER.csv), and the period-free review
   (period-free-review.csv).
2. TOI-2008: QLP SAP_FLUX and TESS-SPOC PDCSAP_FLUX for sectors 5 and 32 (the only sectors either product has)
   from MAST's public AWS bucket, cached in ~/.cache/eba-tess. Each dip gets a trapezoid (centre, depth, total
   duration, ingress) on a quadratic baseline over +-1 d; the centre error is from the fit covariance with the
   residual scatter.
3. Gaia DR3 SB1 (corr_vec from reviews/2026-11-05-next100/shared-catalogues/gaia_nss.csv): predicted conjunctions
   A and B at both dips, sigma by linear propagation of the full covariance and by 50,000 draws (each draw's time
   wrapped to the nominal cycle, since conjunction B lies 8 deg of true anomaly from periastron); the joint chi2 of
   both dips. The same file's OrbitalTargetedSearchValidated row gives Gaia's astrometric period and, from the
   Thiele-Innes constants, its inclination.
4. Geometry: separations at the two conjunctions for the TIC radius and Gaia's minimum companion mass.
5. The two dips fitted jointly (one centre per sector, a quadratic baseline per light curve, each light curve
   weighted by its own residual rms) with two uniform discs moving at the orbital speed of conjunction B:
   an occultation (the companion behind the primary, its light L2 free) and a transit (the companion in front
   of a linearly limb-darkened primary, u = 0.55), with the impact parameter free, for M1 1.2 and 1.5 Msun and
   R2 0.30-0.45 Rsun. The companion's TESS light share is from blackbodies over 600-1000 nm.
Needs numpy, scipy, astropy. Run from the repository root:
  python3 reviews/duet-findings/novelty/toi_window_fates.py > reviews/duet-findings/novelty/toi-window-fates-output.txt
"""
import csv, math, os, sys, urllib.request
import numpy as np
from scipy.optimize import curve_fit
from astropy.io import fits

sys.path.insert(0, 'reviews/duet-findings/gaia-errors')
import window_covariance as W

TICS = {131979339: 'TOI-586.01', 70887357: 'TOI-2008.01', 341419787: 'TOI-2544.01'}
CACHE = os.path.expanduser('~/.cache/eba-tess')
S3 = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/'
SRC = '5096613016130459136'


def rows(path, key, vals):
    with open(path, newline='') as f:
        return [r for r in csv.DictReader(f) if r.get(key) in vals]


def fates():
    v = {str(t) for t in TICS}
    ms = {r['tic']: r for r in rows('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv', 'tic', v)}
    rv = {r['tic']: r for r in rows('reviews/2026-11-05-baseline-reconciliation/C57/batch-shared/REVISIT-REGISTER.csv', 'tic', v)}
    pf = {r['tic']: r for r in rows('period-free-review.csv', 'tic', v)}
    print('1. Fates')
    for t, name in TICS.items():
        t = str(t); m = ms.get(t, {}); r = rv.get(t); p = pf.get(t)
        print(f'{name} TIC {t}: main search {m.get("n_windows", "?")} windows, best-event z {m.get("z") or "not recorded"}')
        if r:
            print(f'   revisit register: cohort {r["cohort"]}, P {float(r["P_P"]):.5f} d, z {float(r["P_z"]):.2f}, triage {r["triage_disposition"]}')
        else:
            print('   revisit register: no row')
        if p:
            print(f'   period-free review {p["sample_id"]}: {p["physical_verdict"]}, {p["novelty_status"]}, {p["proposal_disposition"]}'
                  + (f', P {p["period_days"]} d, depth {p["depth_ppt"]} ppt' if p['period_days'] else ''))
        else:
            print('   period-free review: no row')
    print()


def lc(s, kind):
    if kind == 'QLP':
        f = f'hlsp_qlp_tess_ffi_s{s:04d}-0000000070887357_tess_v01_llc.fits'
        url = f'{S3}qlp/s{s:04d}/0000/0000/7088/7357/{f}'; col = 'SAP_FLUX'
    else:
        f = f'hlsp_tess-spoc_tess_phot_0000000070887357-s{s:04d}_tess_v1_lc.fits'
        url = f'{S3}tess-spoc/s{s:04d}/target/0000/0000/7088/7357/{f}'; col = 'PDCSAP_FLUX'
    p = os.path.join(CACHE, f)
    if not os.path.exists(p):
        os.makedirs(CACHE, exist_ok=True); urllib.request.urlretrieve(url, p)
    d = fits.open(p)[1].data
    m = np.isfinite(d['TIME']) & np.isfinite(d[col]) & (d['QUALITY'] == 0)
    t = np.array(d['TIME'][m], float); y = np.array(d[col][m], float)
    return t, y / np.median(y) - 1


def trap(t, tc, dep, T, tau, c0, c1, c2):
    x = np.abs(t - tc); h = T / 2; tau = np.clip(tau, 1e-3, h)
    f = np.where(x < h - tau, 1.0, np.where(x < h, (h - x) / tau, 0.0))
    return c0 + c1 * (t - tc) + c2 * (t - tc) ** 2 - dep * f


def fit_dip(t, y, guess):
    sel = np.abs(t - guess) < 1.0; t, y = t[sel], y[sel]
    p0 = [guess, 3e-3, 0.28, 0.12, 0, 0, 0]
    p, C = curve_fit(trap, t, y, p0=p0, bounds=([guess - 0.3, 0, 0.05, 0.005, -1, -1, -1], [guess + 0.3, 0.05, 0.8, 0.4, 1, 1, 1]), maxfev=20000)
    r = y - trap(t, *p); s = np.std(r, ddof=7)
    # centre error from a chi2 scan with the other parameters refitted (robust against the trapezoid's corners)
    grid = np.linspace(p[0] - 0.02, p[0] + 0.02, 81); chi = []
    for g in grid:
        f = lambda tt, dep, T, tau, c0, c1, c2: trap(tt, g, dep, T, tau, c0, c1, c2)
        q, _ = curve_fit(f, t, y, p0=p[1:], bounds=([0, 0.05, 0.005, -1, -1, -1], [0.05, 0.8, 0.4, 1, 1, 1]), maxfev=20000)
        chi.append(np.sum((y - f(t, *q)) ** 2) / s ** 2)
    chi = np.array(chi) - min(chi); ok = grid[chi <= 1]
    return p, (ok.max() - ok.min()) / 2, s, len(t)


def gaia():
    with open('reviews/2026-11-05-next100/shared-catalogues/gaia_nss.csv', newline='') as f:
        g = [r for r in csv.DictReader(f) if r['source_id'] == SRC]
    return [r for r in g if r['nss_solution_type'] == 'SB1'][0], [r for r in g if r['nss_solution_type'] != 'SB1'][0]


def thiele_innes(r):
    A, B, F, G = (float(r[k]) for k in ('a_thiele_innes', 'b_thiele_innes', 'f_thiele_innes', 'g_thiele_innes'))
    p = math.hypot(A + G, B - F); m = math.hypot(A - G, B + F)
    return math.degrees(math.acos((p - m) / (p + m))), (p + m) / 2


def main():
    fates()
    print('2. TOI-2008 dips (trapezoid on a quadratic baseline, +-1 d)')
    dips = {}
    for s, guess in ((5, 1454.34), (32, 2178.17)):
        for kind in ('QLP', 'TESS-SPOC'):
            t, y = lc(s, kind)
            p, e, rms, n = fit_dip(t, y, guess)
            dips.setdefault(s, []).append((p[0], e))
            print(f'   s{s:2d} {kind:9s} n {n:3d}  T_mid {p[0]:.4f} +- {e:.4f} d  depth {p[1]*1e3:.2f} ppt  total {p[2]*24:.2f} h  ingress {p[3]*24:.2f} h  rms {rms*1e3:.2f} ppt')
    T = {}
    for s, v in dips.items():
        w = np.array([1 / e ** 2 for _, e in v]); x = np.array([t for t, _ in v])
        T[s] = (np.sum(w * x) / np.sum(w), np.sum(w) ** -0.5)
        print(f'   s{s:2d} mean T_mid {T[s][0]:.4f} +- {T[s][1]:.4f} (QLP - TESS-SPOC {v[0][0]-v[1][0]:+.4f} d)')
    sep = T[32][0] - T[5][0]
    print(f'   separation {sep:.4f} d; cycle counts within 3 sigma of Gaia SB1 P:', end=' ')
    sb1, ast = gaia(); v, err, C = W.orbit(sb1)
    ns = [n for n in range(5, 40) if abs(sep / n - v[0]) < 3 * err[0]]
    print(ns, '->', ', '.join(f'{sep/n:.4f} d' for n in ns))
    print()
    print('3. Gaia DR3 SB1: P %.5f +- %.5f d, e %.3f +- %.3f, omega %.1f +- %.1f deg' % (v[0], err[0], v[1], err[1], math.degrees(v[2]), math.degrees(err[2])))
    tm = [T[5][0], T[32][0]]
    for k, name in ((0, 'A'), (1, 'B')):
        for tt in tm:
            c = round((tt - W.conj(v, k)) / v[0]); sf, si = W.sigmas(v, err, C, k, c)
            print(f'   conjunction {name}, cycle {c}: predicted {W.t_at(v, k, c):.3f}, dip - predicted {tt - W.t_at(v, k, c):+7.3f} d, sigma {sf:.3f} (independent {si:.3f}), z {(tt - W.t_at(v, k, c)) / sf:+.2f}')
    rng = np.random.default_rng(1); X = rng.multivariate_normal(v, np.outer(err, err) * C, 50000)
    X[:, 1] = np.clip(X[:, 1], 0, 0.99)
    c1 = round((tm[0] - W.conj(v, 1)) / v[0]); c2 = c1 + round(sep / v[0])
    nom = np.array([W.t_at(v, 1, c1), W.t_at(v, 1, c2)])
    D = np.array([[W.t_at(x, 1, c1), W.t_at(x, 1, c2)] for x in X]) - nom
    D -= np.round(D / X[:, :1]) * X[:, :1]
    S = np.cov(D.T); d = np.array(tm) - nom - D.mean(0); chi2 = d @ np.linalg.solve(S, d)
    print(f'   draws (conjunction B, cycles {c1} and {c2}): sigma {np.sqrt(S[0,0]):.3f} and {np.sqrt(S[1,1]):.3f} d, correlation {S[0,1]/np.sqrt(S[0,0]*S[1,1]):.3f}; joint chi2 {chi2:.2f} for 2, p {math.exp(-chi2/2):.3f}')
    print(f'   period from the dips {sep/round(sep/v[0]):.4f} d: {(sep/round(sep/v[0]) - v[0]) / err[0]:+.2f} sigma from SB1')
    inc, a0 = thiele_innes(ast)
    Pa, ePa = float(ast['period']), float(ast['period_error'])
    print(f'   astrometric ({ast["nss_solution_type"]}): P {Pa:.3f} +- {ePa:.3f} d ({(sep/round(sep/v[0]) - Pa)/ePa:+.2f} sigma from the dips), e {float(ast["eccentricity"]):.2f} +- {float(ast["eccentricity_error"]):.2f}, '
          f'photocentre a0 {a0:.2f} mas, inclination {inc:.1f} deg')
    rr = rng.normal([float(ast[k]) for k in ('a_thiele_innes', 'b_thiele_innes', 'f_thiele_innes', 'g_thiele_innes')],
                    [float(ast[k + '_error']) for k in ('a_thiele_innes', 'b_thiele_innes', 'f_thiele_innes', 'g_thiele_innes')], (20000, 4))
    ii = []
    for A, B, F, G in rr:
        p = math.hypot(A + G, B - F); m = math.hypot(A - G, B + F); ii.append(math.degrees(math.acos((p - m) / (p + m))))
    ii = np.abs(90 - np.array(ii))
    print(f'   |90 - i| from the Thiele-Innes errors (no correlations): median {np.median(ii):.1f}, 68% {np.percentile(ii, 68):.1f}, 95% {np.percentile(ii, 95):.1f} deg')
    print()
    # geometry: TIC R1 and Gaia's minimum M2 from yield/main-search-yield.csv
    y = rows('reviews/duet-findings/yield/main-search-yield.csv', 'tic', {'70887357'})[0]
    R1, M2 = float(y['R1']), float(y['M2'])
    print('4. Geometry (TIC R1 %.2f Rsun, Gaia minimum M2 %.2f Msun, R2 ~ M2 in solar units)' % (R1, M2))
    for M1 in (1.2, 1.5):
        a = (M1 + M2) ** (1 / 3) * (v[0] / 365.25) ** (2 / 3) * 215.03
        e, w = v[1], v[2]
        rA = a * (1 - e * e) / (1 + e * math.cos(math.pi / 2 - w)); rB = a * (1 - e * e) / (1 + e * math.cos(3 * math.pi / 2 - w))
        vt = 2 * math.pi * a / v[0] * (1 + e * math.cos(3 * math.pi / 2 - w)) / math.sqrt(1 - e * e)
        lim = R1 + M2
        print(f'   M1 {M1}: a {a:.1f} Rsun, separation at A {rA:.1f}, at B {rB:.1f} (ratio {rB/rA:.3f}); eclipse at B needs i > {math.degrees(math.acos(lim/rB)):.2f} deg, '
              f'at A i > {math.degrees(math.acos(lim/rA)):.2f}; a grazing chord at B (b = R1) lasts {2*math.sqrt(lim**2-R1**2)/vt*24:.1f} h, a central one {2*lim/vt*24:.1f} h')
    print()
    discs()


def overlap(d, R, r):
    d = np.abs(d); A = np.zeros_like(d)
    full = d <= R - r; A[full] = np.pi * r * r
    part = (d < R + r) & ~full; dd = d[part]
    a1 = np.arccos(np.clip((dd ** 2 + r * r - R * R) / (2 * dd * r), -1, 1)); a2 = np.arccos(np.clip((dd ** 2 + R * R - r * r) / (2 * dd * R), -1, 1))
    A[part] = r * r * a1 + R * R * a2 - 0.5 * np.sqrt(np.clip((-dd + r + R) * (dd + r - R) * (dd - r + R) * (dd + r + R), 0, None))
    return A


def discs():
    from scipy.optimize import least_squares
    data = []
    for s, g in ((5, 1454.337), (32, 2178.169)):
        for k in ('QLP', 'TESS-SPOC'):
            t, y = lc(s, k); m = np.abs(t - g) < 1.0
            p, _, rms, _ = fit_dip(t, y, g)
            data.append((t[m], y[m], rms))
    def resid(p, R1, R2, vt, occ):
        L2, b = p[0], p[1]; out = []
        for j, (t, y, rms) in enumerate(data):
            tc = p[2 + (0 if j < 2 else 1)]; c = p[4 + 3 * j:7 + 3 * j]
            d = np.sqrt(b * b + (vt * (t - tc)) ** 2)
            if occ:
                f = L2 * overlap(d, R1, R2) / (np.pi * R2 * R2)
            else:
                mu = np.sqrt(np.clip(1 - (np.minimum(d, R1) / R1) ** 2, 0, 1))
                f = overlap(d, R1, R2) / (np.pi * R1 * R1) * (1 - 0.55 * (1 - mu)) / (1 - 0.55 / 3)
            out.append((y - (c[0] + c[1] * (t - tc) + c[2] * (t - tc) ** 2 - f)) / rms)
        return np.concatenate(out)
    y = rows('reviews/duet-findings/yield/main-search-yield.csv', 'tic', {'70887357'})[0]
    R1, M2 = float(y['R1']), float(y['M2'])
    sb1, _ = gaia(); v, _, _ = W.orbit(sb1); P, e, w = v[0], v[1], v[2]
    n = sum(len(d[0]) for d in data)
    print(f'5. Disc models of the two dips ({n} points, 4 light curves, 18 parameters)')
    for M1 in (1.2, 1.5):
        a = (M1 + M2) ** (1 / 3) * (P / 365.25) ** (2 / 3) * 215.03
        rA = a * (1 - e * e) / (1 + e * math.cos(math.pi / 2 - w)); rB = a * (1 - e * e) / (1 + e * math.cos(3 * math.pi / 2 - w))
        vt = 2 * math.pi * a / P * (1 + e * math.cos(3 * math.pi / 2 - w)) / math.sqrt(1 - e * e)
        for R2 in (0.30, 0.36, 0.45):
            res = {}
            for occ in (True, False):
                best = None
                for b0 in np.linspace(0.3, R1 + R2 - 0.01, 14):
                    p0 = [0.003, b0, 1454.337, 2178.169] + [0, 0, 0] * 4
                    r = least_squares(resid, p0, args=(R1, R2, vt, occ), bounds=([0, 0, 1454.2, 2178.0] + [-1] * 12, [0.05, R1 + R2, 1454.5, 2178.3] + [1] * 12))
                    if best is None or r.cost < best.cost: best = r
                res[occ] = best
            o = res[True].x; chiO = 2 * res[True].cost; chiT = 2 * res[False].cost
            print(f'   M1 {M1} R2 {R2:.2f}: occultation chi2 {chiO:.0f}, L2 {o[0]*1e3:.2f} ppt, b_B {o[1]:.2f} Rsun ({o[1]/R1:.2f} R1), i {math.degrees(math.acos(o[1]/rB)):.2f} deg, '
                  f'b_A {o[1]*rA/rB:.2f} Rsun against R1+R2 {R1+R2:.2f}; transit chi2 {chiT:.0f} (b {res[False].x[1]:.2f}); delta chi2 {chiT-chiO:.0f}')
    lam = np.linspace(600e-9, 1000e-9, 400)
    pl = lambda T: np.trapezoid(1 / lam ** 5 / (np.exp(0.0143877735 / (lam * T)) - 1), lam)
    for T1 in (5600, 5900):
        print(f'   companion TESS light share, primary {T1} K and {R1:.2f} Rsun: ' + ', '.join(
            f'{R2:.2f} Rsun {T2} K {1e3*(R2/R1)**2*pl(T2)/pl(T1):.1f} ppt' for R2, T2 in ((0.36, 3400), (0.45, 3550), (0.55, 3750))))


if __name__ == '__main__':
    main()
