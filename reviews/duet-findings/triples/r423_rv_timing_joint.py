"""R423: can any light-travel orbit fit both the eclipse times and Gaia DR4's epoch velocities?

Times: the 16 pre-2026 QLP primary times (timing/etv4-times.csv) and the 7 sector 109-110 times from SPOC full-frame
images (timing/ffi-times.csv, sectors > 100), 30 s jitter, as in timing/etv_2026.py's refit. For a light-travel
orbit of period P3, eccentricity e and periastron time tp the delay is linear in A cos w and A sin w, so at each
(P3, e, tp) on a grid (P3 400-7300 d, e 0-0.6, 16 periastron phases) the times are fitted linearly (a line plus
the two terms), and the orbit's systemic curve v = c d(delay)/dt, with nothing free, is put into DR4's 59 valid
epoch velocities (triples/dr4-epoch-rv/R423.csv; the 6.30814-d inner orbit refitted with a constant, 0.24 km/s
jitter, triples/dr4_epoch_rv_gamma.py). Printed per P3: the best timing chi2, the best velocity chi2 among orbits
within delta chi2 4 of that timing best, the best joint chi2, and the velocities' own 2-sigma limit on a circular
orbit's semi-amplitude K3 against the smallest K3 the times allow there; then the orbits that fit both, and their
forecast O - C for 2027-2028 against the linear ephemeris of the 23 times. Needs numpy, scipy. Run from the
repository root; prints what is kept in triples/r423-rv-timing-joint-output.txt.
"""
import os, sys
import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dr4_epoch_rv_gamma import load, fit, kepE, C_KMS

T = os.path.join(HERE, '..', 'timing')
a = pd.read_csv(os.path.join(T, 'etv4-times.csv')); a = a[a.rid == 'R423']
b = pd.read_csv(os.path.join(T, 'ffi-times.csv')); b = b[(b.rid == 'R423') & (b.sector > 100)]
tt = np.r_[a.t_mid_btjd.values, b.t_mid_btjd.values]; E = np.r_[a.cycle.values, b.cycle.values].astype(float)
st = np.hypot(np.r_[a.err_s.values, b.err_s.values], 30.0) / 86400
t, v, s0 = load('R423'); s = np.hypot(s0, 0.24); one = np.ones((len(t), 1)); P_IN = 6.30814
c_const, p0 = fit(t, v, s, P_IN, one)


def basis(x, P3, e, tp):
    Ea = kepE(np.mod(2 * np.pi * (x - tp) / P3, 2 * np.pi), e)
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(Ea / 2), np.sqrt(1 - e) * np.cos(Ea / 2))
    r = (1 - e * e) / (1 + e * np.cos(nu))
    return r * np.sin(nu), r * np.cos(nu) + e


X0 = np.column_stack([np.ones_like(tt), E])
lin = np.linalg.lstsq(X0 / st[:, None], tt / st, rcond=None)[0]
c_lin = np.sum(((tt - X0 @ lin) / st) ** 2)
print(f"times: {len(tt)} (16 QLP + 7 FFI), linear ephemeris chi2 {c_lin:.1f}; velocities: {len(t)} epochs, constant "
      f"gamma chi2 {c_const:.1f} for {len(t) - 5}")
rows = []
for P3 in np.geomspace(400, 7300, 40):
    for e in (0.0, 0.15, 0.3, 0.45, 0.6):
        for tp in np.linspace(0, P3, 1 if e == 0 else 16, endpoint=False):
            u1, u2 = basis(tt, P3, e, tp)
            if e == 0:   # circular: free phase through sin and cos of the mean anomaly
                ph = 2 * np.pi * tt / P3; u1, u2 = np.sin(ph), np.cos(ph)
            X = np.column_stack([X0, u1, u2])
            c = np.linalg.lstsq(X / st[:, None], tt / st, rcond=None)[0]
            ct = np.sum(((tt - X @ c) / st) ** 2)
            h = 0.05
            if e == 0:
                g = C_KMS * (2 * np.pi / P3) * (c[2] * np.cos(2 * np.pi * t / P3) - c[3] * np.sin(2 * np.pi * t / P3))
            else:
                p1, q1 = basis(t + h, P3, e, tp); p2, q2 = basis(t - h, P3, e, tp)
                g = C_KMS * (c[2] * (p1 - p2) + c[3] * (q1 - q2)) / (2 * h)
            amp = np.hypot(c[2], c[3]) * 86400
            rows.append((P3, e, tp, ct, amp, g, c))
print(f"{len(rows)} timing orbits on the grid")
best_t = min(r[3] for r in rows)
out = []; survivors = []
for P3 in sorted(set(r[0] for r in rows)):
    R = [r for r in rows if r[0] == P3]
    kb = min(R, key=lambda r: r[3])
    good = [r for r in R if r[3] < kb[3] + 4]
    cv = [(fit(t, v, s, P_IN, one, fixed=r[5], start=p0)[0], r) for r in good]
    survivors.extend((x[0] + x[1][3], x[1]) for x in cv)
    vbest = min(cv, key=lambda x: x[0])
    joint = min(x[0] + x[1][3] for x in cv)
    # velocities' own limit on a circular orbit at this period (free phase), 2 sigma on K3
    ph = 2 * np.pi * t / P3
    cc, pp = fit(t, v, s, P_IN, np.column_stack([one, np.sin(ph), np.cos(ph)]), start=p0)
    from dr4_epoch_rv_gamma import inner
    B = np.column_stack([one, np.sin(ph), np.cos(ph)]) / s[:, None]
    cf = np.linalg.lstsq(B, (v - inner(pp, t, P_IN)) / s, rcond=None)[0]
    cov = np.linalg.inv(B.T @ B)
    K3 = np.hypot(cf[1], cf[2]); K3e = np.sqrt(0.5 * (cov[1, 1] + cov[2, 2]))
    kc = [r for r in R if r[1] == 0][0]
    K3t = C_KMS * 2 * np.pi * kc[4] / (P3 * 86400)
    out.append((P3, kb[3], vbest[0], joint, K3 + 2 * K3e, K3t, kc[3]))
