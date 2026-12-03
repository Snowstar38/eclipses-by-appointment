"""Gaia DR4 two-body orbits of three more timing tertiaries (R1253, R1125, R968) put into their eclipse times, and
R1125's DR4 epoch velocities fitted on the same orbit.

For each system the DR4 period, eccentricity, argument of periastron and periastron time (triples/dr4-batch2-orbits.csv;
t_periastron counts from J2017.5 = BTJD 936.875) fix the shape of the light-travel delay
    delay(t) = A (1 - e cos E) sin(nu + omega),
and the eclipse times are fitted with a linear ephemeris (plus a secondary offset where secondaries are timed) and the
signed amplitude A. The periastron time is then scanned, and a free eccentric orbit is fitted for comparison.
Eclipse times: R1253, the 76 primaries of triples/r1253-events.csv (TESS-SPOC, QLP for sectors 83-84; 0.3-min floor);
R1125, sector means (weighted, one product per sector, preferring SPOC) of timing/both-eclipses-retime-events.csv with
a 0.3-min floor; R968, the sector means of timing/etv-sweep-candidates.csv (decimal years turned into BTJD; 0.2-min floor).
R1125 RVs (triples/dr4-epoch-rv/R1125.csv, BTJD = obs_time_rv - 1802.5): the spectrum is the eclipsing pair's primary,
so the velocities carry the 2.4687-d orbit (phase free, on the TESS period) and the outer orbit; K3 is fitted on DR4's
outer orbit. A joint fit then ties the timing amplitude and K3 to one orbit of the pair (K3 = 2 pi A c / P sqrt(1-e^2)),
with and without DR4's elements as Gaussian priors, and with and without a quadratic term in the eclipse times.
Needs numpy, pandas, scipy. Run from the repository root:
  python3 reviews/duet-findings/triples/dr4_batch2_timing.py > reviews/duet-findings/triples/dr4-batch2-timing-output.txt"""
import numpy as np, pandas as pd
from scipy.optimize import least_squares
D = 'reviews/duet-findings/'
REF = 936.875
AU_S = 499.004784
C_KMS = 299792.458
orb = pd.read_csv(D + 'triples/dr4-batch2-orbits.csv')


def kep(t, P, e, tp):
    M = 2 * np.pi * (t - tp) / P; E = M.copy()
    for _ in range(80):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return E, nu


def delay(t, P, e, w, tp):
    E, nu = kep(t, P, e, tp); return (1 - e * np.cos(E)) * np.sin(nu + w)


def vel(t, P, e, w, tp):
    E, nu = kep(t, P, e, tp); return np.cos(nu + w) + e * np.cos(w)


def lsq(cols, y, er):
    A = np.vstack(cols).T; W = 1 / er
    c, *_ = np.linalg.lstsq(A * W[:, None], y * W, rcond=None)
    return c, np.sum(((y - A @ c) / er) ** 2), np.linalg.inv((A * W[:, None]).T @ (A * W[:, None]))


def elements(rid, kind):
    o = orb[(orb.review_id == rid) & (orb.solution_type == kind)].iloc[0]
    return o, o.period_d, o.eccentricity, np.radians(o.arg_periastron_deg), REF + o.t_periastron_gaia_d


def data(rid):
    if rid == 'R1253':
        a = pd.read_csv(D + 'triples/r1253-events.csv'); a = a[(a.kind == 'pri') & ((a['product'] == 'tess-spoc') | (a.sector > 80))]
        return a.btjd.values, a.oc.values, np.hypot(a.err_d.values * 1440, 0.3), np.zeros(len(a))
    if rid == 'R1125':
        a = pd.read_csv(D + 'timing/both-eclipses-retime-events.csv'); a = a[a.review_id == 'R1125'].copy()
        a['r'] = a['product'].map({'spoc': 0, 'tess-spoc': 1, 'qlp': 2}); a = a[a.r == a.groupby('sector').r.transform('min')]
        rows = []
        for (s, k), h in a.groupby(['sector', 'eclipse']):
            w = h.err_min.values ** -2
            rows.append((h.btjd.mean(), np.average(h.oc_min, weights=w), max(h.oc_min.std() / np.sqrt(len(h)), w.sum() ** -0.5), k == 'sec'))
        g = np.array(rows, dtype=float)
        return g[:, 0], g[:, 1], np.hypot(g[:, 2], 0.3), g[:, 3]
    if rid == 'R968':
        d = pd.read_csv(D + 'timing/etv-sweep-candidates.csv'); d = d[d.review_id == 'R968']
        tb = (d.year.values - 2014.9363) * 365.25
        return (np.r_[tb, tb], np.r_[d.pri_oc_min.values, d.sec_oc_min.values],
                np.hypot(np.r_[d.pri_err_min.values, d.sec_err_min.values], 0.2), np.r_[np.zeros(len(tb)), np.ones(len(tb))])


def basecols(t, sec):
    b = [np.ones_like(t), (t - t.mean()) / 365.25]
    return b + ([sec] if 0 < sec.sum() < len(sec) else [])


