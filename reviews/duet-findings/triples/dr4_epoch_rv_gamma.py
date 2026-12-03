"""Gaia DR4's epoch radial velocities of single-lined eclipsing pairs, fitted for the systemic-velocity change that a
tertiary on the eclipse-timing orbit must cause.

Data: triples/dr4-epoch-rv/<id>.csv, Gaia DR4's per-transit velocities as served by ESA's archive (copied over by the
house). Only rows with rv_validity_flag true are used. obs_time_rv is TCB days from J2010.0 (BJD 2455197.5), so
BTJD = obs_time_rv - 1802.5 (checked on R1842, whose epoch velocities return DR4's own periastron and argument).

Each pair's own orbit is fitted with its period fixed at the eclipse period and K, sqrt(e) cos w, sqrt(e) sin w and the
periastron time free; the systemic velocity gamma(t) is then
  const   one constant,
  quad    a quadratic in time,
  ltt     the timing's light-travel orbit, v = c d(delay)/dt, at its own amplitude (no outer parameter free),
  ltt*s   the same curve with its scale s free,
  rvcirc  a circular outer orbit fitted to the velocities alone (period on a grid, amplitude and phase free).
For R630 and R423 the timing orbits are timing/ruwe_wobble.py's circular fits (every outer period within
delta chi2 < 4 of the best, the same times and jitter as timing/etv_orbits.py). R417 and R220 have no light-travel
orbit; their rows test only for a systemic change (const against quad and rvcirc).
An extra error (jitter) is added in quadrature where the constant-gamma fit has chi2/dof > 1, so the comparisons are
not driven by underestimated errors; both raw and jittered chi2 are printed.
Needs numpy, scipy. Run from the repository root; prints what is kept in triples/dr4-epoch-rv-gamma-output.txt.
"""
import os, sys
import numpy as np
from scipy.optimize import least_squares

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'timing'))
from ruwe_wobble import circ_fits

C_KMS = 299792.458
PECL = {'R630': 9.19855, 'R423': 6.30814, 'R417': 13.03372, 'R220': 15.82020, 'R596': 5.33939, 'R1831': 4.632931,
        'R1259': 6.37993}
# line-of-sight acceleration that the curved eclipse times imply if they are light travel (km/s per yr)
SLOPE_PRED = {'R596': -0.25, 'R1831': +0.46, 'R1259': -0.72}


def load(rid):
    d = np.genfromtxt(os.path.join(HERE, 'dr4-epoch-rv', rid + '.csv'), delimiter=',', names=True, dtype=None,
                      encoding='utf-8')
    ok = np.array([str(x).strip('"').lower() == 'true' for x in d['rv_validity_flag']])
    return d['obs_time_rv'][ok] - 1802.5, d['radial_velocity'][ok], d['radial_velocity_error'][ok]


def kepE(M, e):
    E = M.copy()
    for _ in range(40):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E


def inner(p, t, P):
    K, sq, cq, tp = p
    e = min(sq * sq + cq * cq, 0.9); w = np.arctan2(sq, cq)
    E = kepE(2 * np.pi * (t - tp) / P, e)
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return K * (np.cos(nu + w) + e * np.cos(w))


def fit(t, v, s, P, gam_basis, fixed=None, start=None):
    """gam_basis: columns of a linear model for gamma(t) (solved linearly at each step); fixed: a fixed gamma curve
    added; start: the inner orbit to start from (otherwise 16 starts over K and periastron)."""
    fx = np.zeros_like(t) if fixed is None else fixed
    best = None
    starts = [start] if start is not None else [[K0, 0.1, 0.1, tp0] for tp0 in np.linspace(0, P, 8, endpoint=False)
                                                for K0 in (30.0, 60.0)]
    for p_init in starts:
        if True:
            def res(p):
                r = v - fx - inner(p, t, P)
                X = gam_basis / s[:, None]
                c = np.linalg.lstsq(X, r / s, rcond=None)[0]
                return r / s - X @ c
            f = least_squares(res, p_init)
            c2 = float(np.sum(f.fun ** 2))
            if best is None or c2 < best[0]:
                best = (c2, f.x)
    return best


