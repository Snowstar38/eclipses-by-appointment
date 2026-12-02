"""R220 (TIC 442662494, 15.82 d, Gaia DR3/DR4 5257808361458224128): Gaia DR4's eccentric 1686-d astrometric orbit
against the 2021-2023 step in both eclipses (r220_eclipses.py, r220_ffi.py) and the eclipse times.

r220-times.csv: the 21 per-event QLP times of r220_eclipses.py (same fits, written out; regenerate with --times,
which needs the network, SciPy and Astropy).
1. When: DR4's periastron dates against the TESS visits.
2. Tilt: REBOUND runs (pair 1.1 + 0.9 Msun, e 0.123, omega 137.5 deg from the secondary's phase 0.4423 and the
   duration ratio; i 88 or 92 deg, sky node in 15-deg steps; m3 0.4, 0.55, 0.8) give |i - 90| at the TESS epochs
   (2019.2, 2021.2, 2023.2, 2025.2) and the next visit after the 2026.6 periastron (2027.2).
3. Light travel alone: DR4's orbit shape with a signed amplitude (both eclipses, a common period and a linear
   apsidal term), against the photocentre's minimum.
4. N-body eclipse times (nbody_eclipses.py; light travel + the tertiary's pull), both z directions, 1-min scatter
   added, offsets per eclipse, a common period and a linear apsidal term free.
Needs NumPy and REBOUND. Run from the repository root:  python3 reviews/duet-findings/triples/r220_dr4.py
"""
import sys, csv, numpy as np
sys.path.insert(0, 'reviews/duet-findings/triples')
from nbody_eclipses import build, eclipses, label, mutual, kepler_shape, J2017_5

DR4 = dict(Pout=1685.92, eout=0.4318, iout=110.55, Oout=160.88, wphot=106.31, tp=-40.913)
TPE, PE, APH, PLX = 6.373, 49.01, 2.676545, 3.352936
PIN, EIN, WIN, GAP, M1, M2 = 15.8202478, 0.123, 137.5, 0.4423, 1.1, 0.9
F = 'reviews/duet-findings/triples/r220-times.csv'
EPOCHS = np.array([1555., 2297., 3027., 3760., 4490.])
yr = lambda b: 2019.0 + (b - 1484.5) / 365.25


def write_times():
    import warnings; warnings.filterwarnings('ignore')
    sys.path.insert(0, 'reviews/duet-findings/timing')
    import r417_fading as R
    R.TIC, R.P0 = 442662494, 15.8202457
    LC = R.load_qlp(); w = csv.writer(open(F, 'w')); w.writerow(['eclipse', 'sector', 'cycle', 'btjd', 'err_min'])
    for kind, tc0 in (('A', 1555.065), ('B', 1546.242)):
        f12 = np.median([R.fit_stack(R.events(t, f, R.P0, tc0), np.median(np.diff(t)))[0][2]
                         for s, (t, f) in sorted(LC.items()) if R.events(t, f, R.P0, tc0)])
        for s, (t, f) in sorted(LC.items()):
            cad = np.median(np.diff(t))
            for n, tc, dt, y in R.events(t, f, R.P0, tc0):
                q, eq, _ = R.fit_stack([(n, tc, dt, y)], cad, f12)
                if np.isfinite(eq[2]): w.writerow([kind, s, int(n), f'{tc+q[2]:.6f}', f'{max(eq[2],1e-4)*1440:.3f}'])


def load():
    R = list(csv.DictReader(open(F)))
    return (np.array([r['eclipse'] for r in R]), np.array([float(r['cycle']) for r in R]),
            np.array([float(r['btjd']) for r in R]), np.array([float(r['err_min']) for r in R]))


def tilt(m3, iin, Oin):
    s = build(M1, M2, m3, PIN, EIN, WIN, iin, Oin, t0=1530., **DR4); p = s.particles; out = []
    for b in EPOCHS:
        s.integrate((b - 1530.) / 365.25); out.append(abs(np.degrees(p[1].orbit(primary=p[0]).inc) - 90))
    return np.diff(out)


def timing_chi2(m3, iin, Oin, zs, kk, n, t, e, scat=1.0):
    s = build(M1, M2, m3, PIN, EIN, WIN, iin, Oin, t0=1530., **DR4); T, K = eclipses(s, 1530., 3790, PIN, zs)
    ak = label(T, K, PIN, GAP)
    m = np.array([T[K == (ak if q == 'A' else 3 - ak)][np.argmin(np.abs(T[K == (ak if q == 'A' else 3 - ak)] - tb))]
                  for q, tb in zip(kk, t)])
    sA = (kk == 'A') * 1.; X = np.vstack([sA, 1 - sA, n, sA * n]).T; W = 1 / (e**2 + scat**2); d = (t - m) * 1440
    c = np.linalg.solve(X.T @ (X * W[:, None]), X.T @ (W * d)); r = d - X @ c
    return float((W * r * r).sum())


