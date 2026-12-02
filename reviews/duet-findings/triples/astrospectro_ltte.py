"""R994 and R954: Gaia DR3 AstroSpectroSB1 outer orbits (330 and 337 d) seen again in the eclipse times, as the light
travel of a faint, massive eclipsing pair round a brighter single star.

Gaia's orbit is of the bright star (its RVs and photocentre): C, H (au) give a1 sin i and omega_1, A, B, F, G (mas) the
photocentre and i. Neither 330-d orbit is the eclipse period, and the bright star's epoch RVs (rv_amplitude_robust
46 and 49 km/s) leave no room for the 0.37-d or 1.23-d orbit (>= 100 km/s), so the bright star is the outer body
and the eclipsing pair (mass M2) orbits it. The pair's light-travel delay is then fixed by Gaia except for k = M1/M2:
    delay = -k (a1 sin i) [(1 - e^2)/(1 + e cos nu)] sin(nu + omega_1) / c.
Eclipse times: every TESS sector on MAST's public bucket, timed per eclipse with timing/ruwe_all_sectors.py (best
product per sector; per-sector outlier clip as sector_means). Two models for the times besides the outer orbit:
  full    one linear ephemeris, plus a per-sector secondary-minus-primary offset (+-d/2, spots);
  slopes  one period and a free offset for every sector and eclipse kind, so only the drift inside each sector
          (the pair's radial velocity, v/c) tests the orbit.
Errors are scaled so the no-orbit model has reduced chi2 1. The fit frees k and Gaia's P, T_p, e, C, H with Gaia's
errors as priors (correlations ignored). Dynamical masses: a1 = a1 sin i / sin i (i from A, B, F, G, +-1.5 deg),
M1 + M2 = (a1 (1 + k))^3 / P^2, M2 = (M1 + M2) / (1 + k). Light: the pair's share from the photocentre,
beta = (1 - a0/a1) / (1 + k), and from the eclipses with triples/third_light_survey.py's method.

Needs numpy, pandas, scipy, astropy. Run from the repository root (network: stpubdata):
  python3 reviews/duet-findings/triples/astrospectro_ltte.py > reviews/duet-findings/triples/astrospectro-ltte-output.txt
Writes triples/astrospectro-ltte-events.csv."""
import os, sys, csv, io, contextlib
import numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.path.insert(0, 'reviews/duet-findings/timing'); sys.path.insert(0, 'reviews/duet-findings/triples')
import ruwe_all_sectors as R

NSS = 'reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_two_body_orbit.csv'
RV = 'reviews/2026-12-01-opus-dr3-rv-census/dr3-rv-all.csv'
OUT = 'reviews/duet-findings/triples/'
SYS = {'R994': (231628804, 0.367879), 'R954': (192928030, 1.230368)}
AU_D = 499.004784 / 86400
rows = {x['review_id']: x for x in csv.DictReader(open(NSS))}
rv = {x['review_id']: x for x in csv.DictReader(open(RV))}


def thiele(A, B, F, G):
    u = (A * A + B * B + F * F + G * G) / 2; v = A * G - B * F
    a = np.sqrt(u + np.sqrt((u + v) * (u - v)))
    return a, np.degrees(np.arccos(np.clip(v / a**2, -1, 1)))


def z_over_a(t, P, Tp, e, w):
    M = np.atleast_1d(2 * np.pi * (t - Tp) / P) % (2 * np.pi); E = M.copy()
    for _ in range(60):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return (1 - e * e) / (1 + e * np.cos(nu)) * np.sin(nu + w)


def wls(X, y, w):
    c, *_ = np.linalg.lstsq(X * np.sqrt(w)[:, None], y * np.sqrt(w), rcond=None)
    r = y - X @ c
    return c, np.sum(w * r * r), r


def clip(ev):
    e = ev[ev.best].copy(); keep = np.ones(len(e), bool)
    for _, g in e.groupby(['sector', 'kind']):
        med = np.median(g.oc_min); sc = 1.4826 * np.median(np.abs(g.oc_min - med))
        keep[e.index.get_indexer(g.index)] = np.abs(g.oc_min - med) < 5 * max(sc, np.median(g.err_min))
    return e[keep]


def design(e, mode):
    t = e.btjd.values
    if mode == 'slopes':
        grp = (e.sector.astype(str) + e.kind).values
        return np.array([e.cycle.values.astype(float)] + [(grp == g).astype(float) for g in sorted(set(grp))]).T
    sgn = np.where(e.kind == 'sec', 0.5, -0.5)
    return np.array([np.ones_like(t), e.cycle.values.astype(float)] + [sgn * (e.sector.values == s) for s in sorted(e.sector.unique())]).T


