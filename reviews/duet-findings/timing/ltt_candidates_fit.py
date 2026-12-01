"""Light-travel orbits for R1608, R1259, R1125, R808 and R186 from their sector-mean eclipse times
(timing/ltt-candidates-sectors.csv and sec-pri-drift-sectors.csv, made by ltt_candidates_events.py and
sec_pri_drift_events.py).
For each system: chi2 of a linear ephemeris, a parabola, and a light-travel orbit (Irwin 1952; circular and
eccentric; a grid over the outer period, e, omega and periastron time with the amplitude, a line and the
secondary offset solved linearly at each point), all fitted to primaries and
secondaries together with one constant secondary offset. The secondary-minus-primary difference per sector tests the
alternative: apsidal motion moves the two eclipses in opposite directions, light travel moves them together.
Mass function f(m3) = (a12 sin i)^3 / P2^2 (au, yr); the minimum third mass is given for an inner pair of 1.5, 2 and
3 Msun. Prints to timing/ltt-candidates-fit-output.txt. Run from the repository root (numpy, pandas, scipy)."""
import sys
import numpy as np, pandas as pd
from scipy.optimize import least_squares, brentq

OUT = 'reviews/duet-findings/timing/'
C_AU_D = 173.144633  # au per day of light time
L = []
def say(s=''):
    print(s); L.append(s)


def kepler(M, e):
    E = M.copy()
    for _ in range(50):
        E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E


def ltt(t, P2, tp, e, w, A):
    """light-time delay in minutes, amplitude A (minutes, = a12 sin i / c), zero mean over the orbit"""
    M = 2 * np.pi * (t - tp) / P2
    E = kepler(np.mod(M, 2 * np.pi), e)
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return A * ((1 - e ** 2) / (1 + e * np.cos(nu)) * np.sin(nu + w) + e * np.sin(w))


def m3_min(f, m12):
    if f <= 1e-12:
        return 0.0
    if f >= 1e4 ** 3 / (m12 + 1e4) ** 2:
        return np.inf
    return brentq(lambda m3: m3 ** 3 / (m12 + m3) ** 2 - f, 1e-6, 1e4)


def fit_system(rid, s):
    s = s[s.err_min > 0].copy()
    t = s.btjd.values; y = s.oc_min.values; e = s.err_min.values; sec = (s.kind == 'sec').values.astype(float)
    tm = t.mean(); x = (t - tm) / 1000.0
    def lin_design(deg):
        cols = [x ** k for k in range(deg + 1)] + ([sec] if sec.any() else [])
        return np.vstack(cols).T
    out = {}
    for deg, name in ((1, 'linear'), (2, 'parabola')):
        X = lin_design(deg); W = 1 / e
        c, *_ = np.linalg.lstsq(X * W[:, None], y * W, rcond=None)
        out[name] = (np.sum(((y - X @ c) / e) ** 2), len(y) - X.shape[1], c)
    span = t.max() - t.min(); best = {}
    base = [np.ones_like(x), x] + ([sec] if sec.any() else [])
    W = 1 / e
    def solve(shape):
        X = np.vstack([shape] + base).T
        c, *_ = np.linalg.lstsq(X * W[:, None], y * W, rcond=None)
        return np.sum(((y - X @ c) / e) ** 2), c
    for P2 in np.geomspace(300, 6 * span, 200):
        for ee in np.r_[0.0, np.arange(0.1, 0.91, 0.1)]:
            for w in (np.r_[0.0] if ee == 0 else np.linspace(0, 2 * np.pi, 12, endpoint=False)):
                for tp in np.linspace(0, 1, 1 if ee == 0 else 24, endpoint=False):
                    if ee == 0:
                        X = np.vstack([np.sin(2 * np.pi * t / P2), np.cos(2 * np.pi * t / P2)] + base).T
                        c, *_ = np.linalg.lstsq(X * W[:, None], y * W, rcond=None)
                        ch = np.sum(((y - X @ c) / e) ** 2); A = np.hypot(c[0], c[1]); key = 'circ'
                        par = (P2, 0.0, 0.0, 0.0, A)
                    else:
                        ch, c = solve(ltt(t, P2, tm + tp * P2, ee, w, 1.0)); A = abs(c[0]); key = 'ecc'
                        par = (P2, ee, w, tp, A)
                    if key not in best or ch < best[key][0]:
                        best[key] = (ch, par)
    return s, out, best


if __name__ == '__main__':
    sm = pd.concat([pd.read_csv(OUT + 'ltt-candidates-sectors.csv'), pd.read_csv(OUT + 'sec-pri-drift-sectors.csv')])
    for rid in ('R1608', 'R1259', 'R1125', 'R808', 'R186'):
        s = sm[sm.review_id == rid]
        s, out, best = fit_system(rid, s)
        n = len(s); npri = (s.kind == 'pri').sum(); nsec = n - npri
        say(f"{rid}: {npri} primary and {nsec} secondary sector means, sectors {s.sector.min()}-{s.sector.max()}, "
            f"span {s.btjd.max() - s.btjd.min():.0f} d")
        for k in ('linear', 'parabola'):
            ch, dof, c = out[k]; say(f"   {k}: chi2 {ch:.1f} for {dof}")
        for k, np_ in (('circ', 5), ('ecc', 7)):
            if k in best:
                ch, (P2, ee, w, tp, A) = best[k]; dof = n - (np_ + (1 if nsec else 0)) - 1
                f = (A / 1440 * C_AU_D) ** 3 / (P2 / 365.25) ** 2
                m3 = ', '.join(f"{m3_min(f, m):.2f}" for m in (1.5, 2, 3))
                say(f"   light travel ({k}): chi2 {ch:.1f} for {dof}; P2 {P2:.0f} d, e {ee:.2f}, A {A:.1f} min, "
                    f"a12 sin i {A / 1440 * C_AU_D:.3f} au, f(m3) {f:.4f} Msun, m3 min {m3} Msun for m12 1.5/2/3")
        # secondary minus primary, same sector
        p = s[s.kind == 'pri'].set_index('sector'); q = s[s.kind == 'sec'].set_index('sector')
        both = p.index.intersection(q.index)
        if len(both) >= 3:
            d = q.loc[both, 'oc_min'] - p.loc[both, 'oc_min']; de = np.hypot(q.loc[both, 'err_min'], p.loc[both, 'err_min'])
            tt = p.loc[both, 'btjd']; W = 1 / de ** 2
            m = np.sum(W * d) / W.sum(); chc = np.sum(W * (d - m) ** 2)
            c = np.polyfit(tt / 365.25, d, 1, w=1 / de)
            sp = p.loc[both, 'oc_min']; r = np.corrcoef(sp, q.loc[both, 'oc_min'])[0, 1]
            say(f"   secondary minus primary over {len(both)} sectors: chi2 about a constant {chc:.1f} for {len(both) - 1}; "
                f"slope {c[0]:+.2f} min/yr; primary range {sp.max() - sp.min():.1f} min; corr(pri, sec) {r:+.2f}")
        say()
    open(OUT + 'ltt-candidates-fit-output.txt', 'w').write('\n'.join(L) + '\n')
