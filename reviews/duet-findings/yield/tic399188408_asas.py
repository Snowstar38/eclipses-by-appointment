"""TIC 399188408 in ASAS-3 V (2000-2009): the occultation and transit, fitted with the TESS shapes.

Data: tic399188408-asas3.csv (ASAS-3 grade A/B points, MAG_2 aperture, HJD - 2450000; folded by the house on the
TESS occultation ephemeris; columns hjd-2450000, phase_occ, V, err). The occultation is a trapezoid with the TESS
T14 (86.7 h) and ingress (7.0 h), the transit the same width with the transit's shape (limb-darkened, taken here
as a trapezoid of the same contacts); out of eclipse a constant. Free: V0, occultation depth, transit depth, one
time shift of both against the TESS ephemeris (T_B = BTJD 1619.1247 + 45.14183 E; BJD and HJD differ by under
a minute). Per-point errors with a jitter added in quadrature so that the out-of-eclipse chi2 per point is 1.
The shift's interval is the Delta chi2 = 1 range of the profile, checked by a bootstrap over points.
A shift dt at mean cycle E_A is a period change of -dt / E_A from the TESS period.
Run from the repository root: python3 reviews/duet-findings/yield/tic399188408_asas.py"""
import numpy as np

HERE = 'reviews/duet-findings/yield/'
TB, P, SP = 1619.1247 + 2457000 - 2450000, 45.14183, 0.00005
T14, ING = 86.7 / 24, 7.0 / 24
t, ph, m, e = np.loadtxt(HERE + 'tic399188408-asas3.csv', delimiter=',', unpack=True)
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)


def trap(dt):
    return np.clip((T14 / 2 - np.abs(dt)) / ING, 0, 1)


def design(shift):
    E = np.round((t - TB) / P)
    dB = t - (TB + E * P + shift)
    dB = (dB + P / 2) % P - P / 2
    dA = (dB + P) % P - P / 2          # distance from the transit, half a period on
    return np.vstack([np.ones_like(t), trap(dB), trap(dA)]).T


def fit(shift, w):
    A = design(shift)
    c, *_ = np.linalg.lstsq(A * w[:, None], m * w, rcond=None)
    r = (m - A @ c) * w
    return (r ** 2).sum(), c


quiet = (np.abs(ph) > 0.1) & (np.abs(np.abs(ph) - 0.5) > 0.1)
jit = 0.0
for _ in range(50):
    s = np.std(m[quiet] - np.median(m[quiet]))
    chi = (((m[quiet] - np.median(m[quiet])) ** 2) / (e[quiet] ** 2 + jit ** 2)).mean()
    jit = np.sqrt(max(jit ** 2 + (chi - 1) * np.mean(e[quiet] ** 2 + jit ** 2), 0))
w = 1 / np.sqrt(e ** 2 + jit ** 2)
P_(f'{len(t)} points, HJD {t.min() + 2450000:.0f}-{t.max() + 2450000:.0f}; median err {np.median(e):.3f} mag, jitter {jit:.3f} mag')
E_all = np.round((t - TB) / P)
grid = np.arange(-1.0, 1.0001, 0.002)
chi = np.array([fit(s, w)[0] for s in grid])
i = np.argmin(chi); s0 = grid[i]; c0 = fit(s0, w)[1]
inside = grid[chi <= chi[i] + 1]
nB = (design(s0)[:, 1] > 0).sum(); nA = (design(s0)[:, 2] > 0).sum()
eB = E_all[design(s0)[:, 1] > 0]
P_(f'best shift {s0 * 24:+.1f} h (Delta chi2 = 1: {inside.min() * 24:+.1f} to {inside.max() * 24:+.1f} h); '
   f'occultation {c0[1]:.3f} mag ({nB} points), transit {c0[2]:.3f} mag ({nA} points); chi2 at shift 0 is {fit(0, w)[0] - chi[i]:.1f} above the best')
# depth errors at the best shift
A = design(s0) * w[:, None]; cov = np.linalg.inv(A.T @ A)
P_(f'depth errors: occultation +- {np.sqrt(cov[1, 1]):.3f}, transit +- {np.sqrt(cov[2, 2]):.3f} mag; '
   f'no eclipse at all: Delta chi2 {((m - np.average(m, weights=w ** 2)) ** 2 * w ** 2).sum() - chi[i]:.0f}')
rng = np.random.default_rng(3); bs = []
for _ in range(300):
    k = rng.integers(0, len(t), len(t))
    tt, mm, ww = t[k], m[k], w[k]
    def f2(s):
        E = np.round((tt - TB) / P); dB = (tt - (TB + E * P + s) + P / 2) % P - P / 2; dA = (dB + P) % P - P / 2
        A = np.vstack([np.ones_like(tt), trap(dB), trap(dA)]).T
        c, *_ = np.linalg.lstsq(A * ww[:, None], mm * ww, rcond=None); return (((mm - A @ c) * ww) ** 2).sum()
    g = np.arange(-0.6, 0.6001, 0.01); bs.append(g[np.argmin([f2(s) for s in g])])
q = np.percentile(np.array(bs) * 24, [2.5, 16, 50, 84, 97.5])
P_(f'bootstrap shift (h): median {q[2]:+.1f}, 68% {q[1]:+.1f} to {q[3]:+.1f}, 95% {q[0]:+.1f} to {q[4]:+.1f}')
Em = np.mean(eB)
P_(f'mean cycle of the occultation points {Em:.1f}; the bootstrap 95% range of the shift is a period change of '
   f'{-q[4] / 24 / Em * 86400:+.0f} to {-q[0] / 24 / Em * 86400:+.0f} s from the TESS period (whose own error is {SP * 86400:.1f} s); '
   f'the TESS ephemeris projected to that cycle is uncertain by {abs(Em) * SP * 24:.2f} h')
open(HERE + 'tic399188408-asas-output.txt', 'w').write('\n'.join(OUT) + '\n')