if __name__ == '__main__':
    if '--times' in sys.argv: write_times()
    tp0 = J2017_5 + DR4['tp']
    print('1. DR4 periastron passages (BTJD, year; error from t_periastron and P):')
    for k in range(3):
        b = tp0 + k * DR4['Pout']; print(f'   {b:7.1f}  {yr(b):.2f} +- {np.hypot(TPE, k*PE)/365.25:.2f}')
    print('   TESS visits: ' + ', '.join(f'{yr(b):.1f}' for b in EPOCHS[:4]) + f'; next after the 2026.6 periastron about {yr(EPOCHS[4]):.1f}')
    print('\n2. Tilt per interval, d|i - 90| (deg), 2019->21, 21->23, 23->25, 25->27, all orientations:')
    D = np.array([tilt(m3, iin, Oin) for m3 in (0.4, 0.55, 0.8) for iin in (88., 92.) for Oin in range(0, 360, 15)])
    tot = np.abs(D[:, :3]).sum(1); share = np.abs(D[:, 1]) / tot; nxt = D[:, 3] / D[:, 1]
    print(f'   {len(D)} runs; share of the 2019-2025 change in 2021->23: median {np.median(share):.2f} (16-84%: '
          f'{np.percentile(share,16):.2f}-{np.percentile(share,84):.2f}); 2025->27 against 2021->23: median {np.median(nxt):.2f} '
          f'({np.percentile(nxt,16):.2f}-{np.percentile(nxt,84):.2f}), same sign in {np.mean(nxt>0)*100:.0f}%')
    kk, n, t, e = load(); sA = (kk == 'A') * 1.
    print(f'\n3. Light travel alone ({len(t)} times):')
    S = kepler_shape(t, DR4['Pout'], DR4['tp'], DR4['eout'], DR4['wphot'])
    def wls(cols, es):
        X = np.vstack(cols).T; W = 1 / es**2; C = np.linalg.inv(X.T @ (X * W[:, None])); c = C @ (X.T @ (W * t))
        r = t - X @ c; return c, C, float((W * r * r).sum())
    base = [sA, 1 - sA, n, sA * n]
    _, _, x0 = wls(base, e / 1440); sc = np.sqrt(x0 / (len(t) - 4))
    c1, C1, x1 = wls(base + [S], e / 1440 * sc)
    print(f'   chi2 {x0:.1f} for {len(t)-4} without; errors scaled by {sc:.2f}: amplitude {c1[-1]*86400:+.0f} +- '
          f'{np.sqrt(C1[-1,-1])*86400:.0f} s; the photocentre orbit ({APH/PLX:.3f} au) needs at least '
          f'{APH/PLX*np.sin(np.radians(DR4["iout"]))*499.005:.0f} s')
    print('\n4. N-body eclipse times, chi2 for 21 - 4 free (1-min scatter):')
    print(f'   no tertiary: {timing_chi2(1e-6, 88., 0., 1, kk, n, t, e):.1f}')
    best = []
    for m3 in (0.2, 0.4, 0.55, 0.8):
        rows = sorted((timing_chi2(m3, iin, Oin, zs, kk, n, t, e), zs, iin, Oin)
                      for zs in (1, -1) for iin in (88., 92.) for Oin in range(0, 360, 15))
        x, zs, iin, Oin = rows[0]; best.append((x, m3, zs, iin, Oin))
        aout = ((M1 + M2 + m3) * (DR4['Pout'] / 365.25)**2)**(1/3)
        print(f'   m3 {m3:.2f} (pair orbit {aout*m3/(M1+M2+m3):.3f} au): best {x:5.1f} (z {zs:+d}, i {iin:.0f}, node {Oin:3d}, '
              f'mutual inclination {mutual(iin, Oin, DR4["iout"], DR4["Oout"]):.0f} deg); '
              f'{sum(r[0] < 27.6 for r in rows)} of {len(rows)} under 27.6 (5% for 17 dof)')
    x, m3, zs, iin, Oin = min(best)
    print(f'   tilt of the best ({m3}, i {iin:.0f}, node {Oin}): d|i-90| per interval {np.round(tilt(m3, iin, Oin), 3)} deg')
