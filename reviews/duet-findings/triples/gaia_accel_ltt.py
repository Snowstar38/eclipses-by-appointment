"""Gaia DR3 astrometric accelerations against the light-travel orbits of R623, R630, R423 and R1608.

A light-travel orbit fixes the inner pair's outer orbit up to its inclination i and node: period P3, e, omega,
periastron time and a12 sin i = K c. Seen at inclination i the pair's barycentre moves on the sky along
(r cos(nu+w), r sin(nu+w) cos i), r in units of a12 = K c / sin i. Gaia DR3 fitted all four stars with
Acceleration7 solutions (reference 2016.0, 34 months of scans): position = x0 + mu tau + g tau^2 / 2. Each orbit's
track is sampled uniformly over the DR3 span (BTJD -136.1 to 901.5) and a quadratic in tau fitted in both sky
coordinates; the node only turns the fitted vector, so |g| depends on the orbit and i alone, and is smallest
edge-on for a given orbit. Uniform sampling stands in for Gaia's scan times.
The photocentre moves |1 - beta/B| times as far as the pair's barycentre (B = m3/M, beta = L3/L in Gaia's band).
For each orbit allowed by the timing (Delta chi2 < 4 of the best, scanned over P3, e and periastron time with
K cos w and K sin w solved linearly), every inclination is tried: a12 = K c / sin i gives the true m3 by Kepler's
law, and the light needed to match Gaia, beta = B (1 -/+ g_obs / g_dark), is accepted when it lies within
+/- 0.75 mag of a main-sequence star of that mass (approximate TESS-band absolute magnitudes against mass, table MT
below; the inner pair is M1 plus M2 on the same table) and below the eclipse-depth cap; again with L3/L <= 0.1;
and for a dark tertiary (beta = 0, a white dwarf), whose roots in i are reported. R1608 uses its measured third
light (0.55-0.62, triples/third_light_survey.py) in place of the main-sequence band. A light budget compares the
system's TESS absolute magnitude (table Tmag, Gaia parallax) with the inner pair's on the same table.
Eclipse times: R623 Earthshine's 160 TESS-SPOC times (timing/r623-events-earthshine.csv; one ephemeris per
eclipse family; errors scaled by the best reduced chi2); R630 Fable 5's QLP times with the s15 TESS-SPOC re-times
(as timing/etv_orbits.py; 45 s jitter); R423 the same plus its 2026 full-frame-image times (timing/ffi-times.csv;
30 s jitter, as timing/etv_2026.py); R1608 its sector means of both eclipses (timing/ltt-candidates-sectors.csv). Gaia rows: reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_acceleration_astro.csv.
Run from the repository root (NumPy, pandas; a few minutes):
  python3 reviews/duet-findings/triples/gaia_accel_ltt.py > reviews/duet-findings/triples/gaia-accel-ltt-output.txt
"""
import csv, math
import numpy as np, pandas as pd

T = 'reviews/duet-findings/timing/'
NSS = 'reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_acceleration_astro.csv'
C_AU_D = 499.005 / 86400  # days of light per au
T1, T2, TREF = -136.1, 901.5, 389.0
TAU = np.linspace(T1, T2, 300)
TY = (TAU - TREF) / 365.25
QA = np.vstack([np.ones_like(TY), TY, TY * TY / 2]).T
QP = np.linalg.pinv(QA)[2]  # row giving the fitted g from a sampled track
# approximate main-sequence TESS-band absolute magnitude against mass (Msun)
MT = np.array([[0.08, 13.8], [0.10, 13.0], [0.15, 11.9], [0.20, 10.9], [0.30, 9.6], [0.40, 8.5], [0.50, 7.8], [0.60, 7.0],
               [0.70, 6.2], [0.80, 5.4], [0.90, 4.9], [1.00, 4.2], [1.10, 3.7], [1.20, 3.4], [1.40, 2.7], [1.70, 2.1],
               [2.00, 1.5], [2.50, 0.6], [3.00, 0.0], [5.0, -1.5], [10.0, -3.5], [40.0, -6.5]])
P3_GRID = np.exp(np.linspace(np.log(400), np.log(12000), 110))
E_GRID = np.arange(0.0, 0.86, 0.05)
N_TP = 36
INC = np.radians(np.linspace(1.0, 90.0, 357))
BAND = 0.75  # mag either side of the main-sequence mass-luminosity table


def lum(m):
    return 10 ** (-0.4 * np.interp(np.log(m), np.log(MT[:, 0]), MT[:, 1]))


