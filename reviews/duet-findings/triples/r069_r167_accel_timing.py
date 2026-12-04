"""R069 and R167: line-of-sight acceleration from the curvature of the eclipse times, set beside Gaia DR4's
sky-plane acceleration (NssAccelerationAstro, JerkColour) and its epoch-velocity drift (triples/dr4-accel-r069-r167.csv).
Times: timing/ffi-ltt-2026.csv. Model: polynomial in time about J2017.5 (BTJD 936.875, the DR4 reference epoch) plus
cycle count and a secondary offset; eclipses with errors above 5 min dropped; jitter added in quadrature so the
quadratic model reaches a reduced chi2 of 1. The quadratic term is the light-travel curvature, tau'' = a_los / c
(positive = accelerating away). With the sky-plane acceleration (photocentre, a lower limit on the pair's when the third
body gives light) this gives the pair's full 3-D acceleration, G*m3/r^2, so m3 = a r^2 / (4 pi^2) in Msun, au, yr.
For a circular outer orbit the jerk and acceleration fix the period, |j| = (2 pi / P) |a|, and Kepler's law with
the pair's mass then fixes r and m3 together; that solution is drawn by Monte Carlo from the quoted errors (the
cubic timing fit gives the line-of-sight terms; for R167, whose cubic term is not significant, only the sky-plane jerk is
used, so its period is an upper limit and m3 with it). Pair masses 2.4 +/- 0.4 Msun (eclipsing SB1s, mass functions
0.139 and 0.126). Needs numpy, pandas. Run from the repository root:
  python3 reviews/duet-findings/triples/r069_r167_accel_timing.py > reviews/duet-findings/triples/r069-r167-accel-timing-output.txt"""
import numpy as np, pandas as pd

E = pd.read_csv('reviews/duet-findings/timing/ffi-ltt-2026.csv')
G = pd.read_csv('reviews/duet-findings/triples/dr4-accel-r069-r167.csv').set_index('review_id')
T0 = 936.875; C_AU_DAY = 173.1446; YR = 365.25; KMS = 4.740470  # 1 au/yr = 4.74 km/s


def fit(d, s, deg):
    t = d.t_mid_btjd.values; x = (t - T0) / YR
    cols = [np.ones(len(d)), d.cycle.values - d.cycle.values.mean(), (d.kind == 'secondary').values * 1.0]
    cols += [x ** k for k in range(2, deg + 1)]
    B = np.column_stack(cols); A = B / s[:, None]
    c, *_ = np.linalg.lstsq(A, t / s, rcond=None); cov = np.linalg.inv(A.T @ A); r = (t - B @ c) / s
    return c, cov, float(r @ r), len(d) - B.shape[1]


