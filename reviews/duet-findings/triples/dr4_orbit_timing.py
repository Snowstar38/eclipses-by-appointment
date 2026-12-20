"""Gaia DR4 outer orbits (2 December 2026) tested on the repository's TESS eclipse times. For each system the
DR4 period, eccentricity, argument of periastron and periastron time fix the shape of the light-travel delay,
    delay(t) = A (1 - e cos E) sin(nu + omega) / c,
and the eclipse times are fitted with a linear ephemeris (plus a free secondary offset) and A, signed and free.
A > 0 means the eclipsing pair moves as the body whose omega Gaia gives (for an AstroSpectroSB1 solution, the star
whose spectrum Gaia measured); A < 0 means the pair is its companion. For astrometry-only solutions omega carries
astrometry's 180-degree ambiguity, so only |A| and the fit quality count. Each system is also fitted with the
periastron time free and with the period free (DR4's e and omega kept), and with a free eccentric orbit started
from DR4's, to show how far the timing alone wants to move. Errors are scaled by the best fit's reduced chi2.
Input: triples/dr4-orbits.csv (DR4 nss_two_body_orbit rows, pulled by Earthshine from ESA's archive on release
day) and the eclipse-time files named in LOAD. Needs numpy, pandas, scipy. Run from the repository root:
  python3 reviews/duet-findings/triples/dr4_orbit_timing.py > reviews/duet-findings/triples/dr4-orbit-timing-output.txt"""
import numpy as np, pandas as pd
from scipy.optimize import least_squares
D = 'reviews/duet-findings/'
AU_S = 499.004784
REF = 936.875       # DR4 t_periastron counts from gaia_source.ref_epoch, J2017.5 = BTJD 936.875 (DR3: J2016.0)
orb = pd.read_csv(D + 'triples/dr4-orbits.csv').set_index('review_id')


def load(rid):
    if rid == 'R1850':
        a = pd.read_csv(D + 'expanded-search/r1850-all-sectors-times.csv')
        ffi = pd.read_csv(D + 'timing/ffi-times.csv'); ffi = ffi[ffi.rid == 'R1850']
        v = ffi[ffi.sector == 93].merge(a[(a.sector == 93) & (a.kind == 'pri')], on='cycle')
        off = ((v.t_mid_btjd - v.btjd) * 86400).mean() / 86400        # FFI profile vs template zero point
        n = ffi[ffi.sector == 100]
        t = np.r_[a.btjd.values, n.t_mid_btjd.values - off]; cyc = np.r_[a.cycle.values, n.cycle.values].astype(float)
        sec = np.r_[(a.kind == 'sec').values, np.zeros(len(n), bool)]; s = np.r_[a.err_d.values, n.err_s.values / 86400]
        return t, cyc, sec, s, 'r1850-all-sectors-times.csv + sector-100 FFI primaries (timing/ffi-times.csv)'
    if rid == 'R1842':
        a = pd.read_csv(D + 'expanded-search/r1842-all-sectors-times.csv')
        return a.btjd.values, a.cycle.values.astype(float), (a.kind == 'sec').values, a.err_d.values, 'r1842-all-sectors-times.csv'
    if rid == 'R1608':
        a = pd.read_csv(D + 'timing/ltt-candidates-events.csv'); a = a[(a.review_id == 'R1608') & a.best].copy()
        import sys; sys.path.insert(0, D + 'timing'); from time_offsets import correction_min   # QLP's sector-80 clock
        q = (a['product'] == 'qlp').values
        a.loc[q, 'btjd'] = a.btjd.values[q] - correction_min(a.sector.values[q], a.btjd.values[q], 283.2, 27.28, tic=str(a.tic.iloc[0])) / 1440
        return a.btjd.values, a.cycle.values.astype(float), (a.kind == 'sec').values, a.err_d.values, 'timing/ltt-candidates-events.csv'
    if rid == 'A95':
        a = pd.read_csv(D + 'triples/a95-events.csv')
        return a.t_btjd.values, a.cycle.values.astype(float), (a.kind == 's').values, a.err_d.values, 'triples/a95-events.csv'
    if rid in ('R625', 'R114'):
        a = pd.read_csv(D + 'timing/ruwe-all-sectors-events.csv'); a = a[(a.review_id == rid) & a.best]
        return a.btjd.values, a.cycle.values.astype(float), (a.kind == 'sec').values, a.err_d.values, 'timing/ruwe-all-sectors-events.csv'
    if rid == 'R417':
        a = pd.read_csv(D + 'triples/r417-times.csv')
        return a.btjd.values, a.cycle.values.astype(float), (a.eclipse == 'B').values, a.err_min.values / 1440, 'triples/r417-times.csv'
    if rid == 'R969':
        a = pd.read_csv(D + 'triples/r969-times.csv')
        return a.btjd.values, a.cycle.values.astype(float), (a.kind == 'sec').values, a.err_d.values, 'triples/r969-times.csv'