def fit(rid, e, mode):
    x = rows[rid]; g = lambda k: float(x[k]); s = lambda k: float(x[k + '_error'])
    a0, inc = thiele(g('a_thiele_innes'), g('b_thiele_innes'), g('f_thiele_innes'), g('g_thiele_innes'))
    t = e.btjd.values; y = e.oc_min.values / 1440; w = 1 / e.err_d.values**2; X = design(e, mode)
    _, chi0, _ = wls(X, y, w); f = chi0 / (len(y) - X.shape[1]); w2 = w / f; _, chi0, _ = wls(X, y, w2)
    pri = np.array([g('period'), 389.0 + g('t_periastron'), g('eccentricity'), g('c_thiele_innes'), g('h_thiele_innes')])
    sig = np.array([s('period'), s('t_periastron'), s('eccentricity'), s('c_thiele_innes'), s('h_thiele_innes')])
    delay = lambda q, tt: -q[5] * np.hypot(q[3], q[4]) * z_over_a(tt, q[0], q[1], q[2], np.arctan2(q[3], q[4])) * AU_D
    model = lambda q: wls(X, y - delay(q, t), w2)[2]
    L = least_squares(lambda q: np.r_[model(q) * np.sqrt(w2), (q[:5] - pri) / sig], np.r_[pri, 1.0], x_scale=np.r_[sig, 0.1])
    q = L.x; cov = np.linalg.inv(L.jac.T @ L.jac); chi = np.sum(model(q)**2 * w2)
    # fixed Gaia orbit at k = 1 for reference: dchi2 of the bare prediction
    rng = np.random.default_rng(2); Q = rng.multivariate_normal(q, cov, 20000); ii = np.radians(rng.normal(inc, 1.5, 20000))
    a1 = np.hypot(Q[:, 3], Q[:, 4]) / np.sin(ii); k = Q[:, 5]; Mt = (a1 * (1 + k))**3 / (Q[:, 0] / 365.25)**2
    M2 = Mt / (1 + k); M1 = Mt - M2
    beta = (1 - a0 / g('parallax') / a1) / (1 + k)
    return dict(q=q, cov=cov, chi0=chi0, chi=chi, f=f, n=len(y), M1=M1, M2=M2, Mt=Mt, beta=beta, delay=delay, a0=a0, inc=inc, w2=w2, X=X)


def pc(v, d=2):
    p = np.percentile(v, [16, 50, 84]); return f"{p[1]:.{d}f} ({p[0]:.{d}f}-{p[2]:.{d}f})"