def free_fit(t, y, er, base, P0, tp0):
    best = None
    for P in np.arange(0.6, 2.01, 0.1) * P0:
        for e in (0.1, 0.3, 0.5, 0.7):
            for w in np.radians(np.arange(0, 360, 45)):
                for tp in tp0 + np.linspace(0, P, 8, endpoint=False):
                    ch = lsq(base + [delay(t, P, e, w, tp) / 60], y, er)[1]
                    if best is None or ch < best[0]:
                        best = (ch, P, e, w, tp)

    def f(p):
        sh = delay(t, *p) / 60; c = lsq(base + [sh], y, er)[0]
        return (y - np.vstack(base + [sh]).T @ c) / er
    r = least_squares(f, best[1:], bounds=([0.3 * P0, 0, -10, tp0 - 5 * P0], [4 * P0, 0.95, 20, tp0 + 5 * P0]))
    A = lsq(base + [delay(t, *r.x) / 60], y, er)[0][-1]
    return np.sum(r.fun ** 2), r.x, A


for rid, kind in [('R1253', 'Orbital'), ('R1125', 'Orbital'), ('R968', 'SB1')]:
    o, P, e, w, tp = elements(rid, kind)
    t, y, er, sec = data(rid); base = basecols(t, sec)
    _, chl, _ = lsq(base, y, er)
    c, ch, C = lsq(base + [delay(t, P, e, w, tp) / 60], y, er); dof = len(t) - len(base) - 1
    sA = np.sqrt(C[-1, -1] * max(1, ch / dof))
    phot = o.semi_major_axis_mas / o.parallax_mas if np.isfinite(o.semi_major_axis_mas) else np.nan
    print(f'{rid}: DR4 {kind} P {P:.1f} +- {o.period_err_d:.1f} d, e {e:.3f}, omega {np.degrees(w):.1f} deg, periastron BTJD {tp:.1f} +- '
          f'{o.t_periastron_err_d:.1f}, significance {o.significance:.1f}' + (f', i {o.inclination_deg:.1f} deg, photocentre {phot:.3f} au '
          f'(a0 sin i {phot * np.sin(np.radians(o.inclination_deg)):.3f} au)' if np.isfinite(phot) else '') +
          (f', K {o.k1_kms:.1f} km/s (a1 sin i {o.k1_kms * P * 86400 * np.sqrt(1 - e * e) / 2 / np.pi / 1.495978707e8:.2f} au)' if np.isfinite(o.k1_kms) else ''))
    print(f'   {len(t)} times ({int(sec.sum())} secondaries), BTJD {t.min():.0f}-{t.max():.0f}: line chi2 {chl:.0f}; DR4 orbit, amplitude free: '
          f'chi2 {ch:.1f} for {dof}, A {c[-1]:+.0f} +- {sA:.0f} s ({abs(c[-1]) / AU_S:.2f} au)')
    scan = [(d, lsq(base + [delay(t, P, e, w, tp + d) / 60], y, er)) for d in np.arange(-0.25 * P, 0.25 * P + 1, P / 100)]
    db, (cb, chb, _) = min(scan, key=lambda x: x[1][1])
    print(f'   periastron scanned over +-P/4: best shift {db:+.0f} d, chi2 {chb:.1f}, A {cb[-1]:+.0f} s; at shifts '
          + ', '.join(f'{d:+.0f} d {lsq(base + [delay(t, P, e, w, tp + d) / 60], y, er)[1]:.0f}' for d in (-200, -100, -50, 50, 100, 200)))
    chf, xf, Af = free_fit(t, y, er, base, P, tp)
    print(f'   free eccentric orbit: P {xf[0]:.0f} d, e {xf[1]:.2f}, omega {np.degrees(xf[2]) % 360:.0f} deg, periastron BTJD {xf[3]:.0f}, '
          f'A {Af:+.0f} s ({abs(Af) / AU_S:.2f} au): chi2 {chf:.1f}')
    if rid != 'R1125':
        continue
    rv = pd.read_csv(D + 'triples/dr4-epoch-rv/R1125.csv'); rv = rv[rv.rv_validity_flag.astype(str).str.lower() == 'true']
    tr, v, ev = rv.obs_time_rv.values - 1802.5, rv.radial_velocity.values, rv.radial_velocity_error.values
    P1, T1 = 2.468699, 1.545643            # TESS primary-eclipse ephemeris (timing/ltt-candidates-events.csv)
    ph = 2 * np.pi * (tr - T1) / P1; inner = [np.ones_like(tr), np.sin(ph), np.cos(ph)]
    ci, chi_in, _ = lsq(inner, v, ev)
    print(f'   RVs ({len(v)} valid, BTJD {tr.min():.0f}-{tr.max():.0f}): inner orbit alone sin {ci[1]:+.1f}, cos {ci[2]:+.1f} km/s '
          f'(negative sine: the measured star recedes before primary eclipse, i.e. it is the eclipsed primary), chi2 {chi_in:.0f} for {len(v) - 3}')
    cr, chr_, Cr = lsq(inner + [vel(tr, P, e, w, tp)], v, ev); dofr = len(v) - 4; sK = np.sqrt(Cr[-1, -1] * chr_ / dofr)
    a12K = abs(cr[-1]) * P * 86400 * np.sqrt(1 - e * e) / 2 / np.pi / 1.495978707e8
    print(f'   + DR4 outer orbit: K3 {cr[-1]:+.2f} +- {sK:.2f} km/s, chi2 {chr_:.1f} for {dofr} (pair a12 sin i {a12K:.2f} au, a light-travel '
          f'semi-amplitude of {a12K * AU_S:.0f} s); periastron scanned: ' +
          ', '.join(f'{d:+d} d {lsq(inner + [vel(tr, P, e, w, tp + d)], v, ev)[1]:.0f}' for d in (-300, -200, -100, 0, 100, 200, 300)))
    yr = (tr - tr.mean()) / 365.25; cs, chs, Cs = lsq(inner + [vel(tr, P, e, w, tp), yr], v, ev)
    print(f'   + a linear RV trend: {cs[-1]:+.2f} +- {np.sqrt(Cs[-1, -1] * chs / (len(v) - 5)):.2f} km/s/yr (K3 {cs[-2]:+.2f}), chi2 {chs:.1f}')
    rvs = np.sqrt(chr_ / dofr)
    cq, chq, _ = lsq(base + [((t - t.mean()) / 365.25) ** 2], y - (np.sign(cr[-1]) * a12K * AU_S) * delay(t, P, e, w, tp) / 60, er)
    print(f'   eclipse times with DR4\'s orbit and the RV amplitude fixed ({np.sign(cr[-1]) * a12K * AU_S:+.0f} s, no orbital parameter free): '
          f'linear ephemeris chi2 {lsq(base, y - np.sign(cr[-1]) * a12K * AU_S * delay(t, P, e, w, tp) / 60, er)[1]:.1f} for {len(t) - len(base)}; '
          f'plus a quadratic term {cq[-1]:+.3f} min/yr^2, chi2 {chq:.1f} for {len(t) - len(base) - 1}')

    def joint(p, prior, quad):
        Pp, ee, ww, tq, A = p
        cols = base + ([((t - t.mean()) / 365.25) ** 2] if quad else [])
        rt = y - A * delay(t, Pp, ee, ww, tq) / 60; ct = lsq(cols, rt, er)[0]
        K = 2 * np.pi * A * C_KMS / (Pp * 86400 * np.sqrt(1 - ee * ee))
        rr = v - K * vel(tr, Pp, ee, ww, tq); cc = lsq(inner, rr, ev)[0]
        out = [(rt - np.vstack(cols).T @ ct) / er, (rr - np.vstack(inner).T @ cc) / ev / rvs]
        if prior:
            out.append(np.array([(Pp - P) / o.period_err_d, (ee - e) / o.eccentricity_err,
                                 (ww - w) / np.radians(o.arg_periastron_err_deg), (tq - tp) / o.t_periastron_err_d]))
        return np.concatenate(out)
    print(f'   joint timing + RV fit, one orbit for the pair (RV errors scaled by {rvs:.2f}):')
    for prior in (True, False):
        for quad in (False, True):
            best = None
            for Ps in (0.9 * P, P, 1.1 * P, 1.25 * P):
                for d in (-300, -150, 0, 150):
                    r = least_squares(joint, [Ps, e, w, tp + d, -400], args=(prior, quad),
                                      bounds=([0.5 * P, 0, -10, tp - 3000, -3000], [3 * P, 0.9, 20, tp + 3000, 3000]))
                    if best is None or r.cost < best.cost:
                        best = r
            f = joint(best.x, prior, quad); nt = len(t)
            print(f'     {"DR4 priors" if prior else "no priors "}, {"quadratic" if quad else "no quadratic"}: P {best.x[0]:.0f} d, e {best.x[1]:.2f}, '
                  f'omega {np.degrees(best.x[2]) % 360:.0f} deg, periastron {best.x[3] - tp:+.0f} d from DR4\'s, A {best.x[4]:+.0f} s; '
                  f'chi2 timing {np.sum(f[:nt] ** 2):.1f} ({nt}), RV {np.sum(f[nt:nt + len(v)] ** 2):.1f} ({len(v)})'
                  + (f', priors {np.sum(f[nt + len(v):] ** 2):.1f} (4)' if prior else ''))
    a12 = 0.77 / np.sin(np.radians(o.inclination_deg))
    for m12 in (1.6, 1.8):
        m3 = 0.3
        for _ in range(100):
            m3 = (a12 / ((P / 365.25) ** (2 / 3))) * (m12 + m3) ** (2 / 3)
        print(f'   with a12 sin i 0.77 au at i {o.inclination_deg:.1f} deg (a12 {a12:.2f} au) and a {m12} Msun pair: m3 {m3:.2f} Msun')