def shape(t, P, e, w, tp):
    M = 2 * np.pi * (t - tp) / P; E = M.copy()
    for _ in range(60):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return (1 - e * np.cos(E)) * np.sin(nu + w)


def linfit(t, cyc, sec, s, extra=()):
    c0 = cyc.mean()
    cols = [np.ones_like(t), cyc - c0] + ([sec.astype(float)] if 0 < sec.sum() < len(sec) else [np.zeros_like(t)])
    A = np.vstack(cols + [x / 86400 for x in extra]).T
    W = 1 / s; c, *_ = np.linalg.lstsq(A * W[:, None], t * W, rcond=None)
    r = (t - A @ c) * W; M = (A * W[:, None]).T @ (A * W[:, None])
    if not sec.any() or sec.all():
        M[2, 2] = 1.0                       # no secondaries: the unused offset column stays at zero
    C = np.linalg.inv(M)
    return np.sum(r ** 2), c, C


def run(rid):
    o = orb.loc[rid]; t, cyc, sec, s, src = load(rid)
    P, e, w, tp = o.period_d, o.eccentricity, np.radians(o.arg_periastron_deg), REF + o.t_periastron_gaia_d
    phot = o.semi_major_axis_mas / o.parallax_mas
    out = [f'{rid}: DR4 {o.solution_type} P {P:.2f} +- {o.period_err_d:.2f} d, e {e:.3f}, omega {o.arg_periastron_deg:.1f} deg, '
           f'periastron BTJD {tp:.1f} +- {o.t_periastron_err_d:.1f}, i {o.inclination_deg:.1f} deg, photocentre {phot:.3f} au']
    if np.isfinite(o.k1_kms):
        a1 = o.k1_kms * P * 86400 * np.sqrt(1 - e ** 2) / (2 * np.pi) / 1.495978707e8
        fm = 1.0361e-7 * o.k1_kms ** 3 * P * (1 - e ** 2) ** 1.5
        out.append(f'   spectroscopic star: a1 sin i {a1:.3f} au (light-travel semi-amplitude {a1 * AU_S:.0f} s), f(m) {fm:.3f} Msun')
    out.append(f'   {len(t)} eclipse times ({sec.sum()} secondaries), BTJD {t.min():.0f}-{t.max():.0f}, from {src}')
    c_lin = linfit(t, cyc, sec, s)[0]
    c_dr4, c, C = linfit(t, cyc, sec, s, [shape(t, P, e, w, tp)])
    best = [c_dr4, 'DR4 orbit']
    tps = np.linspace(tp - P / 2, tp + P / 2, 721); ct = np.array([linfit(t, cyc, sec, s, [shape(t, P, e, w, x)])[0] for x in tps])
    Ps = np.linspace(0.85 * P, 1.15 * P, 1201); cp = np.array([linfit(t, cyc, sec, s, [shape(t, x, e, w, tp + (x - P) * 0)])[0] for x in Ps])
    # free eccentric orbit, started from DR4 and from the best periastron
    def res(q):
        sh = shape(t, q[0], min(abs(q[1]), 0.95), q[2], q[3])
        return linfit(t, cyc, sec, s, [sh])[0]
    from scipy.optimize import minimize
    fr = min((minimize(res, x0, method='Nelder-Mead', options=dict(maxiter=4000, xatol=1e-4, fatol=1e-3))
              for x0 in ([P, e, w, tp], [P, e, w, tps[np.argmin(ct)]], [Ps[np.argmin(cp)], e, w, tp])), key=lambda r: r.fun)
    dof = len(t) - 7; red = max(fr.fun / dof, 1.0)
    out.append(f'   linear ephemeris: chi2 {c_lin:.0f} for {len(t) - 3}')
    out.append(f'   DR4 orbit fixed, amplitude free: chi2 {c_dr4:.0f} for {len(t) - 4}; A {c[3]:+.0f} +- {np.sqrt(C[3, 3] * red):.0f} s '
               f'({c[3] / AU_S:+.3f} au)')
    i = np.argmin(ct); x = linfit(t, cyc, sec, s, [shape(t, P, e, w, tps[i])])
    ok = tps[ct - ct.min() < 4 * red]
    out.append(f'   periastron free: best {tps[i]:.1f} ({tps[i] - tp:+.1f} d from DR4, {(tps[i] - tp) / o.t_periastron_err_d:+.1f} sigma of DR4), '
               f'range {ok.min() - tp:+.0f} to {ok.max() - tp:+.0f} d; chi2 {ct[i]:.0f}; A {x[1][3]:+.0f} s')
    j = np.argmin(cp); y = linfit(t, cyc, sec, s, [shape(t, Ps[j], e, w, tp)]); okp = Ps[cp - cp.min() < 4 * red]
    out.append(f'   period free (DR4 e, omega, periastron): best {Ps[j]:.1f} d ({(Ps[j] - P) / o.period_err_d:+.1f} sigma of DR4), '
               f'range {okp.min():.1f}-{okp.max():.1f}; chi2 {cp[j]:.0f}; A {y[1][3]:+.0f} s')
    q = fr.x.copy(); q[1] = min(abs(q[1]), 0.95); z = linfit(t, cyc, sec, s, [shape(t, q[0], q[1], q[2], q[3])])
    out.append(f'   free eccentric orbit: P {q[0]:.1f} d, e {q[1]:.3f}, omega {np.degrees(q[2]) % 360:.1f} deg, periastron {q[3]:.1f} '
               f'({(q[3] - tp + q[0] / 2) % q[0] - q[0] / 2:+.1f} d from DR4); A {z[1][3]:+.0f} s; chi2 {fr.fun:.0f} for {dof} '
               f'(DR4 orbit worse by {c_dr4 - fr.fun:.0f}, {(c_dr4 - fr.fun) / red:.0f} after scaling by {red:.2f})')
    return out


