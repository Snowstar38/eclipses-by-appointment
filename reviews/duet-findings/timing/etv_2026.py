"""Sealed test of the R423 and R371 timing models with their 2026 eclipses (timing/ffi-times.csv, sectors 109-110
from SPOC full-frame images), then refits.
1. Forecast: every model is fitted to the pre-2026 times only (timing/etv4-times.csv, as in etv_orbits.py, with
   its jitter), and its prediction for each 2026 event is compared with the measured time: linear, quadratic
   (steady period change), and circular and eccentric light-travel orbits over the outer periods within
   delta-chi2 < 4 of the best.
2. Refit: all times together (the FFI sector-89 times are a validation only and are left out, since the QLP times
   of the same events are in), jitter fixed per star: 30 s for R423 (what the best eccentric light-travel orbit
   needs for reduced chi2 near 1; its times scatter no more than their errors inside a sector) and 61 s for R371
   (the jitter its QLP times need about a line in each sector, timing/intra-sector-noise-output.txt, so set
   without reference to any model), outer periods 400-7300 d. Light-travel orbits are kept only
   when the tertiary's minimum mass is at most the primary's TIC mass (R423 0.93, R371 2.05 Msun): a heavier
   main-sequence tertiary would outshine the eclipsing pair.
Functions are taken from timing/etv_orbits.py. Run from the repository root (SciPy)."""
import numpy as np, pandas as pd
T = 'reviews/duet-findings/timing/'
src = open(T + 'etv_orbits.py').read().split("for rid, g in f.groupby('rid'):")[0]
exec(src.replace("os.path.dirname(os.path.abspath(__file__)) + '/'", repr(T)))
P3_GRID = np.exp(np.linspace(np.log(400), np.log(7300), 160))
ffi = pd.read_csv(T + 'ffi-times.csv'); ffi = ffi[ffi.sector > 100]
JIT = {'R423': 30.0, 'R371': 61.0}


def m3(A_s, P3, M12):
    fm = (A_s / C_AU_S) ** 3 / (P3 / 365.25) ** 2
    return m3_min(fm, M12) if fm < 1e3 else 99.0


def profile(t, x, s, eccs, M12):
    b = scan(t, x, s, eccs); r = []
    for P in sorted(b):
        c2, c, e, tp = b[P]; K = np.hypot(c[2], c[3]); w = np.arctan2(c[3], c[2]); A = K * np.sqrt(1 - e ** 2 * np.cos(w) ** 2) * 86400
        r.append((P, c2, e, A, m3(A, P, M12), tp, c))
    return r


for rid in ['R423', 'R371']:
    g = f[f.rid == rid].sort_values('t_mid_btjd'); n = ffi[ffi.rid == rid]; M12 = M1[rid] * 1.6
    oc = fit_target(g, 'circular'); t, x, Em = oc['t'], oc['x'], oc['dE']
    s = np.hypot(g.err_s.values, oc['jitter_s']) / 86400
    tn, xn = n.t_mid_btjd.values, n.cycle.values - Em
    print(f'{rid}: {len(g)} pre-2026 times (jitter {oc["jitter_s"]:.0f} s), {len(n)} new in sectors '
          f'{sorted(n.sector.unique())} (median error {n.err_s.median():.0f} s)')
    for name, quad in (('linear', False), ('quadratic', True)):
        c = wls(design(t, x, 0, 0, 0, quad=quad), t, s)[1]
        d = (tn - design(tn, xn, 0, 0, 0, quad=quad) @ c) * 86400
        print(f'   forecast {name:9s}: measured minus predicted {d.mean():+.0f} s (events {", ".join(f"{v:+.0f}" for v in d)})')
    for name, ecc in (('circular', [0.0]), ('eccentric', E_GRID['eccentric'])):
        r = profile(t, x, s, ecc, M12); c2m = min(v[1] for v in r)
        dd = [(np.mean(tn - design(tn, xn, P, e, tp) @ c) * 86400, P) for P, c2, e, A, mm, tp, c in r if c2 < c2m + 4]
        v = np.array([a for a, _ in dd])
        print(f'   forecast {name} light travel (P3 {min(p for _, p in dd):.0f}-{max(p for _, p in dd):.0f} d at delta-chi2 < 4): '
              f'measured minus predicted {v.min():+.0f} to {v.max():+.0f} s')
    # refit
    a = pd.concat([g[['cycle', 't_mid_btjd', 'err_s', 'sector']], n[['cycle', 't_mid_btjd', 'err_s', 'sector']]]).sort_values('t_mid_btjd')
    t, x = a.t_mid_btjd.values, a.cycle.values - a.cycle.mean(); s = np.hypot(a.err_s.values, JIT[rid]) / 86400
    c2l = wls(design(t, x, 0, 0, 0), t, s)[0]; c2q = wls(design(t, x, 0, 0, 0, quad=True), t, s)[0]
    print(f'   refit, all {len(t)} times, jitter {JIT[rid]:.0f} s: chi2 linear {c2l:.1f} ({len(t) - 2} dof), quadratic {c2q:.1f} ({len(t) - 3})')
    for name, ecc, npar in (('circular', [0.0], 5), ('eccentric', E_GRID['eccentric'], 7)):
        r = [v for v in profile(t, x, s, ecc, M12) if v[4] <= M1[rid]]
        i = int(np.argmin([v[1] for v in r])); P, c2, e, A, mm, tp, c = r[i]
        ok = [v for v in r if v[1] < c2 + 4]
        print(f'   refit {name} light travel (m3 <= {M1[rid]} Msun): chi2 {c2:.1f} ({len(t) - npar} dof) at P3 {P:.0f} d, e {e:.2f}, '
              f'semi-amplitude {A:.0f} s, m3 >= {mm:.2f}; delta-chi2 < 4: P3 {min(v[0] for v in ok):.0f}-{max(v[0] for v in ok):.0f} d, '
              f'semi-amplitude {min(v[3] for v in ok):.0f}-{max(v[3] for v in ok):.0f} s, m3 >= {min(v[4] for v in ok):.2f}-{max(v[4] for v in ok):.2f}')
        Al = design(t, x, P, e, tp)[:, 2:] @ c[2:]; tl = t - (c[0] + c[1] * x)
        sec = a.sector.values
        print('      sector O-C / model (s): ' + '  '.join(f's{q}:{np.mean(tl[sec == q]) * 86400:+.0f}/{np.mean(Al[sec == q]) * 86400:+.0f}' for q in np.unique(sec)))