allev = []
for rid, (tic, P0) in SYS.items():
    x = rows[rid]; g = lambda k: float(x[k])
    a0, inc = thiele(g('a_thiele_innes'), g('b_thiele_innes'), g('f_thiele_innes'), g('g_thiele_innes'))
    a1si = np.hypot(g('c_thiele_innes'), g('h_thiele_innes'))
    plx = g('parallax'); G = float(rv[rid]['phot_g_mean_mag'])
    print(f"\n{rid} TIC {tic}: eclipse period {P0} d; Gaia DR3 AstroSpectroSB1 P {g('period'):.2f} ± {float(x['period_error']):.2f} d, "
          f"e {g('eccentricity'):.3f}, T_p BTJD {389 + g('t_periastron'):.2f}, omega_1 {np.degrees(np.arctan2(g('c_thiele_innes'), g('h_thiele_innes'))) % 360:.1f} deg, "
          f"i {inc:.1f} deg; a1 sin i {a1si:.3f} au (RVs), photocentre {a0:.3f} mas = {a0 / plx:.3f} au; parallax {plx:.3f} mas, "
          f"G {G:.2f} (M_G {G - 5 * np.log10(100 / plx):.2f}), BP-RP {float(rv[rid]['bp_rp']):.2f}; epoch-RV robust amplitude {float(rv[rid]['rv_amplitude_robust']):.1f} km/s, "
          f"outer orbit alone 2K = {2 * 2 * np.pi * a1si * 4.7406 / (g('period') / 365.25) / np.sqrt(1 - g('eccentricity')**2):.1f} km/s")
    R.CACHE = os.path.join(os.path.expanduser('~/.cache/eba-tess'), 'as-' + rid)
    with contextlib.redirect_stdout(io.StringIO()):
        ev, eph = R.run(rid, tic, P0, sec_min=8, durs=(0.02, 0.03, 0.04, 0.06, 0.1, 0.15))
    print(f"   eclipses: P {eph['P']:.7f} d, T0 {eph['t0']:.5f} BTJD, secondary at phase {eph['sec_phase']:.4f}")
    sm = R.sector_means(ev)
    for sct, gg in sm.groupby('sector'):
        print(f"   s{sct:3d} " + ', '.join(f"{r.kind} {r.oc_min:+6.2f} ± {r.err_min:4.2f} ({r.n}, {r.product})" for r in gg.itertuples()))
    e = clip(ev); e['review_id'] = rid; allev.append(e)
    res = {}
    for mode in ('full', 'slopes'):
        r = fit(rid, e, mode); res[mode] = r; q, cov = r['q'], r['cov']
        pri = [g('period'), 389 + g('t_periastron'), g('eccentricity'), g('c_thiele_innes'), g('h_thiele_innes')]
        sg = [float(x[k + '_error']) for k in ('period', 't_periastron', 'eccentricity', 'c_thiele_innes', 'h_thiele_innes')]
        print(f"   [{mode}] {r['n']} eclipses, errors x{np.sqrt(r['f']):.2f}: chi2 {r['chi0']:.0f} without the outer orbit, {r['chi']:.0f} with it "
              f"(dchi2 {r['chi'] - r['chi0']:+.0f}); k = M1/M2 = {q[5]:.2f} ± {np.sqrt(cov[5, 5]):.2f}; Gaia elements moved by "
              + ', '.join(f"{n} {(q[j] - pri[j]) / sg[j]:+.1f}" for j, n in enumerate(('P', 'T_p', 'e', 'C', 'H'))) + " sigma")
        print(f"      dynamical masses (16/50/84%): bright star {pc(r['M1'])}, eclipsing pair {pc(r['M2'])}, total {pc(r['Mt'])} Msun; "
              f"pair's G-band light from the photocentre {pc(r['beta'], 3)}")
    # within-sector drifts, observed against the slopes-model orbit
    r = res['slopes']; t = e.btjd.values; y = e.oc_min.values / 1440
    cfull, _, _ = wls(r['X'], y, r['w2'])
    d = r['delay'](r['q'], t); dg = r['delay'](np.r_[r['q'][:5], 1.0], t)
    for sct in sorted(e.sector.unique()):
        m = e.sector.values == sct; tt = t[m] - t[m].mean()
        Xs = np.c_[tt, e.kind.values[m] == 'pri', e.kind.values[m] == 'sec'].astype(float)
        yy = y[m] - cfull[0] * e.cycle.values[m]
        cs, _, _ = wls(Xs, yy, r['w2'][m]); A = Xs * np.sqrt(r['w2'][m])[:, None]; cv = np.linalg.inv(A.T @ A)
        cd, _, _ = wls(Xs, d[m], np.ones(m.sum()))
        print(f"   s{sct:3d} {2000 + (t[m].mean() + 2457000 - 2451544.5) / 365.25:.2f}: drift {cs[0] * 1440 * 25:+5.2f} ± {np.sqrt(cv[0, 0]) * 1440 * 25:.2f} min per 25 d; "
              f"fitted orbit {cd[0] * 1440 * 25:+5.2f}")
    # forecast of the light-travel delay (relative to the delay's own mean) from the slopes fit
    tf = np.arange(4100, 4900, 20.0); df = r['delay'](r['q'], tf) * 1440
    rng = np.random.default_rng(3); Q = rng.multivariate_normal(r['q'], r['cov'], 2000)
    D = np.array([r['delay'](qq, tf) * 1440 for qq in Q])
    print("   light-travel delay 2026.3-2028.5 (min, relative to its orbit mean; 16-84%): " + '; '.join(
        f"{2000 + (tt + 2457000 - 2451544.5) / 365.25:.2f} {np.median(D[:, j]):+.1f} ({np.percentile(D[:, j], 16):+.1f}..{np.percentile(D[:, j], 84):+.1f})"
        for j, tt in enumerate(tf) if j % 4 == 0))

print("\nThird light from the eclipses (triples/third_light_survey.py's method):")
import third_light_survey as T
T.SYS['R994'] = (231628804, 0.3678741, 0.4975); T.EP['R994'] = 2048.342034
T.SYS['R954'] = (192928030, 1.2303667, 0.5); T.EP['R954'] = 2187.544225
for rid in SYS:
    T.run(rid)
pd.concat(allev)[['review_id', 'sector', 'product', 'kind', 'cycle', 'btjd', 'err_d', 'oc_min', 'err_min']].to_csv(OUT + 'astrospectro-ltte-events.csv', index=False, float_format='%.6f')