def m3_min(fm, sini, pairs=(1.0, 1.5, 2.0)):
    """Smallest tertiary mass for a mass function fm (Msun) at inclination sin i, for each inner-pair mass."""
    out = []
    for m12 in pairs:
        lo, hi = 1e-3, 50.0
        for _ in range(80):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if (m * sini) ** 3 / (m12 + m) ** 2 < fm else (lo, m)
        out.append(m)
    return out


def orbit(rid):
    o = orb.loc[rid]
    return o, o.period_d, o.eccentricity, np.radians(o.arg_periastron_deg), REF + o.t_periastron_gaia_d


def masses(rid, A):
    o, P, e, w, tp = orbit(rid); sini = np.sin(np.radians(o.inclination_deg))
    fm = (abs(A) / AU_S) ** 3 / (P / 365.25) ** 2
    return (f'   eclipsing pair: a12 sin i {abs(A) / AU_S:.3f} au, f(m3) {fm:.3f} Msun; m3 >= '
            + ', '.join(f'{m:.2f}' for m in m3_min(fm, sini)) + f' Msun for 1.0, 1.5, 2.0 Msun pairs (i {o.inclination_deg:.1f} deg)')


def chi_fixed(t, cyc, sec, s, model_s):
    """chi2 of a linear ephemeris (and secondary offset) after a fixed delay curve (s) is taken off."""
    return linfit(t - model_s / 86400, cyc, sec, s)[0]


