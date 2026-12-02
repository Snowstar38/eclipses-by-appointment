"""Gaia DR3 astrometric (Orbital) outer orbits of accepted eclipsers, tested against TESS eclipse times: R1549's
eclipses jump at every periastron of Gaia's 276-d orbit, R1243's swing on Gaia's 1020-d orbit, R1678's are open.

Systems: every R source with an Orbital solution in reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_two_body_orbit.csv
not already timed in this catalogue (R1842, R1850, R1003, R755 have entries of their own). Times: every TESS sector on
MAST's public bucket, eclipse by eclipse, with timing/ruwe_all_sectors.py (best product per sector, outlier clip as
sector_means). Formal per-eclipse errors; each fit's reduced chi2 is printed and scales its parameter errors.

Light travel: the photocentre orbit's z (A, B, F, G; omega ambiguous by 180 deg, so the sign is free) gives the shape;
a free signed scale s multiplies the photocentre's own light-travel amplitude (a0 / parallax) sin i / c, with Gaia's P,
T_p and e refitted within Gaia's errors. |s| > 1 when a luminous tertiary shrinks the photocentre orbit.
Dynamical delay: the leading coplanar-order term of Borkovits et al. (2003, 2016),
  delay = A (nu2 - M2 + e2 sin nu2),  A = (1 / 2 pi) (m3 / M123) (P1^2 / P2) (1 - e2^2)^(-3/2) (1 - 1.5 sin^2 i_m),
fitted with and without Gaia's P2, T_p, e2 as priors; |1 - 1.5 sin^2 i_m| <= 1 gives m3 / M123 >= the printed value.
Orientation: the outer orbits' inclinations from A, B, F, G for all 16 R-source outer orbits in the census (Orbital
and AstroSpectroSB1 whose period is not the eclipse period), against isotropic orbits and against pure-noise
Thiele-Innes constants.

Needs numpy, pandas, scipy, astropy. Run from the repository root (network: stpubdata):
  python3 reviews/duet-findings/triples/orbital_timing.py > reviews/duet-findings/triples/orbital-timing-output.txt
Writes triples/orbital-timing-events.csv."""
import os, sys, csv, io, contextlib
import numpy as np, pandas as pd
from scipy.optimize import least_squares
from scipy.stats import binom
sys.path.insert(0, 'reviews/duet-findings/timing')
import ruwe_all_sectors as R

NSS = 'reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_two_body_orbit.csv'
RV = 'reviews/2026-12-01-opus-dr3-rv-census/dr3-rv-all.csv'
AU_D = 499.004784 / 86400
SYS = {'R1549': (256514937, 5.3288728), 'R1243': (158619708, 0.6708), 'R1271': (242946328, 6.072678),
       'R1646': (79317673, 12.3384248), 'R1678': (297650480, 9.338235), 'R1066': (82169845, 2.031913),
       'R952': (143021460, 6.359076), 'R692': (184398115, 21.07564044)}
nss = list(csv.DictReader(open(NSS))); rv = {x['review_id']: x for x in csv.DictReader(open(RV))}
orb = {x['review_id']: x for x in nss if x['nss_solution_type'] == 'Orbital'}


def el(A, B, F, G):
    u = (A * A + B * B + F * F + G * G) / 2; v = A * G - B * F; a = np.sqrt(u + np.sqrt((u + v) * (u - v)))
    wpO = np.arctan2(B - F, A + G); wmO = np.arctan2(-B - F, A - G)
    return a, np.arccos(np.clip(v / a**2, -1, 1)), (wpO + wmO) / 2


def anomalies(t, P, Tp, e):
    M = np.atleast_1d(2 * np.pi * (t - Tp) / P); M = (M + np.pi) % (2 * np.pi) - np.pi; E = M.copy()
    for _ in range(80):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return M, 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))


def z_over_a(t, P, Tp, e, w):
    _, nu = anomalies(t, P, Tp, e); return (1 - e * e) / (1 + e * np.cos(nu)) * np.sin(nu + w)


def sawtooth(t, P, Tp, e):
    M, nu = anomalies(t, P, Tp, e); return nu - M + e * np.sin(nu)


def wls(X, y, w):
    c, *_ = np.linalg.lstsq(X * np.sqrt(w)[:, None], y * np.sqrt(w), rcond=None); r = y - X @ c
    return c, np.sum(w * r * r), r


def clip(ev):
    e = ev[ev.best].copy(); keep = np.ones(len(e), bool)
    for _, g in e.groupby(['sector', 'kind']):
        med = np.median(g.oc_min); sc = 1.4826 * np.median(np.abs(g.oc_min - med))
        keep[e.index.get_indexer(g.index)] = np.abs(g.oc_min - med) < 5 * max(sc, np.median(g.err_min))
    return e[keep]


def X_slopes(e):
    grp = (e.sector.astype(str) + e.kind).values
    return np.array([e.cycle.values.astype(float)] + [(grp == g).astype(float) for g in sorted(set(grp))]).T