def kepler_nu(M, e):
    E = M.copy()
    for _ in range(40):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))


def ltt_cols(t, P3, e, tp):
    nu = kepler_nu(np.mod(2 * math.pi * (t - tp) / P3, 2 * math.pi), e)
    r = (1 - e * e) / (1 + e * np.cos(nu))
    return np.column_stack([r * np.sin(nu), r * np.cos(nu) + e])  # delay = K cos w * col0 + K sin w * col1


def scan(t, s, B, y=None):
    y = t if y is None else y
    w = 1 / s; out = []
    for P3 in P3_GRID:
        for e in E_GRID:
            for tp in t.min() + P3 * np.arange(N_TP) / N_TP:
                A = np.column_stack([B, ltt_cols(t, P3, e, tp)])
                c = np.linalg.lstsq(A * w[:, None], y * w, rcond=None)[0]
                out.append((float(np.sum(((y - A @ c) * w) ** 2)), P3, e, tp, c[-2], c[-1]))
    return out


MGRID = np.exp(np.linspace(np.log(1e-3), np.log(1e3), 4000))


def solutions(orbit, plx, g_obs, M1, M2, bmax, dark=False, beta=None):
    """inclinations at which the orbit reproduces Gaia's |g|; returns [(i_deg, m3, L3/L)].
    dark: beta = 0, the roots of g_dark(i) = g_obs. Otherwise every i where the light the match needs,
    beta = B (1 -/+ g_obs / g_dark), lies within the main-sequence band for m3 (table MT, +/- BAND mag) and below bmax."""
    c2, P3, e, tp, kc, ks = orbit
    K = math.hypot(kc, ks); w = math.atan2(ks, kc)
    nu = kepler_nu(np.mod(2 * math.pi * (TAU - tp) / P3, 2 * math.pi), e)
    r = (1 - e * e) / (1 + e * np.cos(nu))
    gx, gy = QP @ (r * np.cos(nu + w)), QP @ (r * np.sin(nu + w))  # per unit a12, au/yr^2
    M12 = M1 + M2; L12 = lum(M1) + lum(M2); Py = P3 / 365.25
    a12 = K / C_AU_D / np.sin(INC)
    q = MGRID ** 3 / (M12 + MGRID) ** 2
    m3 = np.interp(np.log(a12 ** 3 / Py ** 2), np.log(q), MGRID, right=np.nan)
    gd = np.where(np.isfinite(m3), a12 * np.hypot(gx, gy * np.cos(INC)) * plx, np.nan)
    if dark:
        h = gd - g_obs; out = []
        for k in range(len(h) - 1):
            if np.isfinite(h[k]) and np.isfinite(h[k + 1]) and h[k] * h[k + 1] <= 0:
                j = k if abs(h[k]) < abs(h[k + 1]) else k + 1
                if np.isfinite(m3[j]):
                    out.append((math.degrees(INC[j]), m3[j], 0.0))
        return out
    B = m3 / (M12 + m3); F = g_obs / gd; mm = np.where(np.isfinite(m3), m3, 1.0)
    lo = lum(mm) * 10 ** (-0.4 * BAND); hi = lum(mm) * 10 ** (0.4 * BAND)
    blo, bhi = lo / (L12 + lo), np.minimum(hi / (L12 + hi), bmax)
    if beta is not None:  # measured third light instead of the main-sequence band
        blo, bhi = np.full_like(m3, beta[0]), np.full_like(m3, beta[1])
    out = []
    for breq in (B * (1 - F), B * (1 + F)):
        okk = np.isfinite(m3) & (breq >= blo) & (breq <= bhi) & (breq >= 0)
        out += [(math.degrees(INC[j]), m3[j], breq[j]) for j in np.where(okk)[0]]
    return out


def gaia(rid):
    r = next(x for x in csv.DictReader(open(NSS)) if x['review_id'] == rid)
    ga, gd, ea, ed = (float(r[k]) for k in ('accel_ra', 'accel_dec', 'accel_ra_error', 'accel_dec_error'))
    g = math.hypot(ga, gd)
    return float(r['parallax']), g, math.hypot(ga * ea, gd * ed) / g, float(r['significance']), float(r['goodness_of_fit'])


