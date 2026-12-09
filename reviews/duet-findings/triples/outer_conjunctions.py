"""Outer conjunctions of the Gaia tertiaries: when the third star passes the eclipsing pair, and whether TESS saw it.

Sample: catalogue rows whose Gaia DR4 astrometric orbit has P > 10 x the eclipse period (errata's join,
reviews/2026-12-08-errata-run98-asks/dr4-orbits.csv; one row per system, the most significant), with full
outer elements from Gaia DR4 (triples/dr4-orbits.csv, dr4-batch2-orbits.csv; t_periastron from J2017.5 =
BTJD 936.875) or else Gaia DR3 (reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_two_body_orbit.csv, period
within 10%; t_periastron from J2016.0 = BTJD 389.0).
Conjunctions fall at nu + omega = 90 and 270 deg (an astrometric omega's 180-deg ambiguity swaps the two).
Geometry: a_out from Kepler with M_tot = 2.5 Msun, a_in with M12 = 1.8 Msun, R3 = 1.5 Rsun; the tertiary can
cross the pair's disc of radius a_in + R3 when r_conj |cos i_out| < a_in + R3; probability over i ~ N(i, sigma_i).
TESS: SPOC/TESS-SPOC/QLP light curves (yield/tess_gaia_fold.py's loader); the inner eclipses are masked by
folding on the catalogue period (bins deviating > 4 sigma); in each conjunction window (+-max(3 sigma_t, 1 d))
the residual light curve's lowest 6-h running mean is compared with the same statistic at 200 random times in
that star's data.
Run from the repository root:
  python3 reviews/duet-findings/triples/outer_conjunctions.py            # TESS search; writes outer-conjunction-geometry.csv, outer-conjunctions.csv
  python3 reviews/duet-findings/triples/outer_conjunctions.py summary    # writes outer-conjunctions-output.txt
  python3 reviews/duet-findings/triples/outer_conjunctions.py cube R1000 106   # one FFI-cube sector (2025-26)
"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/yield')
from tess_gaia_fold import keys, load, sector, rank, conj

G = 2.959122e-4  # au^3 / (Msun d^2)
RSUN_AU = 0.00465047
J = pd.read_csv('reviews/2026-12-08-errata-run98-asks/dr4-orbits.csv')
a = J[J.inclination.notna() & (J.nss_solution_type != 'EclipsingBinary')].copy()
a = a[a.period / a.eclipse_period_d > 10].sort_values('significance', ascending=False).drop_duplicates('row_id')
d4 = pd.concat([pd.read_csv('reviews/duet-findings/triples/dr4-orbits.csv'),
                pd.read_csv('reviews/duet-findings/triples/dr4-batch2-orbits.csv')]).drop_duplicates(['gaia_source_id', 'solution_type'])
d3 = pd.read_csv('reviews/2026-12-01-opus-dr3-rv-census/dr3-nss_two_body_orbit.csv')

rows = []
for _, r in a.iterrows():
    e4 = d4[(d4.gaia_source_id == r.source_id) & (abs(d4.period_d / r.period - 1) < 0.1)]
    if len(e4):
        x = e4.iloc[0]
        el = dict(src='DR4', P=x.period_d, sP=x.period_err_d, tp=x.t_periastron_gaia_d + 936.875, stp=x.t_periastron_err_d,
                  e=x.eccentricity, w=np.radians(x.arg_periastron_deg))
    else:
        e3 = d3[(d3.source_id == r.source_id) & (abs(d3.period / r.period - 1) < 0.1)]
        if not len(e3) or not np.isfinite(e3.iloc[0].arg_periastron):
            continue
        x = e3.iloc[0]
        el = dict(src='DR3 ' + x.nss_solution_type, P=x.period, sP=x.period_error, tp=x.t_periastron + 389.0,
                  stp=x.t_periastron_error, e=x.eccentricity if np.isfinite(x.eccentricity) else 0.0, w=np.radians(x.arg_periastron))
    i = r.inclination if r.inclination <= 90 else 180 - r.inclination
    si = r.inclination_error if np.isfinite(r.inclination_error) else 5.0
    aout = (G * 2.5 * el['P'] ** 2 / (4 * np.pi ** 2)) ** (1 / 3)
    ain = (G * 1.8 * r.eclipse_period_d ** 2 / (4 * np.pi ** 2)) ** (1 / 3)
    tgt = ain + 1.5 * RSUN_AU
    for kind in 'AB':
        nu = (np.pi / 2 if kind == 'A' else 1.5 * np.pi) - el['w']
        rc = aout * (1 - el['e'] ** 2) / (1 + el['e'] * np.cos(nu))
        lim = np.degrees(np.arccos(min(1, tgt / rc)))           # need i > lim
        ii = np.random.default_rng(0).normal(i, si, 20000); ii = np.where(ii > 90, 180 - ii, ii)
        prob = np.mean(ii > lim)
        vrel = 2 * np.pi * aout / el['P'] * np.sqrt((1 + el['e'] ** 2 + 2 * el['e'] * np.cos(nu)) / (1 - el['e'] ** 2))
        dur = 2 * tgt / vrel                                     # days to cross the pair's disc
        t0 = conj(el['P'], el['e'], el['w'], el['tp'], kind)
        rows.append(dict(row_id=r.row_id, tic=int(r.tic), P_in=r.eclipse_period_d, src=el['src'], P_out=el['P'],
                         sP_out=el['sP'], e_out=el['e'], i_out=i, si_out=si, kind=kind, t_conj0=t0, st_conj=el['stp'],
                         r_conj_au=rc, a_in_au=ain, i_min=lim, prob=prob, crossing_d=dur))
C = pd.DataFrame(rows)
C = C[C.P_out > 10 * C.P_in]
SEL = C.groupby('tic').prob.transform('max') > 0.05      # TESS search only where a crossing is possible


def residual(tic, P):
    ks = keys(tic)
    best = {}
    for k in ks:
        s = sector(k)
        if s not in best or rank(k) < rank(best[s]):
            best[s] = k
    T, Y = [], []
    for s, k in sorted(best.items()):
        try:
            o = load(k)
        except Exception:
            o = None
        if o is not None:
            T.append(o[0]); Y.append(o[1])
    if not T:
        return None
    t, y = np.concatenate(T), np.concatenate(Y)
    ph = (t / P) % 1; nb = 200; b = (ph * nb).astype(int)
    med = np.array([np.median(y[b == j]) if np.any(b == j) else 0 for j in range(nb)])
    sd = 1.4826 * np.median(np.abs(y - med[b]))
    cnt = np.bincount(b, minlength=nb)
    bad = np.abs(med) > 4 * sd / np.sqrt(np.maximum(cnt, 1))
    bad = bad | np.roll(bad, 1) | np.roll(bad, -1)
    keep = ~bad[b]
    return t[keep], y[keep] - med[b][keep], t, y


def lowest(t, y, c, half, w=0.25):
    m = np.abs(t - c) < half
    if m.sum() < 20:
        return None
    tt, yy = t[m], y[m]
    best = np.inf
    for x in tt[::3]:
        s = np.abs(tt - x) < w / 2
        if s.sum() >= 5:
            best = min(best, yy[s].mean() / (yy[s].std() / np.sqrt(s.sum()) + 1e-9))
    return best


def summary():
    from astropy.time import Time
    O = pd.read_csv('reviews/duet-findings/triples/outer-conjunctions.csv')
    L = [f'tertiaries with full outer elements and P_out > 10 P_in: {C.row_id.nunique()}',
         'geometry (M_tot 2.5, M12 1.8, R3 1.5 Rsun): prob = chance over Gaia i_out +- sigma that the tertiary crosses the',
         "pair's disc (radius a_in + R3) at that conjunction", '']
    for _, c in C.sort_values(['prob', 'row_id'], ascending=[False, True]).iterrows():
        L.append(f'{c.row_id:6s} {c.src:8s} P_in {c.P_in:7.3f}  P_out {c.P_out:8.1f}  e {c.e_out:.2f}  i {c.i_out:5.2f} +- {c.si_out:4.2f}  '
                 f'conj {c.kind}: needs i > {c.i_min:5.2f}  prob {c.prob:.2f}  crossing {c.crossing_d:4.1f} d  timing +-{3*c.st_conj:5.1f} d (3 sigma)')
    L += ['', 'TESS light curves (2018-2025) inside a conjunction window, residuals after the inner eclipses are folded out:']
    for _, o in O.iterrows():
        L.append(f'{o.row_id:6s} {o.kind}  BTJD {o.t_conj:8.1f} +-{o.half_window:5.1f}  prob {o.prob:.2f}  lowest 6-h z {o.z_min:6.1f}  '
                 f'fraction of 100 random times as low {o.fap:.2f}')
    L += ['', 'the next two conjunctions after 2026-12-09 where a crossing is possible (prob >= 0.3), half-window = 3 sigma',
          '(periastron and period errors) + half the crossing time; windows wider than 60 d left out:']
    for _, c in C[C.prob >= 0.3].iterrows():
        n0 = np.ceil((4444 - c.t_conj0) / c.P_out)
        for n in (n0, n0 + 1):
            tc = c.t_conj0 + n * c.P_out
            h = 3 * np.hypot(c.st_conj, abs(n) * c.sP_out) + c.crossing_d / 2
            if h <= 60:
                L.append(f'{c.row_id:6s} {c.kind}  BTJD {tc:7.1f} ({Time(tc + 2457000, format="jd").iso[:10]}) +- {h:4.1f} d')
    print('\n'.join(L)); open('reviews/duet-findings/triples/outer-conjunctions-output.txt', 'w').write('\n'.join(L) + '\n')


def cube(row_id, sector_):
    import importlib.util
    a_ = sys.argv; sys.argv = a_[:1]
    spec = importlib.util.spec_from_file_location('lft', 'reviews/duet-findings/yield/leads_ffi_test.py')
    lft = importlib.util.module_from_spec(spec); spec.loader.exec_module(lft); sys.argv = a_
    x = pd.read_csv('catalogue/systems-table.csv').set_index('row_id').loc[row_id]
    o = lft.s2p(int(x.tic), x.ra_deg, x.dec_deg)
    for s, cam, ccd, col, row in zip(o[3], o[4], o[5], o[6], o[7]):
        if int(s) != sector_: continue
        t, y = lft.cube_lc(int(x.tic), int(s), int(cam), int(ccd), float(col), float(row))
        r = y - np.array([np.median(y[np.abs(t - v) < 1.0]) for v in t])
        g = C[C.row_id == row_id]
        for _, c in g.iterrows():
            n = np.round((t.mean() - c.t_conj0) / c.P_out); tc = c.t_conj0 + n * c.P_out; h = 3 * c.st_conj + c.crossing_d / 2
            m = np.abs(t - tc) < h
            print(f'{row_id} s{s} conj {c.kind} BTJD {tc:.1f} +-{h:.1f}: sector {t.min():.1f}-{t.max():.1f}, {m.sum()} 30-min points in the window, '
                  f'residual rms {1e3*np.std(r[m]) if m.sum() else np.nan:.2f} ppt, lowest 6-h mean '
                  f'{1e3*min([r[m][np.abs(t[m]-v)<0.125].mean() for v in t[m]]) if m.sum() else np.nan:.2f} ppt')


if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'summary':
    summary()
elif __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'cube':
    cube(sys.argv[2], int(sys.argv[3]))
elif __name__ == '__main__':
    out = []
    for tic, g in C[SEL].groupby('tic'):
        res = residual(tic, g.P_in.iloc[0])
        if res is None:
            continue
        t, y, tall, yall = res
        rng = np.random.default_rng(int(tic) % 2**31)
        for _, c in g.iterrows():
            n = np.arange(np.floor((t.min() - c.t_conj0) / c.P_out) - 1, np.ceil((t.max() - c.t_conj0) / c.P_out) + 2)
            for k in n:
                tc = c.t_conj0 + k * c.P_out
                st = np.hypot(c.st_conj, abs(k) * (c.sP_out if np.isfinite(c.sP_out) else 0) + abs(k + (c.t_conj0 - 936.875) / c.P_out) * 0)
                half = max(3 * st, 1.0) + c.crossing_d
                if not np.any(np.abs(t - tc) < half) or half > 40:
                    continue
                cov = np.mean(np.abs(t - tc) < half) * len(t) / max(1, half * 2 / np.median(np.diff(t)))
                z = lowest(t, y, tc, half)
                if z is None:
                    continue
                ctl = [lowest(t, y, x, half) for x in rng.choice(t, 100)]
                ctl = np.array([v for v in ctl if v is not None])
                fap = np.mean(ctl <= z) if len(ctl) else np.nan
                out.append(dict(c[['row_id', 'tic', 'src', 'P_in', 'P_out', 'e_out', 'i_out', 'si_out', 'kind', 'prob', 'crossing_d']]) |
                           dict(t_conj=tc, half_window=half, coverage=min(1, cov), z_min=z, fap=fap))
                print(out[-1]['row_id'], c.kind, f'{tc:9.2f} +-{half:5.1f}  prob {c.prob:.2f}  z {z:6.1f}  fap {fap:.3f}', flush=True)
    O = pd.DataFrame(out)
    C.to_csv('reviews/duet-findings/triples/outer-conjunction-geometry.csv', index=False, float_format='%.6g')
    O.to_csv('reviews/duet-findings/triples/outer-conjunctions.csv', index=False, float_format='%.6g')
