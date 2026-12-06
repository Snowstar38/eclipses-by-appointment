"""R712 (TIC 188908998): both conjunctions eclipse, in sectors 56 and 83.

giant_long_box.py's boxes at Gaia's conjunctions of this 22.70-d SB1 orbit hold events at both A and B in both
sectors; the bounded review measured the A events only. Each of the four is fitted here with a trapezoid on a
quadratic baseline over +-1.5 d (QLP SAP flux, 30-min bins, errors scaled by the residual rms), as
tic399188408_events.py does for longer events.

Run from the repository root: python3 reviews/duet-findings/yield/r712_events.py
Needs numpy, scipy, astropy. Writes r712-events-output.txt.
"""
import importlib.util
import numpy as np
from scipy.optimize import least_squares

HERE = 'reviews/duet-findings/yield/'
spec = importlib.util.spec_from_file_location('ev', HERE + 'tic399188408_events.py'); ev = importlib.util.module_from_spec(spec); spec.loader.exec_module(ev)
ev.TIC = 188908998; ev.CACHE = ev.CACHE.replace('tic399188408', 'tic188908998')
import os; os.makedirs(ev.CACHE, exist_ok=True)
P_G, SP_G, E_G, W_G = 22.698492064069477, 0.0039710975, 0.09795913772319725, 81.60888437815055
EVENTS = [(56, 'B', 2836.3), (56, 'A', 2847.9), (83, 'B', 3562.9), (83, 'A', 3574.4)]
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)


def fit(t, y, t0):
    sel = np.abs(t - t0) < 1.5; tt, yy = t[sel], y[sel]
    def res(p):
        tc, d, T, tau, a0, a1, a2 = p; x = tt - tc
        return yy - (a0 + a1 * x + a2 * x * x + ev.trap(tt, tc, d, T, tau))
    best = None
    for T0 in (0.3, 0.5, 0.7):
        for tc0 in t0 + np.arange(-0.4, 0.41, 0.1):
            r = least_squares(res, [tc0, 0.03, T0, 0.1, 0, 0, 0], bounds=([t0 - 0.8, 0, 0.1, 0.01, -1, -1, -1], [t0 + 0.8, 0.2, 1.2, 0.6, 1, 1, 1]))
            if best is None or r.cost < best.cost: best = r
    n = len(tt); s2 = 2 * best.cost / (n - 7); cov = np.linalg.pinv(best.jac.T @ best.jac) * s2
    tc, d, T, tau = best.x[:4]
    cover = ''.join('1234'[i] for i, c in enumerate((tc - T / 2, tc - T / 2 + tau, tc + T / 2 - tau, tc + T / 2)) if np.any(np.abs(tt - c) < 0.05))
    return best.x, np.sqrt(np.diag(cov)), np.sqrt(s2), cover


def main():
    R = {}
    P_('Events (trapezoid on a quadratic baseline, QLP SAP flux):')
    for s, k, t0 in EVENTS:
        t, y, _ = ev.load(s)
        x, e, rms, cover = fit(t, y, t0); R[(s, k)] = (x, e)
        P_(f'   s{s} {k}: BTJD {x[0]:.4f} +- {e[0]:.4f}, depth {1e3 * x[1]:.1f} +- {1e3 * e[1]:.1f} ppt, T14 {24 * x[2]:.1f} +- {24 * e[2]:.1f} h, '
           f'ingress {24 * x[3]:.1f} h, rms {1e3 * rms:.2f} ppt, contacts with data {cover}')
    for s in (56, 83):
        sep = R[(s, 'A')][0][0] - R[(s, 'B')][0][0]
        P_(f'   s{s}: A follows B by {sep:.4f} d')
    for k in 'AB':
        dt = R[(83, k)][0][0] - R[(56, k)][0][0]
        P_(f'   {k}: s56 to s83 {dt:.4f} d = 32 x {dt / 32:.5f} d (31 x {dt / 31:.4f}, 33 x {dt / 33:.4f}); Gaia DR3 P {P_G:.5f} +- {SP_G:.5f} '
           f'({(dt / 32 - P_G) / SP_G:+.1f} sigma at 32 cycles, {(dt / 31 - P_G) / SP_G:+.0f} at 31, {(dt / 33 - P_G) / SP_G:+.0f} at 33)')
    P32 = np.mean([(R[(83, k)][0][0] - R[(56, k)][0][0]) / 32 for k in 'AB'])
    sepBA = np.mean([R[(s, 'A')][0][0] - R[(s, 'B')][0][0] for s in (56, 83)])
    # Gaia's own interval from conjunction A (true anomaly 90 - omega) to B, with its e and omega errors
    def M(nu, e):
        E = 2 * np.arctan(np.sqrt((1 - e) / (1 + e)) * np.tan(nu / 2)); return (E - e * np.sin(E)) % (2 * np.pi)
    rng = np.random.default_rng(1)
    es = np.abs(rng.normal(E_G, 0.009, 4000)); ws = np.radians(rng.normal(W_G, 10.8, 4000))
    ab = ((M(np.pi / 2 - ws + np.pi, es) - M(np.pi / 2 - ws, es)) % (2 * np.pi)) / (2 * np.pi) * P32
    P_(f'   A to B: {P32 - sepBA:.3f} d observed; Gaia DR3 e and omega give {np.median(ab):.3f} d (16-84%: {np.percentile(ab, 16):.3f}-{np.percentile(ab, 84):.3f}); '
       f'e cos w = {np.pi / 2 * ((P32 - sepBA) / P32 - 0.5):+.4f} from the eclipses against Gaia {E_G * np.cos(np.radians(W_G)):+.4f} +- 0.018')
    open(HERE + 'r712-events-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
