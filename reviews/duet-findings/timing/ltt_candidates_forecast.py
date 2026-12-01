"""Forecast of R1608's, R1259's and R808's primary eclipse times in their next TESS sectors (2027), from the sector means in
timing/ltt-candidates-sectors.csv: a parabola (with its 1-sigma spread) and every light-travel orbit on the grid of
ltt_candidates_fit.py within delta-chi2 4 of the best one (range; 4 times the best reduced chi2
when that exceeds 1), kept only if the third star it needs is at most
2 Msun for a 2-Msun inner pair (a heavier one would outshine the eclipsing pair) and the triple is stable
(Mardling & Aarseth 2001). The parabola also gives dP/dt
and the line-of-sight acceleration c dP/dt / P it implies if it is light travel. The scale of the dynamical
(non-light-travel) delay at the best orbit is (P1^2/P2)(m3/m123)(1-e2^2)^-1.5/(2 pi) (Borkovits et al. 2016). O-C in minutes against each system's linear
ephemeris in that file. Sector mid-times are approximate: sector 110 began 2026 day 304 and sectors 100-110 average
27.1 d, so sector N's middle is near BTJD 4358 + 27.1 (N - 110). Next sectors from tess-point (tess_stars2px).
Prints to timing/ltt-candidates-forecast-output.txt. Run from the repository root (numpy, pandas)."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
from ltt_candidates_fit import ltt, m3_min, C_AU_D

OUT = 'reviews/duet-findings/timing/'
NEXT = {'R1608': (119, 125, 126), 'R1259': (116,), 'R808': (117, 118, 119, 120)}
L = []
def say(s=''):
    print(s); L.append(s)

sm = pd.read_csv(OUT + 'ltt-candidates-sectors.csv')
for rid, secs in NEXT.items():
    s = sm[(sm.review_id == rid) & (sm.err_min > 0)]
    t = s.btjd.values; y = s.oc_min.values; e = s.err_min.values; sec = (s.kind == 'sec').values.astype(float)
    tm = t.mean(); x = (t - tm) / 1000.0; W = 1 / e
    tf = np.array([4358 + 27.1 * (n - 110) for n in secs]); xf = (tf - tm) / 1000.0
    X = np.vstack([np.ones_like(x), x, x ** 2] + ([sec] if sec.any() else [])).T
    c, *_ = np.linalg.lstsq(X * W[:, None], y * W, rcond=None)
    nq = X.shape[1]; ch = np.sum(((y - X @ c) / e) ** 2); cov = np.linalg.inv((X * W[:, None]).T @ (X * W[:, None])) * max(1, ch / (len(y) - nq))
    Xf = np.vstack([np.ones_like(xf), xf, xf ** 2] + ([0 * xf] if sec.any() else [])).T
    pf = Xf @ c; pe = np.sqrt(np.einsum('ij,jk,ik->i', Xf, cov, Xf))
    ev = pd.read_csv(OUT + 'ltt-candidates-events.csv'); P = float(ev[ev.review_id == rid].P.iloc[0])
    k = c[2] / 1e6 / 1440; ke = np.sqrt(cov[2, 2]) / 1e6 / 1440
    dPdt, dPe = 2 * k * P, 2 * ke * P
    acc = 299792.458 * dPdt * 365.25 / P
    say(f"{rid}: parabola chi2 {ch:.1f} for {len(y) - nq}; dP/dt {dPdt:+.2e} +- {dPe:.1e}; as light travel, "
        f"line-of-sight acceleration {acc:+.2f} +- {abs(acc) * dPe / abs(dPdt):.2f} km/s/yr")
    base = [np.ones_like(x), x] + ([sec] if sec.any() else [])
    span = t.max() - t.min(); rows = []
    for P2 in np.geomspace(300, 6 * span, 200):
        for ee in np.r_[0.0, np.arange(0.1, 0.91, 0.1)]:
            for w in (np.r_[0.0] if ee == 0 else np.linspace(0, 2 * np.pi, 12, endpoint=False)):
                for tp in np.linspace(0, 1, 4 if ee == 0 else 12, endpoint=False):
                    sh = ltt(t, P2, tm + tp * P2, ee, w + (np.pi / 2 if ee == 0 else 0), 1.0)
                    X2 = np.vstack([sh] + base).T
                    c2, *_ = np.linalg.lstsq(X2 * W[:, None], y * W, rcond=None)
                    ch2 = np.sum(((y - X2 @ c2) / e) ** 2)
                    f = c2[0] * ltt(tf, P2, tm + tp * P2, ee, w + (np.pi / 2 if ee == 0 else 0), 1.0) + c2[1] + c2[2] * xf
                    rows.append((ch2, P2, ee, abs(c2[0]), *f))
    g = pd.DataFrame(rows, columns=['chi2', 'P2', 'e', 'A'] + [f's{n}' for n in secs])
    g['m3'] = [m3_min((a / 1440 * C_AU_D) ** 3 / (p2 / 365.25) ** 2, 2.0) for a, p2 in zip(g.A, g.P2)]
    # Mardling & Aarseth (2001) stability with m12 = 2 and the minimum m3
    q3 = g.m3.clip(upper=50) / 2.0; aa = (g.P2 / P) ** (2 / 3) * (1 + q3) ** (1 / 3)
    g = g[(g.m3 <= 2.0) & (aa * (1 - g.e) > 2.8 * (1 + q3) ** 0.4 * (1 + g.e) ** 0.4 * (1 - g.e) ** -0.2)]
    dof = len(y) - 7 + (0 if sec.any() else 1); scale = max(1.0, g.chi2.min() / dof)
    ok = g[g.chi2 < g.chi2.min() + 4 * scale]
    say(f"   light travel: best chi2 {g.chi2.min():.1f} for {dof}; {len(ok)} grid orbits within {4 * scale:.1f}: P2 {ok.P2.min():.0f}-{ok.P2.max():.0f} d, "
        f"e {ok.e.min():.1f}-{ok.e.max():.1f}, A {ok.A.min():.1f}-{ok.A.max():.1f} min, m3 min {ok.m3.min():.2f}-{ok.m3.max():.2f} Msun")
    for i, n in enumerate(secs):
        say(f"   sector {n} (BTJD ~{tf[i]:.0f}): parabola {pf[i]:+.1f} +- {pe[i]:.1f} min; light travel {ok[f's{n}'].min():+.1f} to {ok[f's{n}'].max():+.1f} min")
    bb = g.loc[g.chi2.idxmin()]
    dyn = ', '.join(f"{1440 / (2 * np.pi) * m3 / (2.0 + m3) * P ** 2 / bb.P2 * (1 - bb.e ** 2) ** -1.5:.1f}" for m3 in (0.5, 1.0))
    say(f"   dynamical delay scale (P1^2/P2)(m3/m123)(1-e2^2)^-1.5/2pi at the best orbit (P2 {bb.P2:.0f} d, e2 {bb.e:.1f}), "
        f"m3 0.5/1 Msun, inner pair 2 Msun: {dyn} min")
    say()
open(OUT + 'ltt-candidates-forecast-output.txt', 'w').write('\n'.join(L) + '\n')