def run(rid, t, s, B, M1, M2, scale_to_red1, tmag, bmax, y=None, beta=None):
    plx, g_obs, g_err, sig, gof = gaia(rid)
    MTobs = tmag + 5 * math.log10(plx / 100)
    MT12 = -2.5 * math.log10(lum(M1) + lum(M2))
    sc = scan(t, s, B, y)
    c2min = min(x[0] for x in sc); dof = len(t) - B.shape[1] - 5
    k = c2min / dof if scale_to_red1 else 1.0
    ok = [x for x in sc if x[0] / k < c2min / k + 4]
    print(f'{rid}: {len(t)} eclipse times; best light-travel chi2 {c2min:.1f} for {dof} dof'
          + (f' (errors scaled by {math.sqrt(k):.2f})' if scale_to_red1 else '') + f'; {len(ok)} grid orbits within delta chi2 < 4')
    print(f'   Gaia DR3 Acceleration7: |g| = {g_obs:.3f} +/- {g_err:.3f} mas/yr^2 (significance {sig:.0f}, goodness of fit {gof:.1f}) '
          f'at parallax {plx:.3f} mas = {g_obs / plx:.3f} au/yr^2; inner pair {M1:.2f} + {M2:.2f} Msun')
    print(f'   light budget: Tmag {tmag:.3f} at this parallax gives M_T = {MTobs:.2f}; the inner pair alone M_T = {MT12:.2f} '
          f'(room for L3/L <= {max(0.0, 1 - 10 ** (-0.4 * (MT12 - MTobs))):.2f} on the table; information only, TIC masses and the table carry a few tenths of a mag); eclipse-depth cap L3/L <= {bmax:.2f}')
    P = np.array([x[1] for x in ok])
    print(f'   timing alone: P3 {P.min():.0f}-{P.max():.0f} d')
    rows = []
    models = (('main-sequence tertiary', {}), ('MS tertiary, L3/L <= 0.1', {'bm': 0.1}), ('dark tertiary', {'dark': True}))
    if beta is not None:
        models = ((f'measured L3/L {beta[0]:.2f}-{beta[1]:.2f}', {'beta': beta}), ('dark tertiary', {'dark': True}))
    for name, kw in models:
        bm = min(bmax, kw.pop('bm', 1.0))
        sol = [(x, solutions(x, plx, g_obs, M1, M2, bm, **kw)) for x in ok]
        good = [(x, r_) for x, r_ in sol if r_]
        line = f'   {name:22s}: {len(good)}/{len(ok)} timing orbits can match Gaia'
        if good:
            Pg = np.array([x[1] for x, _ in good]); ii = np.array([v[0] for _, r_ in good for v in r_])
            mm = np.array([v[1] for _, r_ in good for v in r_]); bb = np.array([v[2] for _, r_ in good for v in r_])
            line += f'; P3 {Pg.min():.0f}-{Pg.max():.0f} d, i_out {ii.min():.0f}-{ii.max():.0f} deg, m3 {mm.min():.2f}-{mm.max():.2f} Msun'
            if not kw.get('dark'):
                line += f', L3/L {bb.min():.2f}-{bb.max():.2f}'
            else:
                nwd = sum(1 for x, r_ in good if any(v[1] <= 1.4 for v in r_))
                line += f'; {nwd} with m3 <= 1.4 Msun (a white dwarf could be that dark)'
            parts = []
            for lo, hi in ((400, 1000), (1000, 2000), (2000, 3500), (3500, 6000), (6000, 12001)):
                n_all = sum(1 for x in ok if lo <= x[1] < hi)
                if not n_all:
                    continue
                sel = [(x, r_) for x, r_ in good if lo <= x[1] < hi]
                txt = f'{lo}-{min(hi, 12000)} d: {len(sel)}/{n_all}'
                if sel:
                    m_ = np.array([v[1] for _, r_ in sel for v in r_]); i_ = np.array([v[0] for _, r_ in sel for v in r_])
                    b_ = np.array([v[2] for _, r_ in sel for v in r_])
                    txt += f' (m3 {m_.min():.2f}-{m_.max():.2f}, i {i_.min():.0f}-{i_.max():.0f}' + ('' if kw.get('dark') else f', L3/L {b_.min():.2f}-{b_.max():.2f}') + ')'
                parts.append(txt)
            line += '\n      ' + '; '.join(parts)
        print(line)
        for x, r_ in sol:
            K = math.hypot(x[4], x[5])
            if not r_:
                rows.append(dict(rid=rid, model=name, chi2=round(x[0] / k, 2), P3_d=round(x[1], 1), e3=round(x[2], 2), tp_btjd=round(x[3], 1),
                                 a12sini_au=round(K / C_AU_D, 3), n_match=0, i_lo=None, i_hi=None, m3_lo=None, m3_hi=None, L3_lo=None, L3_hi=None))
                continue
            v = np.array(r_)
            rows.append(dict(rid=rid, model=name, chi2=round(x[0] / k, 2), P3_d=round(x[1], 1), e3=round(x[2], 2), tp_btjd=round(x[3], 1),
                             a12sini_au=round(K / C_AU_D, 3), n_match=len(v), i_lo=round(v[:, 0].min(), 1), i_hi=round(v[:, 0].max(), 1),
                             m3_lo=round(v[:, 1].min(), 3), m3_hi=round(v[:, 1].max(), 3), L3_lo=round(v[:, 2].min(), 3), L3_hi=round(v[:, 2].max(), 3)))
    return rows


