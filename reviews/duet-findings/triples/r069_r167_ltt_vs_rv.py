"""Do Gaia DR4's epoch velocities allow the short circular light-travel orbits that R069's and R167's eclipse times allow?
Each circular light-travel orbit fitted to the times (timing/ffi-ltt-2026.csv; linear ephemeris, secondary offset,
tau = c1 cos nt + c2 sin nt, the jitter of timing/ffi_ltt_2026_orbits.py) fixes the pair's outer velocity exactly,
v3(t) = c * dtau/dt, phase and amplitude included. That curve is added, with nothing free, to an inner Keplerian
(eclipse period fixed; K1, e, omega, T and gamma free) fitted to the DR4 epoch velocities
(triples/dr4-epoch-rv-r069-r167.csv, BTJD = obs_time_rv - 1802.5, all rows valid). Velocity errors take a jitter so the
inner orbit alone reaches a reduced chi2 of 1. Reported: delta chi2 of the velocities against no outer term, per period.
The long-orbit reading (triples/r069_r167_accel_timing.py) needs a drift of at most 0.5 km/s/yr, which these data allow.
Needs numpy, pandas, scipy. Run from the repository root:
  python3 reviews/duet-findings/triples/r069_r167_ltt_vs_rv.py > reviews/duet-findings/triples/r069-r167-ltt-vs-rv-output.txt"""
import numpy as np, pandas as pd
from scipy.optimize import least_squares

E = pd.read_csv('reviews/duet-findings/timing/ffi-ltt-2026.csv')
V = pd.read_csv('reviews/duet-findings/triples/dr4-epoch-rv-r069-r167.csv')
CKMS = 299792.458; JIT = {'R069': 18.0, 'R167': 179.0}; PECL = {'R069': 4.8007795, 'R167': 9.2828}


def kep(t, P, T, e, w, K):
    M = 2 * np.pi * (t - T) / P; Ea = M.copy()
    for _ in range(40):
        Ea -= (Ea - e * np.sin(Ea) - M) / (1 - e * np.cos(Ea))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(Ea / 2), np.sqrt(1 - e) * np.cos(Ea / 2))
    return K * (np.cos(nu + w) + e * np.cos(w))


def inner_fit(t, v, s, P, extra, start=None):
    best = None
    starts = [(start[0], start[2])] if start is not None else [(T0, w0) for T0 in np.linspace(0, P, 8, endpoint=False) for w0 in (0.5, 2.5, 4.5)]
    for T0, w0 in starts:
        if True:
            r = least_squares(lambda p: (v - extra - p[4] - kep(t, P, p[0], abs(p[1]) % 0.95, p[2], p[3])) / s,
                              [T0, 0.05, w0, np.ptp(v) / 2, np.mean(v)], max_nfev=2000)
            if best is None or r.cost < best.cost:
                best = r
    return 2 * best.cost, best.x


for rid in ('R069', 'R167'):
    d = E[(E.review_id == rid) & (E.err_min < 5)].reset_index(drop=True); tt = d.t_mid_btjd.values
    st = np.hypot(d.err_min.values / 1440, JIT[rid] / 86400)
    base = np.column_stack([np.ones(len(d)), d.cycle.values - d.cycle.values.mean(), (d.kind == 'secondary').values * 1.0])
    r = V[V.review_id == rid]; t = r.obs_time_rv.values - 1802.5; v = r.radial_velocity.values; e = r.radial_velocity_error.values
    P = PECL[rid]; jit = 0.0
    _, pj = inner_fit(t, v, e, P, 0.0)
    for jit in np.arange(0, 20, 0.1):
        s = np.hypot(e, jit)
        c0, _ = inner_fit(t, v, s, P, 0.0, pj)
        if c0 <= len(v) - 5:
            break
    s = np.hypot(e, jit); c0, p0 = inner_fit(t, v, s, P, 0.0)
    print(f'\n{rid}: {len(v)} DR4 epoch velocities, BTJD {t.min():.0f}-{t.max():.0f}; velocity jitter {jit:.1f} km/s; '
          f'inner orbit alone chi2 {c0:.1f} for {len(v) - 5} (K1 {abs(p0[3]):.1f} km/s, gamma {p0[4]:+.2f})')
    print('  circular light-travel orbit from the times -> its outer velocity in the Gaia years:')
    print('     P3 (d)  timing chi2  K3 (km/s)  outer swing over Gaia epochs (km/s)  velocity delta chi2')
    rows = []
    for P3 in np.exp(np.linspace(np.log(300), np.log(6000), 160)):
        n = 2 * np.pi / P3; B = np.column_stack([base, np.cos(n * tt), np.sin(n * tt)])
        c, *_ = np.linalg.lstsq(B / st[:, None], tt / st, rcond=None); res = (tt - B @ c) / st
        v3 = CKMS * n * (-c[3] * np.sin(n * t) + c[4] * np.cos(n * t))
        c1, _ = inner_fit(t, v, s, P, v3, p0)
        rows.append((P3, float(res @ res), CKMS * n * np.hypot(c[3], c[4]), np.ptp(v3), c1 - c0))
    R = pd.DataFrame(rows, columns=['P3', 'tchi2', 'K3', 'swing', 'dchi2'])
    ok = R[R.tchi2 < R.tchi2.min() + 4]
    for _, q in R.iloc[::8].iterrows():
        flag = ' *' if q.tchi2 < R.tchi2.min() + 4 else ''
        print(f'    {q.P3:7.0f}  {q.tchi2:9.1f}{flag:2s}  {q.K3:8.2f}  {q.swing:12.2f}  {q.dchi2:+24.1f}')
    print(f'  timing-allowed periods (* : timing chi2 within 4 of best, {len(ok)} of {len(R)}): velocity delta chi2 '
          f'{ok.dchi2.min():+.1f} to {ok.dchi2.max():+.1f}; allowed by both (delta chi2 < 9): '
          + (', '.join(f'{x:.0f}' for x in ok[ok.dchi2 < 9].P3.round(-1).unique()) or 'none') + ' d')
