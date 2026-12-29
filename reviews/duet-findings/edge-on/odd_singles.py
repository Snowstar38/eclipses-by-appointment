"""Two clean eclipses that seem not to come back when Gaia's dates are watched.

TIC 170372788: sector 88 opens inside the eclipse, so the known shape is slid along its rise for the period.
TIC 153592466: two like eclipses 9.41 d apart in sector 61. Shapes, a third one on the same beat, and
the periods on which no other sector should have seen either.

    python3 odd_singles.py        writes odd-singles-output.txt (needs long-orbits/qlp.py's light; about 1 min)
"""
import os, sys
import numpy as np
from scipy.optimize import least_squares

H = os.path.dirname(os.path.abspath(__file__)) + '/'
sys.path[:0] = [H + '../long-orbits', H + 'unseen']
import qlp as Q
from common import cubes, clean

out = []


def say(*a):
    out.append(' '.join(str(x) for x in a)); print(out[-1])


def light(tic, s, c, w=1.0):
    x, f = Q.lc(tic, s); k = (abs(x - c) < w) & np.isfinite(f); return x[k], f[k]


def model(q, x):                      # middle, depth, half length, slope (days), level, tilt
    return (q[4] + q[5] * (x - q[0])) * (1 - q[1] * np.clip((q[2] - abs(x - q[0])) / q[3], 0, 1))


def fit(x, f, c):
    m = np.median(f); q0 = [c, 1 - f.min() / m, .15, .1, m, 0]
    r = least_squares(lambda q: (model(q, x) - f) / m, q0, x_scale=[.01, .01, .01, .01, .01, .01], loss='soft_l1', f_scale=.002)
    n = 1.48 * np.median(abs(r.fun)); C = np.linalg.pinv(r.jac.T @ r.jac) * n * n
    return r.x, np.sqrt(np.diag(C)), n


def one70():
    x, f = light(170372788, 61, 2973.655, .8); q, e, n = fit(x, f, 2973.655)
    say('TIC 170372788 sector 61: middle %.4f +- %.4f, depth %.4f, %.2f h long' % (q[0], e[0], q[1] * min(1, q[2] / q[3]), 48 * q[2]))
    x, f = light(170372788, 88, 3693.4, .6); B = []
    for c in np.arange(3692.9, 3693.4, .0005):      # the same shape; level and tilt free
        s = 1 - q[1] * np.clip((q[2] - abs(x - c)) / q[3], 0, 1); A = np.c_[s, s * (x - 3693.4)]
        p = np.linalg.lstsq(A, f, rcond=None)[0]; B.append((((A @ p - f) ** 2).sum(), c))
    b = min(B); say('  sector 88 starts at %.4f, %.1f%% down; the known shape fits with its middle at %.4f (rms %.5f; no eclipse %.5f)' % (
        x[0], 100 * (1 - f[:3].mean() / np.median(f[x > 3693.6])), b[1], np.sqrt(b[0] / len(x)), np.std(f)))
    P = (b[1] - q[0]) / 15; say('  period %.4f d (Gaia 47.969 +- 0.021)' % P)
    for k in (29, 30, 31, 32, 33): say('  next: BTJD %.3f' % (q[0] + k * P))
    s7 = Q.lc(170372788, 7)[0]; say('  sector 7 covers %.1f to %.1f; its dates %s' % (s7[0], s7[-1], [round(q[0] + k * P, 2) for k in (-31, -30)]))


def one53():
    T = []
    for c in (2968.7428, 2978.1496):
        x, f = light(153592466, 61, c, .5); q, e, n = fit(x, f, c); T.append(q[0])
        say('TIC 153592466: middle %.4f +- %.4f, depth %.4f +- %.4f, %.2f +- %.2f h long, slopes %.2f h' % (q[0], e[0], q[1], e[1], 48 * q[2], 48 * e[2], 24 * q[3]))
    d = T[1] - T[0]; say('  apart %.4f d' % d)
    x, f = light(153592466, 61, T[1] + d, .5); k = x < 2987.75; x, f = x[k], f[k]; u = x - T[1] - d; r = np.clip((q[2] - abs(u)) / q[3], 0, 1)
    A = np.c_[r, np.ones(len(u)), u, u ** 2, u ** 3, u ** 4]; p, C = np.linalg.lstsq(A, f, rcond=None)[0], np.linalg.inv(A.T @ A); n = 1.48 * np.median(abs(np.diff(f))) / 1.41
    say('  a third on this beat, %.3f: %.4f +- %.4f as deep, as a fraction of the light' % (T[1] + d, -p[0] / p[1], n * np.sqrt(C[0, 0]) / p[1]))
    X = []
    for s in (7, 8, 34, 88):
        x, f = Q.lc(153592466, s); X.append((x, f))
    C = cubes([('153592466', s, 121.01509, -29.13346) for s in (109, 110, 111)], 'odd-singles.pkl')
    X += [C[k] for k in sorted(C)]; G = []
    for x, f in X:
        x, f = clean(np.asarray(x), np.asarray(f, float), 7.3); o = np.isfinite(f); x, f = x[o], f[o]
        for a in np.arange(x[0], x[-1], .05):
            k = abs(x - a) < .06
            if k.sum() >= 3 and (abs(x - a + .3) < .06).any() and (abs(x - a - .3) < .06).any(): G.append((a, np.median(f[k])))
    G = np.array(G); say('  other sectors: %.0f days watched, deepest three-hour median %.4f' % (len(G) * .05, G[:, 1].min()))
    g = np.sort(G[:, 0]); ok = []
    for P in np.arange(15, 3000, .01):
        bad = False
        for t in T:
            n = np.arange(np.floor((g[0] - t) / P), np.ceil((g[-1] - t) / P) + 1); n = n[n != 0]; c = t + n * P
            i = np.clip(np.searchsorted(g, c), 1, len(g) - 1)
            if (np.minimum(abs(g[i] - c), abs(g[i - 1] - c)) < .06).any(): bad = True; break
        ok.append(not bad)
    P = np.arange(15, 3000, .01); ok = np.array(ok)
    say('  shortest period on which no other sector would have seen one: %.1f d' % P[ok].min())
    for a, b in ((15, 50), (50, 100), (100, 200), (200, 400), (400, 800), (800, 1500)):
        k = (P >= a) & (P < b); say('  share of periods %d to %d d left: %.1f%%' % (a, b, 100 * ok[k].mean()))
    k = abs(P - 243.16) < 1.2; say('  within 1.2 d of Gaia\'s 243.16 d: %.0f%% left' % (100 * ok[k].mean()))
    # speed on a stretched orbit whose two eclipses stand 90 degrees either side of periastron
    for M in (1, 2, 3):
        for e in (.5, .7, .9):
            E = 2 * np.arctan(np.sqrt((1 - e) / (1 + e))); f = (E - e * np.sin(E)) / np.pi; P1 = d / f
            a = (M * (P1 / 365.25) ** 2) ** (1 / 3) * 215.03; v = 2 * np.pi * a / P1 / np.sqrt(1 - e * e)
            say('  total mass %d, e %.1f: period %.0f d, %.1f solar radii crossed in 7.2 h' % (M, e, P1, v * .30))


if __name__ == '__main__':
    one70(); one53()
    open(H + 'odd-singles-output.txt', 'w').write('\n'.join(out) + '\n')