def X_lin(e):
    """one linear ephemeris, plus a per-sector secondary-minus-primary offset (+-d/2) where secondaries are timed"""
    t = e.btjd.values; cols = [np.ones_like(t), e.cycle.values.astype(float)]
    if (e.kind == 'sec').any():
        sgn = np.where(e.kind == 'sec', 0.5, -0.5)
        cols += [sgn * (e.sector.values == s) for s in sorted(e.sector.unique()) if ((e.sector == s) & (e.kind == 'sec')).any() and ((e.sector == s) & (e.kind == 'pri')).any()]
    return np.array(cols).T


def gaia(rid):
    x = orb[rid]; g = lambda k: float(x[k]); s = lambda k: float(x[k + '_error'])
    a0, i, w = el(g('a_thiele_innes'), g('b_thiele_innes'), g('f_thiele_innes'), g('g_thiele_innes'))
    pri = np.array([g('period'), 389.0 + g('t_periastron'), g('eccentricity')])
    sig = np.array([s('period'), s('t_periastron'), s('eccentricity')])
    return a0, i, w, g('parallax'), pri, sig, g('significance')


def fit_shape(e, X, w2, shape, pri, sig, starts, prior=True):
    t = e.btjd.values; y = e.oc_min.values / 1440
    mod = lambda q: wls(X, y - q[3] * shape(t, q[0], q[1], np.clip(q[2], 0, 0.95)), w2)[2]
    best = None
    for q0 in starts:
        f = (lambda q: np.r_[mod(q) * np.sqrt(w2), (q[:3] - pri) / sig]) if prior else (lambda q: mod(q) * np.sqrt(w2))
        L = least_squares(f, q0, x_scale=np.r_[sig, abs(q0[3]) + 1e-3])
        if best is None or L.cost < best.cost: best = L
    q = best.x; cov = np.linalg.inv(best.jac.T @ best.jac); chi = np.sum(mod(q)**2 * w2)
    return q, cov, chi


