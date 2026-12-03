"""Light-travel fits for the systems of the 30-40 ppt sweep (etv_sweep_band30.py) whose two eclipses move together:
R1233, R1386, R1251 and R959 (sector-level reduced chi-square about a line > 5 and secondary-on-primary slope
within 0.15 of +1).
Data: the sweep's sector means (timing/etv-sweep-band30-sectors.csv), primaries and secondaries together, each
kind with its own offset, errors with a 0.5 min floor. Models: a line; a parabola; and a circular light-travel orbit
on a grid of outer periods (amplitude and phase linear), then an eccentric one (e, omega free) at the best
circular periods. For each accepted orbit: the projected semi-major axis of the pair's orbit about the triple's
centre and the mass function f(m3) = (a12 sin i)^3 / P_out^2.
Needs numpy, pandas, scipy. Run from the repository root; prints what is kept in timing/band30-ltt-output.txt."""
import numpy as np, pandas as pd
from scipy.optimize import least_squares

OUT = 'reviews/duet-findings/timing/'
IDS = ['R1233', 'R1386', 'R1251', 'R959']
S = pd.read_csv(OUT + 'etv-sweep-band30-sectors.csv')


def design(d, extra):
    X = [np.ones(len(d)), (d.kind == 'sec').astype(float).values, (d.btjd.values - 3000) / 1000] + extra
    return np.vstack(X).T


def lsq(d, extra):
    y = d.oc_min.values; e = np.hypot(d.err_min.values, 0.5); X = design(d, extra)
    c, *_ = np.linalg.lstsq(X / e[:, None], y / e, rcond=None)
    return float(np.sum(((y - X @ c) / e) ** 2)), c


def kep(t, P, e, w, tp):
    M = 2 * np.pi * (t - tp) / P; E = M.copy()
    for _ in range(40):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return (1 - e * e) / (1 + e * np.cos(nu)) * np.sin(nu + w) + e * np.sin(w)


for rid in IDS:
    d = S[S.review_id == rid].sort_values('btjd').reset_index(drop=True)
    t = d.btjd.values; n = len(d); span = (t.max() - t.min()) / 365.25
    c1, _ = lsq(d, []); c2, cq = lsq(d, [((t - 3000) / 1000) ** 2])
    print(f"{rid}: {n} sector means ({(d.kind == 'pri').sum()} primary, {(d.kind == 'sec').sum()} secondary) over {span:.1f} yr; "
          f"line chi2 {c1:.1f} for {n - 3}, parabola {c2:.1f} for {n - 4}")
    grid = np.exp(np.linspace(np.log(150), np.log(12000), 1500)); ch = []
    for P in grid:
        ph = 2 * np.pi * t / P
        ch.append(lsq(d, [np.sin(ph), np.cos(ph)])[0])
    ch = np.array(ch); i0 = int(np.argmin(ch))
    ok = grid[ch <= ch[i0] + 9]
    # local minima within delta chi2 9 of the best
    loc = [i for i in range(1, len(grid) - 1) if ch[i] <= ch[i - 1] and ch[i] <= ch[i + 1] and ch[i] <= ch[i0] + 9]
    print(f"  circular: best P_out {grid[i0]:.0f} d ({grid[i0] / 365.25:.2f} yr), chi2 {ch[i0]:.1f} for {n - 5}; "
          f"periods within delta chi2 9: {ok.min():.0f}-{ok.max():.0f} d; local minima " +
          ', '.join(f'{grid[i]:.0f} d ({ch[i]:.1f})' for i in loc[:8]))
    amp = []
    for P in grid:
        ph = 2 * np.pi * t / P; c = lsq(d, [np.sin(ph), np.cos(ph)])[1]; amp.append(np.hypot(c[3], c[4]))
    amp = np.array(amp); fmg = (amp * 60 / 499.005) ** 3 / (grid / 365.25) ** 2
    phys = (ch <= ch[i0] + 9) & (fmg <= 1.0)
    if phys.any():
        print(f"  circular with f(m3) <= 1 M_sun and delta chi2 <= 9: P_out {grid[phys].min():.0f}-{grid[phys].max():.0f} d "
              f"({grid[phys].min() / 365.25:.1f}-{grid[phys].max() / 365.25:.1f} yr), semi-amplitude {amp[phys].min():.1f}-{amp[phys].max():.1f} min, "
              f"f(m3) {fmg[phys].min():.3f}-{fmg[phys].max():.3f} M_sun; best such: {grid[phys][np.argmin(ch[phys])]:.0f} d "
              f"(chi2 {ch[phys].min():.1f})")
    for i in sorted(loc, key=lambda j: ch[j])[:3]:
        P = grid[i]; ph = 2 * np.pi * t / P; cc, c = lsq(d, [np.sin(ph), np.cos(ph)])
        A = np.hypot(c[3], c[4]); a = A * 60 / 499.005; fm = a ** 3 / (P / 365.25) ** 2
        line = f"    P_out {P:.0f} d: semi-amplitude {A:.1f} min, a12 sin i {a:.2f} au, f(m3) {fm:.3f} M_sun"
        if n >= 7:
            y = d.oc_min.values; e = np.hypot(d.err_min.values, 0.5); g = (d.kind == 'sec').astype(float).values

            def res(p):
                return (y - (p[0] + p[1] * g + p[2] * (t - 3000) / 1000 + p[3] * kep(t, p[4], min(abs(p[5]), 0.9), p[6], p[7]))) / e
            best = None
            for e0 in (0.1, 0.4, 0.7):
                for w0 in (0, 2, 4):
                    for tp0 in np.linspace(t.min(), t.min() + P, 4, endpoint=False):
                        r = least_squares(res, [c[0], c[1], c[2], A, P, e0, w0, tp0], x_scale=[1, 1, 1, 1, P / 20, 0.1, 0.5, P / 10])
                        cst = np.sum(r.fun ** 2)
                        if best is None or cst < best[0]:
                            best = (cst, r.x)
            cst, p = best; ae = abs(p[3]) * 60 / 499.005; fme = ae ** 3 / (p[4] / 365.25) ** 2
            line += (f"; eccentric from here: P_out {p[4]:.0f} d, e {min(abs(p[5]), 0.9):.2f}, A {abs(p[3]):.1f} min, "
                     f"chi2 {cst:.1f} for {n - 8}, f(m3) {fme:.3f} M_sun")
        print(line)
    if rid == 'R959':
        q = cq[3] / 1e6 * 1440 ** -1   # min per d^2 -> d per d^2
        P_in = 0.846766
        print(f"  parabola: curvature {cq[3]:+.2f} min per (1000 d)^2, i.e. dP/dt {2 * cq[3] / 1e6 / 1440 * P_in * 365.25:+.2e} d/yr "
              f"(dP/P {2 * cq[3] / 1e6 / 1440 * 365.25:+.2e} per yr)")