rows = []
# R623
ev = list(csv.DictReader(open(T + 'r623-events-earthshine.csv')))
fam = np.array([r['family'] for r in ev]); t = np.array([float(r['t_btjd']) for r in ev])
s = np.array([float(r['sigma_d']) for r in ev]); n = np.array([float(r['epoch']) for r in ev]); p = (fam == 'P').astype(float)
rows += run('R623', t, s, np.column_stack([p, 1 - p, n * p, n * (1 - p)]), 0.64, 0.41, True, 11.774, 0.43)

# R630 and R423 (data loading as timing/etv_orbits.py and timing/etv_2026.py)
f = pd.read_csv(T + 'etv4-times.csv'); f['tic'] = f.tic.astype(str)
sp = pd.read_csv(T + 's1415-tspoc-times.csv'); sp['tic'] = sp.tic.astype(str); sp = sp[sp.flag == 'ok']
for i, r in f[(f.rid == 'R630') & (f.sector == 15)].iterrows():
    m = sp[(sp.tic == r.tic) & (sp.sector == 15) & (abs(sp.t_mid_listed - r.t_mid_btjd) < 0.01)]
    f.loc[i, ['t_mid_btjd', 'err_s']] = [m.t_mid_tspoc.iloc[0], m.err_s.iloc[0]]
ffi = pd.read_csv(T + 'ffi-times.csv'); ffi = ffi[(ffi.sector > 100) & (ffi.rid == 'R423')]
for rid, jit, M1, extra, tmag, bmax in (('R630', 45.0, 1.06, None, 12.152, 0.97), ('R423', 30.0, 0.929, ffi, 11.475, 0.88)):
    a = f[f.rid == rid][['cycle', 't_mid_btjd', 'err_s']]
    if extra is not None:
        a = pd.concat([a, extra[['cycle', 't_mid_btjd', 'err_s']]])
    a = a.sort_values('t_mid_btjd'); t = a.t_mid_btjd.values; x = a.cycle.values - a.cycle.mean()
    rows += run(rid, t, np.hypot(a.err_s.values, jit) / 86400, np.column_stack([np.ones_like(x), x]), M1, 0.6 * M1, False, tmag, bmax)

# R1608: sector-mean O-C of both eclipses (timing/ltt-candidates-sectors.csv), one secondary offset; third light
# 0.55-0.62 from triples/third_light_survey.py; inner pair about 2 Msun
sm = pd.read_csv(T + 'ltt-candidates-sectors.csv'); sm = sm[(sm.review_id == 'R1608') & (sm.err_min > 0)]
t = sm.btjd.values; x = (t - t.mean()) / 1000; sec = (sm.kind == 'sec').values.astype(float)
rows += run('R1608', t, sm.err_min.values / 1440, np.column_stack([np.ones_like(x), x, sec]), 1.1, 0.9, False, 11.145, 0.65,
            y=sm.oc_min.values / 1440, beta=(0.55, 0.62))

# one row per target, model and outer period: the timing orbits there, how many match Gaia, and the ranges they give
d = pd.DataFrame(rows)
agg = d.groupby(['rid', 'model', 'P3_d'], sort=False).agg(n_orbits=('chi2', 'size'), best_chi2=('chi2', 'min'),
                                                          n_match=('n_match', lambda v: int((v > 0).sum())),
                                                          i_lo=('i_lo', 'min'), i_hi=('i_hi', 'max'), m3_lo=('m3_lo', 'min'),
                                                          m3_hi=('m3_hi', 'max'), L3_lo=('L3_lo', 'min'), L3_hi=('L3_hi', 'max')).reset_index()
agg.to_csv('reviews/duet-findings/triples/gaia-accel-ltt.csv', index=False, float_format='%.4g')