for rid in ('R069', 'R167'):
    d = E[(E.review_id == rid) & (E.err_min < 5)].reset_index(drop=True); e = d.err_min.values / 1440; g = G.loc[rid]
    jit = 0.0
    for jit in np.arange(0, 600, 1.0):
        s = np.hypot(e, jit / 86400)
        if fit(d, s, 2)[2] <= fit(d, s, 2)[3]:
            break
    print(f'\n{rid}: {len(d)} eclipses, sectors {sorted(int(v) for v in d.sector.unique())}, '
          f'BTJD {d.t_mid_btjd.min():.0f}-{d.t_mid_btjd.max():.0f}; jitter {jit:.0f} s')
    for deg in (1, 2, 3):
        c, cov, chi, dof = fit(d, s, deg)
        line = f'  degree {deg}: chi2 {chi:6.1f} for {dof}'
        if deg >= 2:
            q, qe = c[3], np.sqrt(cov[3, 3])  # days per yr^2
            a, ae = 2 * q * C_AU_DAY, 2 * qe * C_AU_DAY  # au/yr^2
            line += f'; a_los {a:+.3f} +/- {ae:.3f} au/yr2 ({a * KMS:+.2f} +/- {ae * KMS:.2f} km/s/yr) at J2017.5'
            if deg == 3:
                j, je = 6 * c[4] * C_AU_DAY, 6 * np.sqrt(cov[4, 4]) * C_AU_DAY
                line += f', jerk {j:+.3f} +/- {je:.3f} au/yr3'
            if deg == 2:
                aq, aqe = a, ae
            if deg == 3:
                a3, a3e, j3, j3e = a, ae, j, je
        print(line)
    ax, ay = g.acc_ra_masyr2 / g.parallax_mas, g.acc_dec_masyr2 / g.parallax_mas
    sky = np.hypot(ax, ay); skye = np.hypot(ax * g.acc_ra_err, ay * g.acc_dec_err) / sky / g.parallax_mas
    jsky = np.hypot(g.jerk_ra_masyr3, g.jerk_dec_masyr3) / g.parallax_mas
    tot = np.hypot(sky, aq); tote = np.hypot(sky * skye, aq * aqe) / tot
    print(f'  Gaia DR4 sky-plane acceleration {sky:.3f} +/- {skye:.3f} au/yr2 (jerk {jsky:.3f} au/yr3); '
          f'3-D acceleration with the timing {tot:.3f} +/- {tote:.3f} au/yr2, '
          f'{np.degrees(np.arctan2(aq, sky)):+.0f} deg out of the sky plane')
    gd, gde = g.gamma_drift_kms_yr, g.gamma_drift_err
    print(f'  Gaia epoch-velocity drift BTJD {g.rv_btjd_min:.0f}-{g.rv_btjd_max:.0f}: {gd:+.2f} +/- {gde:.2f} km/s/yr '
          f'against the timing\'s {aq * KMS:+.2f}: {(aq * KMS - gd) / np.hypot(gde, aqe * KMS):.1f} sigma apart')
    print('  third body for that 3-D acceleration (m3 = a r^2 / 4pi^2), r = current separation:')
    for r in (5, 8, 12, 16, 20, 25):
        print(f'    r {r:2d} au: m3 {tot * r * r / (4 * np.pi ** 2):.2f} Msun')

    rng = np.random.default_rng(1); N = 20000
    axs = rng.normal(g.acc_ra_masyr2, g.acc_ra_err, N) / g.parallax_mas; ays = rng.normal(g.acc_dec_masyr2, g.acc_dec_err, N) / g.parallax_mas
    jxs = rng.normal(g.jerk_ra_masyr3, g.jerk_ra_err, N) / g.parallax_mas; jys = rng.normal(g.jerk_dec_masyr3, g.jerk_dec_err, N) / g.parallax_mas
    use_los = (rid == 'R069')
    al = rng.normal(a3, a3e, N) if use_los else rng.normal(aq, aqe, N); jl = rng.normal(j3, j3e, N) if use_los else 0.0
    A = np.sqrt(axs ** 2 + ays ** 2 + al ** 2); J = np.sqrt(jxs ** 2 + jys ** 2 + jl ** 2)
    P = 2 * np.pi * A / J; M12 = rng.normal(2.4, 0.4, N); m3 = np.full(N, 0.5)
    for _ in range(40):
        r = ((M12 + m3) * P ** 2) ** (1 / 3); m3 = A * r ** 2 / (4 * np.pi ** 2)
    q = lambda v: np.percentile(v, [16, 50, 84])
    tag = 'with the line-of-sight jerk from the cubic fit' if use_los else 'sky-plane jerk only (upper limits)'
    print(f'  circular outer orbit, {tag}: |a| {q(A)[1]:.3f} au/yr2, |j| {q(J)[1]:.3f} au/yr3 -> '
          f'P3 {q(P)[1]:.0f} ({q(P)[0]:.0f}-{q(P)[2]:.0f}) yr, r {q(r)[1]:.1f} ({q(r)[0]:.1f}-{q(r)[2]:.1f}) au, '
          f'm3 {q(m3)[1]:.2f} ({q(m3)[0]:.2f}-{q(m3)[2]:.2f}) Msun, light-travel semi-amplitude up to '
          f'{np.median(r * m3 / (M12 + m3)) * 499.005 / 60:.1f} min')