allev = []
print("Timing of the untimed R sources with a Gaia DR3 Orbital outer orbit")
for rid, (tic, P0) in SYS.items():
    a0, i, om, plx, pri, sig, sgf = gaia(rid)
    R.CACHE = os.path.join(os.path.expanduser('~/.cache/eba-tess'), 'orb-' + rid)
    with contextlib.redirect_stdout(io.StringIO()):
        ev, eph = R.run(rid, tic, P0, sec_min=8, durs=(0.02, 0.03, 0.04, 0.06, 0.1, 0.15) if P0 < 1 else (0.06, 0.1, 0.15, 0.22, 0.3))
    amp = a0 / plx * np.sin(i) * AU_D * 1440
    print(f"\n{rid} TIC {tic}: eclipses P {eph['P']:.6f} d (tabled {P0}); Gaia Orbital P {pri[0]:.1f} ± {sig[0]:.1f} d, e {pri[2]:.3f} ± {sig[2]:.3f}, "
          f"T_p {pri[1]:.1f} ± {sig[1]:.1f} BTJD, i {np.degrees(i):.1f} deg, photocentre {a0:.3f} mas = {a0 / plx:.3f} au (significance {sgf:.1f}); "
          f"photocentre light-travel semi-amplitude {amp:.1f} min; P2/P1 {pri[0] / eph['P']:.0f}")
    sm = R.sector_means(ev)
    pr = sm[sm.kind == 'pri']
    print(f"   {len(sm.sector.unique())} sectors; primaries' sector means (min): " + ', '.join(f"s{r.sector} {r.oc_min:+.1f}±{r.err_min:.1f}" for r in pr.itertuples()))
    e = clip(ev); e['review_id'] = rid; allev.append(e)
    if rid == 'R1243':   # equal eclipses at 2P (ledger): the secondary set at P is noise; time the eclipses only
        e = e[e.kind == 'pri']
    t = e.btjd.values; y = e.oc_min.values / 1440; w = 1 / e.err_d.values**2
    w2 = w
    if e.sector.nunique() < 4:
        print(f"   untested: {e.sector.nunique()} sectors"); continue
    X = X_lin(e); _, chi0, _ = wls(X, y, w2); dof = len(y) - X.shape[1]
    lt = lambda tt, P, Tp, ee: amp / 1440 * z_over_a(tt, P, Tp, ee, om)
    starts = [np.r_[P, Tp, pri[2], s0] for P in pri[0] + sig[0] * np.linspace(-2, 2, 9) for Tp in pri[1] + np.linspace(-0.5, 0.5, 12, endpoint=False) * pri[0] for s0 in (-2, 2)]
    q, cov, chi = fit_shape(e, X, w2, lt, pri, sig, starts)
    red = chi / (dof - 4); cov = cov * max(red, 1)
    print(f"   linear ephemeris chi2 {chi0:.0f} for {len(y)} eclipses ({dof} dof, formal errors); light travel on Gaia's orbit (elements as priors): "
          f"chi2 {chi:.0f} (reduced {red:.1f}), s = {q[3]:+.2f} ± {np.sqrt(cov[3, 3]):.2f}, P {q[0]:.0f}, T_p {q[1]:.0f}, e {q[2]:.2f} "
          f"(moved {((q[:3] - pri) / sig).round(1).tolist()} sigma)")
    if rid == 'R1243':
        a12 = abs(q[3]) * a0 / plx
        for M12 in (1.5, 2.0, 2.5):
            fm = a12**3 / (q[0] / 365.25)**2; m3 = 1.0
            for _ in range(200): m3 = (fm * (M12 + m3)**2)**(1 / 3)
            print(f"      pair's orbit a12 sin i {a12:.2f} au, f(m3) {fm:.2f} Msun: m3 {m3:.2f} Msun for a {M12} Msun pair")
    if rid == 'R1549':
        P1 = eph['P']
        for prior in (True, False):
            starts = [np.array([pri[0], pri[1], pri[2], A0]) for A0 in (0.01, -0.01)] if prior else \
                     [np.array([P2, Tp, pri[2], A0]) for P2 in np.arange(200, 420, 10) for Tp in np.linspace(pri[1], pri[1] + P2, 5, endpoint=False) for A0 in (0.01, -0.01)]
            q, cov, chi = fit_shape(e, X, w2, sawtooth, pri, sig, starts, prior=prior)
            red = chi / (len(y) - X.shape[1] - 4); cov = cov * max(red, 1)
            A = q[3]; frac = abs(A) * 2 * np.pi * q[0] / P1**2 * (1 - q[2]**2)**1.5
            print(f"   dynamical delay, Gaia's elements {'as priors' if prior else 'free'}: chi2 {chi:.0f} (reduced {red:.1f}); P2 {q[0]:.1f} ± {np.sqrt(cov[0, 0]):.1f} d, "
                  f"T_p {q[1]:.1f} ± {np.sqrt(cov[1, 1]):.1f} (+ n P2), e2 {q[2]:.3f} ± {np.sqrt(cov[2, 2]):.3f}, A {A * 1440:+.1f} ± {np.sqrt(cov[3, 3]) * 1440:.1f} min "
                  f"-> m3/M123 >= {frac:.2f}")
            if rid == 'R1549' and not prior:
                M, nu = anomalies(t, q[0], q[1], q[2])
                ph = ((t - q[1]) / q[0]) % 1
                res = wls(X, y - A * sawtooth(t, q[0], q[1], q[2]), w2)[2] * 1440
                print("   residual rms by outer phase (min): " + ', '.join(f"{a:.1f}-{a + 0.1:.1f} {np.sqrt(np.mean(res[(ph >= a) & (ph < a + 0.1)]**2)):.1f}" for a in np.arange(0, 1, 0.1) if ((ph >= a) & (ph < a + 0.1)).any()))
                # Mardling & Aarseth (2001) stability for q_out = m3 / M12 0.8-1.0
                for qo in (0.8, 1.0):
                    lim = 2.8 * (1 + qo)**0.4 * (1 + q[2])**0.4 * (1 - q[2])**-1.2
                    print(f"   stability (q_out {qo}): a_out/a_in {(q[0] / P1)**(2 / 3) * ((1 + qo))**(1 / 3):.1f} against Mardling-Aarseth limit {lim:.1f}")

# orientation of the outer orbits
print("\nOuter-orbit inclinations (all R-source outer orbits in the census):")
incs = []
for x in nss:
    rid = x['review_id']
    if rid not in rv or not rv[rid]['eclipse_period_d']: continue
    if x['nss_solution_type'] not in ('Orbital', 'AstroSpectroSB1'): continue
    if abs(float(x['period']) / float(rv[rid]['eclipse_period_d']) - 1) < 0.05: continue
    a0, i, w = el(*[float(x[k + '_thiele_innes']) for k in 'abfg'])
    incs.append((rid, x['nss_solution_type'], np.degrees(i), float(x['significance'])))
for r in incs: print(f"   {r[0]:6s} {r[1]:16s} i {r[2]:6.1f}  |90 - i| {abs(90 - r[2]):5.1f}  significance {r[3]:.1f}")
n = len(incs); k = sum(abs(90 - r[2]) < 6 for r in incs)
rng = np.random.default_rng(0); A, B, F, G = rng.normal(size=(4, 400000)); _, ii, _ = el(A, B, F, G)
pn = np.mean(np.abs(90 - np.degrees(ii)) < 6); pi_ = np.sin(np.radians(6))
print(f"   {k} of {n} within 6 deg of edge-on; isotropic orbits give {pi_:.3f} each (P(>= {k}) = {binom.sf(k - 1, n, pi_):.1e}), "
      f"pure-noise Thiele-Innes constants {pn:.3f} (P = {binom.sf(k - 1, n, pn):.1e})")
pd.concat(allev)[['review_id', 'sector', 'product', 'kind', 'cycle', 'btjd', 'err_d', 'oc_min', 'err_min']].to_csv('reviews/duet-findings/triples/orbital-timing-events.csv', index=False, float_format='%.6f')