def extras():
    L = ['Extra tests']
    # R969: the two assignments at the amplitudes DR4's own masses give
    o, P, e, w, tp = orbit('R969'); t, cyc, sec, s, _ = load('R969'); sh = shape(t, P, e, w, tp)
    a1 = o.k1_kms * P * 86400 * np.sqrt(1 - e ** 2) / (2 * np.pi) / 1.495978707e8
    m1, m2 = 0.9501675, 1.4537121                       # triples/dr4-masses.csv
    L.append(f'R969: pair as the spectroscopic star (A = +{a1 * AU_S:.0f} s): chi2 {chi_fixed(t, cyc, sec, s, a1 * AU_S * sh):.0f}; '
             f'pair as its companion of {m2:.2f} Msun (A = -{a1 * m1 / m2 * AU_S:.0f} s, DR4 masses): '
             f'chi2 {chi_fixed(t, cyc, sec, s, -a1 * m1 / m2 * AU_S * sh):.0f}; linear {linfit(t, cyc, sec, s)[0]:.0f} ({len(t)} times)')
    c, cc, C = linfit(t, cyc, sec, s, [sh]); L.append(masses('R969', cc[3]))
    # R1842: the companion's predicted amplitude, and where the period difference sits
    o, P, e, w, tp = orbit('R1842'); t, cyc, sec, s, _ = load('R1842'); sh = shape(t, P, e, w, tp)
    a1 = o.k1_kms * P * 86400 * np.sqrt(1 - e ** 2) / (2 * np.pi) / 1.495978707e8
    m1, m2 = 0.9434355, 1.1314651
    L.append(f'R1842: DR4 masses put the pair (the {m2:.2f} Msun companion, G flux ratio 0.054) on an orbit of '
             f'{a1 * m1 / m2:.3f} au: A = -{a1 * m1 / m2 * AU_S:.0f} s; chi2 {chi_fixed(t, cyc, sec, s, -a1 * m1 / m2 * AU_S * sh):.0f}')
    x = (t - 2900.0) / 400.0; y2021 = (t < 2600).astype(float)
    for lab, ex in (('DR4 orbit', [sh]), ('DR4 orbit + one offset for the 2021 sectors (s43-45)', [sh, y2021 * 86400]),
                    ('DR4 orbit + quadratic', [sh, x ** 2 * 86400]), ('DR4 orbit + quadratic + cubic', [sh, x ** 2 * 86400, x ** 3 * 86400])):
        c, cc, C = linfit(t, cyc, sec, s, ex); red = c / (len(t) - 3 - len(ex))
        more = ''
        if '2021' in lab:
            more = f'; offset {cc[4] * 86400:+.0f} +- {np.sqrt(C[4, 4] * red) * 86400:.0f} s'
        if lab == 'DR4 orbit + quadratic':
            Q = cc[4]; more = (f'; curvature {Q * 86400:+.0f} s per (400 d)^2, as dP/dt {2 * Q * 0.36586113 / 400 ** 2:.2e} d/d or a line-of-sight '
                               f'acceleration {abs(2 * Q * 86400 / 400 ** 2 / 86400 ** 2) * 2.99792458e8 * 3.15576e7 / 1e3:.2f} km/s per year')
        L.append(f'   {lab}: chi2 {c:.0f} for {len(t) - 3 - len(ex)}; A {cc[3]:+.0f} s{more}')
    L.append('   (the timing\'s own eccentric orbit at 274.0 d: see the R1842 block above)')
    # R1608: light travel plus the quadrupole dynamical delay of a circular inner orbit
    o, P, e, w, tp = orbit('R1608'); t, cyc, sec, s, _ = load('R1608'); P1 = 6.076846

    def dyn(tt):
        M = 2 * np.pi * (tt - tp) / P; E = M.copy()
        for _ in range(60):
            E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
        nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
        return (nu - M + np.pi) % (2 * np.pi) - np.pi + e * np.sin(nu)
    for lab, ex in (('light travel', [shape(t, P, e, w, tp)]), ('light travel + dynamical', [shape(t, P, e, w, tp), dyn(t) * 1000])):
        c, cc, C = linfit(t, cyc, sec, s, ex); red = c / (len(t) - 3 - len(ex))
        L.append(f'R1608, DR4 orbit, {lab}: chi2 {c:.0f} for {len(t) - 3 - len(ex)}; A {cc[3]:+.0f} +- {np.sqrt(C[3, 3] * red):.0f} s'
                 + (f'; dynamical amplitude {cc[4] * 1000:+.0f} +- {np.sqrt(C[4, 4] * red) * 1000:.0f} s' if len(ex) > 1 else ''))
    Adyn = cc[4] * 1000; q = Adyn / 86400 / (P1 ** 2 / P * (1 - e ** 2) ** -1.5 / (2 * np.pi)); a12 = cc[3] / AU_S / np.sin(np.radians(o.inclination_deg))
    arel = a12 / q; M = arel ** 3 / (P / 365.25) ** 2; m3 = q * M; phot = o.semi_major_axis_mas / o.parallax_mas
    L.append(f'   dynamical amplitude = m3/M (P1^2/P2)(1-e2^2)^-1.5/(2 pi): m3/M {q:.2f}; with a12 {a12:.2f} au: a {arel:.2f} au, M {M:.2f}, '
             f'm3 {m3:.2f}, pair {M - m3:.2f} Msun; photocentre {phot:.3f} au = a |m3/M - beta| -> tertiary light share beta '
             f'{q - phot / arel:.2f} or {q + phot / arel:.2f}')
    t0, Pc = cc[0], cc[1]; cm = cyc.mean()
    for lab, tt in (('s119', 4620.0), ('s125', 4785.0), ('s126', 4812.0)):
        n = np.round((tt - t0) / Pc + cm); tf = t0 + (n - cm) * Pc
        d = cc[3] * shape(np.array([tf]), P, e, w, tp)[0] + cc[4] * 1000 * dyn(np.array([tf]))[0]
        c1, k1, _ = linfit(t, cyc, sec, s, [shape(t, P, e, w, tp)]); d1 = (k1[0] + (n - cyc.mean()) * k1[1] + k1[3] / 86400 *
                                                                          shape(np.array([tf]), P, e, w, tp)[0] - tf) * 1440
        L.append(f'   forecast {lab} (BTJD ~{tt:.0f}): primary at {(d / 60):+.1f} min against the fitted linear ephemeris '
                 f'(light travel alone on DR4\'s orbit: {d1 + 0:+.1f} min relative to the same ephemeris)')
    # R625: primaries only, and the sector means
    o, P, e, w, tp = orbit('R625'); t, cyc, sec, s, _ = load('R625'); m = ~sec
    c0 = linfit(t[m], cyc[m], sec[m], s[m])[0]; c, cc, C = linfit(t[m], cyc[m], sec[m], s[m], [shape(t[m], P, e, w, tp)]); red = c / (m.sum() - 4)
    L.append(f'R625 primaries ({m.sum()}): linear chi2 {c0:.0f}, DR4 orbit chi2 {c:.0f} for {m.sum() - 4}; A {cc[3]:+.0f} +- {np.sqrt(C[3, 3] * red):.0f} s')
    L.append(masses('R625', cc[3]))
    a = pd.read_csv(D + 'timing/ruwe-all-sectors-events.csv'); a = a[(a.review_id == 'R625') & a.best & (a.kind == 'pri')]
    _, cl, _ = linfit(t[m], cyc[m], sec[m], s[m])
    rl = (t[m] - (cl[0] + (cyc[m] - cyc[m].mean()) * cl[1])) * 1440
    rd = (t[m] - (cc[0] + (cyc[m] - cyc[m].mean()) * cc[1])) * 1440 - cc[3] * shape(t[m], P, e, w, tp) / 60
    g = pd.DataFrame(dict(sector=a.sector.values, rl=rl, rd=rd)).groupby('sector').mean()
    L.append(f'   sector means: rms {g.rl.std(ddof=1):.2f} min about the linear ephemeris, {g.rd.std(ddof=1):.2f} min about DR4\'s orbit '
             f'({len(g)} sectors)')
    for rid in ('R1850', 'A95'):
        o, P, e, w, tp = orbit(rid); t, cyc, sec, s, _ = load(rid)
        c, cc, C = linfit(t, cyc, sec, s, [shape(t, P, e, w, tp)]); L.append(rid + ':'); L.append(masses(rid, cc[3]))
    # the time origin of DR4's periastron
    L.append('DR4 periastron time counted from J2016.0 (BTJD 389.0) instead of J2017.5:')
    for rid in ('R1850', 'R1842', 'R1608', 'R969', 'R625'):
        o, P, e, w, tp = orbit(rid); t, cyc, sec, s, _ = load(rid)
        L.append(f'   {rid}: chi2 {linfit(t, cyc, sec, s, [shape(t, P, e, w, tp - 547.875)])[0]:.0f} against '
                 f'{linfit(t, cyc, sec, s, [shape(t, P, e, w, tp)])[0]:.0f} at J2017.5')
    return L


if __name__ == '__main__':
    for rid in ('R1850', 'R1842', 'R1608', 'A95', 'R969', 'R625', 'R114'):
        print('\n'.join(run(rid))); print()
    print('\n'.join(extras()))
