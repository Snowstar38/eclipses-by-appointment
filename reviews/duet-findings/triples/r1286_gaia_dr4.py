"""R1286 (TIC 257869041): its eclipse times against Gaia DR4's astrometric orbit of the third body.

Gaia DR4 (Orbital solution, significance 12.5): P 1217.47 +/- 4.9 d, e 0.8831 +/- 0.0192, omega 272.46 +/- 0.53 deg,
i 86.83 +/- 0.31 deg, T_peri BTJD 747.54 +/- 7.13 (BTJD = 936.875 + t_periastron; next passes 1965.0 and 3182.5),
photocentre semi-major axis a0 6.651 +/- 0.531 mas at parallax 4.4615 mas, i.e. 1.491 +/- 0.119 au
(triples/r1286-gaia-dr4.csv). Astrometry alone leaves omega ambiguous by 180 deg, so the light-travel amplitude
is fitted with its sign free.

The TESS-SPOC times (249 accepted events, sectors 42-44 and 70-71; triples/gaia-accel-sweep/R1286-events.csv) are
fitted with a linear ephemeris, a secondary offset and the light-travel term of Gaia's orbit with only its amplitude
a1 sin i free: LTT(t) = a1 sin i / c * (1 - e^2) sin(f + omega) / (1 + e cos f). That is a linear least-squares fit.
Errors: the formal ones with a 0.5-min floor. Then each Gaia element is moved over its range to see how far the
times pull it, and the fitted a1 is set against Gaia's photocentre a0 (a1 >= a0 unless the third body gives more than
its mass share of the light). Needs numpy, pandas.
Run from the repository root:
  python3 reviews/duet-findings/triples/r1286_gaia_dr4.py > reviews/duet-findings/triples/r1286-gaia-dr4-output.txt
"""
import numpy as np, pandas as pd

G = dict(P=1217.474758, P_e=4.9, e=0.883131, e_e=0.019162, w=272.4646, w_e=0.532, i=86.828,
         Tp=936.875 - 189.335019, Tp_e=7.128, a0=6.651262, a0_e=0.531441, plx=4.461512)
AU_MIN = 499.004784 / 60
ev = pd.read_csv('reviews/duet-findings/triples/gaia-accel-sweep/R1286-events.csv')
ev = ev[ev.best == True].reset_index(drop=True)
t = ev.btjd.values; cyc = ev.cycle.values.astype(float); sec = (ev.kind != 'pri').values.astype(float)
s = np.hypot(ev.err_min.values, 0.5) / 1440


def shape(t, P, e, w, Tp):
    M = 2 * np.pi * (t - Tp) / P; E = M.copy()
    for _ in range(60):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    f = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return (1 - e ** 2) * np.sin(f + np.radians(w)) / (1 + e * np.cos(f)) * AU_MIN / 1440   # days per au


def fit(P=G['P'], e=G['e'], w=G['w'], Tp=G['Tp'], ltt=True):
    cols = [np.ones_like(t), cyc, sec] + ([shape(t, P, e, w, Tp)] if ltt else [])
    A = np.vstack(cols).T / s[:, None]; b = t / s
    x, *_ = np.linalg.lstsq(A, b, rcond=None); r = b - A @ x
    cov = np.linalg.inv(A.T @ A)
    return float(r @ r), x, np.sqrt(np.diag(cov)), r * s * 1440


if __name__ == '__main__':
    print(f'{len(t)} eclipses ({int(sec.sum())} secondaries), BTJD {t.min():.0f}-{t.max():.0f}')
    a0 = G['a0'] / G['plx']; a0e = G['a0_e'] / G['plx']
    print('Gaia DR4: P %.1f d, e %.3f, omega %.2f deg, periastron BTJD %.1f (+ %.1f k), a0 %.3f +/- %.3f au'
          % (G['P'], G['e'], G['w'], G['Tp'], G['P'], a0, a0e))
    c0, x0, _, _ = fit(ltt=False)
    print(f'linear ephemeris only: chi2 {c0:.0f} for {len(t) - 3}')
    c, x, ex, r = fit()
    print(f'Gaia orbit, amplitude free: chi2 {c:.0f} for {len(t) - 4}; a1 sin i = {x[3]:+.3f} +/- {ex[3]:.3f} au '
          f'(rms {np.std(r):.2f} min)')
    a1 = abs(x[3]) / np.sin(np.radians(G['i']))
    print(f'  |a1| = {a1:.3f} au; Gaia photocentre a0 = {a0:.3f} au; a1/a0 = {a1 / a0:.2f}; sign means omega_pair = '
          f'{"Gaia omega" if x[3] > 0 else "Gaia omega + 180"}')
    for k in sorted(set(ev.sector)):
        m = ev.sector.values == k
        print(f'  sector {k}: mean residual {np.mean(r[m]):+.2f} min, rms {np.std(r[m]):.2f}')
    print('\nchi2 as each Gaia element moves (others at Gaia values, amplitude refitted):')
    for name, grid in (('Tp', G['Tp'] + np.arange(-30, 31, 5.0)), ('e', np.arange(0.80, 0.951, 0.02)),
                       ('w', G['w'] + np.arange(-20, 21, 5.0)), ('P', G['P'] + np.arange(-20, 21, 5.0))):
        out = []
        for v in grid:
            kw = {name: v}; cc, xx, _, _ = fit(**kw); out.append(f'{v:.2f}: {cc:.0f} ({xx[3]:+.2f} au)')
        print(f'  {name}: ' + '; '.join(out))
    # free (Tp, e) grid at Gaia P, omega
    best = (np.inf,)
    for Tp in G['Tp'] + np.arange(-40, 40.1, 1.0):
        for e in np.arange(0.70, 0.97, 0.005):
            cc, xx, _, _ = fit(Tp=Tp, e=e)
            if cc < best[0]:
                best = (cc, Tp, e, xx[3])
    print(f'\nbest over periastron and e at Gaia P and omega: chi2 {best[0]:.0f}, periastron BTJD {best[1]:.0f} '
          f'({best[1] - G["Tp"]:+.0f} d from Gaia, {(best[1] - G["Tp"]) / G["Tp_e"]:+.1f} sigma), e {best[2]:.3f} '
          f'({(best[2] - G["e"]) / G["e_e"]:+.1f} sigma), a1 sin i {best[3]:+.2f} au')
    print('periastron passes carried from Gaia: BTJD %.1f, %.1f, %.1f' % tuple(G['Tp'] + G['P'] * np.arange(1, 4)))
    # third-body mass if the third body is dark (a1 = a m3/M): m3^3 / M^2 = a1^3 / P^2, for a range of pair masses
    print('\nthird-body mass for a dark third body (a1 = a m3 / M), from the timing a1 and from Gaia a0:')
    Py = G['P'] / 365.25
    for lab, a1v in (('timing a1', a1), ('Gaia a0', a0)):
        out = []
        for M12 in (1.2, 1.6, 2.0, 2.4):
            m3 = 0.5
            for _ in range(200):
                m3 = (a1v ** 3 / Py ** 2 * (M12 + m3) ** 2) ** (1 / 3)
            out.append(f'pair {M12:.1f}: m3 {m3:.2f}')
        print(f'  {lab} {a1v:.2f} au: ' + '; '.join(out))