def report(rid, ltt_curves=None):
    t, v, s0 = load(rid)
    P = PECL[rid]; n = len(t); one = np.ones((n, 1))
    c0, p0 = fit(t, v, s0, P, one)
    jit = 0.0
    if c0 / (n - 5) > 1:
        lo, hi = 0.0, 30.0
        for _ in range(50):
            jit = (lo + hi) / 2
            c, _ = fit(t, v, np.hypot(s0, jit), P, one, start=p0)
            lo, hi = (jit, hi) if c / (n - 5) > 1 else (lo, jit)
    s = np.hypot(s0, jit)
    yr = 2016.0 + (t - 389.0) / 365.25
    print(f"{rid}: {n} valid epochs {yr.min():.2f}-{yr.max():.2f}, median error {np.median(s0):.2f} km/s; "
          f"inner P fixed {P} d, K {abs(p0[0]):.2f} km/s, e {p0[1]**2 + p0[2]**2:.3f}; jitter {jit:.2f} km/s")
    tq = (t - t.mean()) / 1000
    out = {}
    for lab, B in (('const', one), ('quad', np.column_stack([one, tq, tq ** 2]))):
        out[lab] = (fit(t, v, s0, P, B)[0], fit(t, v, s, P, B)[0], B.shape[1] + 4)
        print(f"   {lab:6s} chi2 {out[lab][0]:7.1f} (with jitter {out[lab][1]:6.1f}) for {n - out[lab][2]} dof")
    # free circular outer orbit from the velocities alone
    grid = np.geomspace(300, 8000, 120); rc = []
    for P3 in grid:
        ph = 2 * np.pi * t / P3
        B = np.column_stack([one, np.sin(ph), np.cos(ph)])
        c2, p = fit(t, v, s, P, B, start=p0)
        r = v - inner(p, t, P)
        cc = np.linalg.lstsq(B / s[:, None], r / s, rcond=None)[0]
        rc.append((P3, c2, np.hypot(cc[1], cc[2])))
    rc = np.array(rc); kb = np.argmin(rc[:, 1])
    okp = rc[rc[:, 1] < rc[kb, 1] + 4, 0]
    print(f"   rvcirc best P3 {rc[kb, 0]:.0f} d, K3 {rc[kb, 2]:.1f} km/s, chi2 {rc[kb, 1]:.1f} for {n - 7} dof "
          f"(jittered; const {out['const'][1]:.1f}); P3 within delta chi2 4: {okp.min():.0f}-{okp.max():.0f} d")
    if ltt_curves is None:
        return
    print("   timing orbit's own systemic curve (jittered chi2; scale s free, 1 sigma):")
    rows = []
    for P3, chi2t, amp, tp in ltt_curves:
        K3 = 2 * np.pi * amp / (P3 * 86400) * C_KMS
        g = K3 * np.cos(2 * np.pi * (t - tp) / P3)
        c_fix = fit(t, v, s, P, one, fixed=g, start=p0)[0]
        c_s = fit(t, v, s, P, np.column_stack([one, g]), start=p0)
        r = v - inner(c_s[1], t, P)
        X = np.column_stack([one, g]) / s[:, None]
        cov = np.linalg.inv(X.T @ X)
        sc = np.linalg.lstsq(X, r / s, rcond=None)[0][1]
        rows.append((P3, chi2t, K3, c_fix, c_s[0], sc, np.sqrt(cov[1, 1])))
    rows = np.array(rows)
    for k in np.unique(np.linspace(0, len(rows) - 1, 9).round().astype(int)):
        P3, chi2t, K3, cf, cs, sc, se = rows[k]
        print(f"     P3 {P3:6.0f} d (timing chi2 {chi2t:5.1f}): K3 {K3:5.1f} km/s, ltt chi2 {cf:6.1f} "
              f"(dchi2 vs const {cf - out['const'][1]:+6.1f}), ltt*s chi2 {cs:6.1f}, s = {sc:+.2f} +- {se:.2f}")
    k = np.argmin(rows[:, 3])
    print(f"   best timing period for the velocities: P3 {rows[k, 0]:.0f} d, ltt chi2 {rows[k, 3]:.1f} "
          f"(const {out['const'][1]:.1f}); ltt chi2 over the allowed periods {rows[:, 3].min():.1f}-{rows[:, 3].max():.1f}; "
          f"scale s over the allowed periods {rows[:, 5].min():+.2f} to {rows[:, 5].max():+.2f}")
    return rows


if __name__ == '__main__':
    for rid in ('R630', 'R423'):
        ok, _ = circ_fits(rid)
        report(rid, ok)
        print()
    for rid in ('R417', 'R220'):
        report(rid)
        print()
    print("Curved eclipse times read as light travel: the systemic slope they predict against the velocities' own")
    for rid in ('R596', 'R1831', 'R1259'):
        t, v, s0 = load(rid); P = PECL[rid]; n = len(t); one = np.ones((n, 1))
        c0, p0 = fit(t, v, s0, P, one)
        jit = 0.0
        if c0 / (n - 5) > 1:
            lo, hi = 0.0, 60.0
            for _ in range(50):
                jit = (lo + hi) / 2
                c, _ = fit(t, v, np.hypot(s0, jit), P, one, start=p0)
                lo, hi = (jit, hi) if c / (n - 5) > 1 else (lo, jit)
        s = np.hypot(s0, jit); ty = (t - t.mean()) / 365.25
        B = np.column_stack([one, ty])
        c1, p1 = fit(t, v, s, P, B, start=p0)
        X = B / s[:, None]; r = v - inner(p1, t, P)
        sl = np.linalg.lstsq(X, r / s, rcond=None)[0][1]; se = np.sqrt(np.linalg.inv(X.T @ X)[1, 1])
        pr = SLOPE_PRED[rid]
        print(f"   {rid}: {n} epochs, median error {np.median(s0):.2f} km/s, jitter {jit:.2f}; K {abs(p0[0]):.1f} km/s; "
              f"slope {sl:+.2f} +- {se:.2f} km/s/yr against {pr:+.2f} predicted ({(sl - pr) / se:+.1f} sigma; "
              f"zero at {sl / se:+.1f} sigma)")
