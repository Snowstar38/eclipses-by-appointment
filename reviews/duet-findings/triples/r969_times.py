"""R969 (TIC 291065916, 1.613 d): eclipse times in every TESS sector on MAST's public bucket (timing machinery of
timing/ruwe_all_sectors.py), the local period in each visit for primaries and secondaries, and a test of the
light-travel signal that Gaia's 1,389-d AstroSpectroSB1 orbit predicts (r969_tertiary.py): with Gaia's P, e,
omega and periastron time, for a dark third star (pair at omega) and a bright one (omega + 180 deg), amplitude
free; and with the periastron time free. Needs numpy, pandas, scipy, astropy. Run from the repository root;
prints to triples/r969-times-output.txt and writes triples/r969-times.csv."""
import csv, os, sys
import numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'timing'))
import ruwe_all_sectors as R

T3 = ('reviews/novelty-reconciliation/chopard-evidence/extracted/gaia-dr3-edge-on-orbits-tess-eclipses-v1.2.0/'
      'track3_astrometric_orbits_selected.csv')
row = next(r for r in csv.DictReader(open(T3)) if r['source_id'] == '3914894820955094272')
A, B, F, G = (float(row[k + '_thiele_innes']) for k in 'abfg')
P3 = float(row['period']); e = float(row['eccentricity']); Tp = 389.0 + float(row['t_periastron'])
w = (np.arctan2(B - F, A + G) + np.arctan2(-B - F, A - G)) / 2
L = []
ev, eph = R.run('R969', 291065916, 1.612723, sec_min=15, durs=(0.04, 0.06, 0.08, 0.1))
ev = ev[ev.best].copy()
ev[['review_id', 'sector', 'product', 'kind', 'cycle', 'btjd', 'err_d', 'oc_min', 'err_min']].round(7).to_csv(
    'reviews/duet-findings/triples/r969-times.csv', index=False)
L.append(f"{len(ev)} eclipse times (TESS-SPOC), sectors {sorted(ev.sector.unique())}; mean period across the gap {eph['P']:.7f} d")
loc = {}
for kind in ('pri', 'sec'):
    for grp in ((45, 46), (72,)):
        g = ev[(ev.kind == kind) & ev.sector.isin(grp)]
        W = 1 / g.err_d.values ** 2; X = np.vstack([np.ones(len(g)), g.cycle - g.cycle.mean()]).T
        C = np.linalg.inv(X.T @ (X * W[:, None])); c = C @ (X.T @ (W * g.btjd.values))
        chi = np.sum(W * (g.btjd.values - X @ c) ** 2) / (len(g) - 2); err = np.sqrt(C[1, 1] * max(chi, 1)) * 86400
        loc[(kind, grp)] = (c[1], err)
        L.append(f"  {kind} s{'-'.join(map(str, grp))}: {len(g)} times, local period {c[1]:.7f} d ({(c[1] - eph['P']) * 86400:+.2f} ± {err:.2f} s "
                 f"against the mean), reduced chi2 {chi:.2f}")
for kind in ('pri', 'sec'):
    a, b = loc[(kind, (45, 46))], loc[(kind, (72,))]
    L.append(f"  {kind}: s72 minus s45-46 local period {(b[0] - a[0]) * 86400:+.2f} ± {np.hypot(a[1], b[1]):.2f} s per cycle "
             f"(Gaia's orbit predicts +7.10 for a dark third star, -8.15 for a bright one)")
t = ev.btjd.values; n = ev.cycle.values + np.where(ev.kind == 'sec', 0.5, 0); s = ev.err_d.values


def ltt(tt, amp, om, tp):
    M = 2 * np.pi * (tt - tp) / P3; E = M.copy()
    for _ in range(40):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return amp * (1 - e * np.cos(E)) * np.sin(nu + om) / 86400


def res(p, om, tp=None):
    return (t - (p[0] + n * p[1] + ltt(t, p[2], om, tp if tp is not None else p[3]))) / s


b0 = [eph['t0'], eph['P']]
lin = least_squares(lambda p: (t - (p[0] + n * p[1])) / s, b0); L.append(f"linear ephemeris: chi2 {np.sum(lin.fun ** 2):.0f} for {len(t) - 2}")
for lab, om in (('dark third (omega)', w), ('bright third (omega + 180)', w + np.pi)):
    r = least_squares(res, b0 + [700.0], args=(om, Tp))
    L.append(f"Gaia's orbit, {lab}, periastron fixed at BTJD {Tp:.0f}: amplitude {r.x[2]:.0f} s, chi2 {np.sum(r.fun ** 2):.0f} for {len(t) - 3}")
best = None
for tp in np.linspace(Tp - P3 / 2, Tp + P3 / 2, 145):
    for a0 in (300, 700, 1200, 2000):
        r = least_squares(res, b0 + [a0, tp], args=(w,)); c = np.sum(r.fun ** 2)
        if best is None or c < best[0]:
            best = (c, r.x)
c, x = best
L.append(f"Gaia's P and e, periastron free: amplitude |{abs(x[2]):.0f}| s (a sin i {abs(x[2]) / 499.005:.2f} au), periastron "
         f"{((x[3] - Tp + P3 / 2) % P3 - P3 / 2):+.0f} d from Gaia's, chi2 {c:.0f} for {len(t) - 4}")
txt = '\n'.join(L); print(txt)
open('reviews/duet-findings/triples/r969-times-output.txt', 'w').write(txt + '\n')