print("   P3_d  best_timing_chi2  best_rv_chi2_among_timing_ok  best_joint  rv_K3_2sig  circ_timing_K3 (its chi2)")
for o in out:
    print(f"{o[0]:7.0f} {o[1]:12.1f} {o[2]:16.1f} {o[3]:20.1f} {o[4]:10.2f} {o[5]:10.2f} ({o[6]:.1f})")
O = np.array(out)
kj = np.argmin(O[:, 3])
print(f"\nBest timing chi2 anywhere {best_t:.1f}; best joint {O[kj, 3]:.1f} at P3 {O[kj, 0]:.0f} d, against "
      f"{best_t:.1f} + {c_const:.1f} = {best_t + c_const:.1f} for the times and the velocities fitted separately "
      f"(delta chi2 {O[kj, 3] - best_t - c_const:+.1f}).")
okp = O[O[:, 1] < best_t + 4]
print(f"Over the outer periods the times allow (delta chi2 < 4: {okp[:, 0].min():.0f}-{okp[:, 0].max():.0f} d) the "
      f"velocities' best chi2 is {okp[:, 2].min():.1f}-{okp[:, 2].max():.1f} against {c_const:.1f} for a constant gamma.")

M12 = 0.929 * 1.6   # timing/etv_2026.py: the pair from the primary's TIC mass


def m3min(amp_s, P3):
    fm = (amp_s / 499.005) ** 3 / (P3 / 365.25) ** 2
    lo, hi = 0.0, 50.0
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if m ** 3 / (M12 + m) ** 2 < fm else (lo, m)
    return m


sv = [(j, r) for j, r in survivors if j < best_t + c_const + 4]
print(f"\nOrbits fitting both within delta chi2 4 of the separate fits: {len(sv)}")
if sv:
    P3s = np.array([r[0] for _, r in sv]); es = np.array([r[1] for _, r in sv]); am = np.array([r[4] for _, r in sv])
    mm = np.array([m3min(r[4], r[0]) for _, r in sv])
    print(f"   P3 {P3s.min():.0f}-{P3s.max():.0f} d, e {es.min():.2f}-{es.max():.2f}, delay semi-amplitude {am.min():.0f}-{am.max():.0f} s, "
          f"minimum tertiary mass {mm.min():.2f}-{mm.max():.2f} M_sun (pair {M12:.2f} M_sun)")
    keep = mm <= 0.929
    print(f"   of these, with a tertiary no heavier than the {0.929} M_sun primary (as timing/etv_2026.py requires): {keep.sum()}"
          + (f"; P3 {P3s[keep].min():.0f}-{P3s[keep].max():.0f} d, e {es[keep].min():.2f}-{es[keep].max():.2f}" if keep.any() else ""))
    for (j, r), m in sorted(zip(sv, mm), key=lambda x: x[0][0])[:8]:
        yr_tp = 2016.0 + (r[2] - 389.0) / 365.25
        print(f"     joint chi2 {j:.1f}: P3 {r[0]:.0f} d, e {r[1]:.2f}, periastron {yr_tp:.1f} (mod P3), semi-amplitude {r[4]:.0f} s, m3 >= {m:.2f}")

# forecast: O - C against the linear ephemeris of all 23 times, for the orbits that fit both and for all the
# orbits the times alone allow (delta chi2 < 4), at dates in 2027-2028
dates = {y: (y - 2016.0) * 365.25 + 389.0 for y in (2027.0, 2027.5, 2028.0)}


def oc_at(r, x):
    P3, e, tp = r[0], r[1], r[2]; c = r[6]
    if e == 0:
        u1, u2 = np.sin(2 * np.pi * x / P3), np.cos(2 * np.pi * x / P3)
    else:
        u1, u2 = basis(np.array([x]), P3, e, tp); u1, u2 = u1[0], u2[0]
    Ex = (x - lin[0]) / lin[1]
    return (c[0] + c[1] * Ex + c[2] * u1 + c[3] * u2 - (lin[0] + lin[1] * Ex)) * 86400


allowed = [r for r in rows if r[3] < best_t + 4]
print("\nForecast O - C (s) against the linear ephemeris of all 23 times:")
for y, x in dates.items():
    a_ = [oc_at(r, x) for r in allowed]; b_ = [oc_at(r, x) for _, r in sv]
    print(f"   {y:.1f} (BTJD {x:.0f}): times alone {min(a_):+.0f} to {max(a_):+.0f}; times and velocities {min(b_):+.0f} to {max(b_):+.0f}")
