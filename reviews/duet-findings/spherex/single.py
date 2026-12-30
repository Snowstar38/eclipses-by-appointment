"""The period search of single_eclipses.py and the eclipse count of uncounted.py, without their light: imported by wanted.py."""
import numpy as np


def search(A, P, T0, Th, dep, scales, T2=np.nan, dep2=np.nan):
    best = (-1e9,)
    for a, c in scales:
        G = {}
        for nm, t, y, s in A:
            g = np.empty(len(P)); n = np.minimum((y / s) ** 2, 49)
            for i in range(0, len(P), 500):
                p = P[i:i + 500, None]; x = (((t[None] - T0) / p + .5) % 1 - .5) * p / (Th * c); m = dep * a * np.clip((.5 - np.abs(x)) / .35, 0, 1)
                if T2 == T2: x = (((t[None] - T2) / p + .5) % 1 - .5) * p / (Th * c); m = np.maximum(m, dep2 * a * np.clip((.5 - np.abs(x)) / .35, 0, 1))
                g[i:i + 500] = (n[None] - np.minimum(((y[None] - m) / s) ** 2, 49)).sum(1)
            G[nm] = G.get(nm, 0) + g
        s = sum(G.values()); i = int(s.argmax())
        if s[i] > best[0]: best = (s[i], i, a, c, G, s)
    return best


def seen(A, P, T0, Th, dep, T2, dep2, a, c):
    """other eclipses than TESS's own at this period: those found (half the depth foretold or more, 3.5 sigma) and those missing (under 0.35 of it where 5 sigma was due)"""
    hit, miss = set(), set()
    for _, t, y, s in A:
        for j, (e0, dp) in enumerate(((T0, dep), (T2, dep2))):
            if e0 != e0: continue
            n = np.round((t - e0) / P); x = np.abs(t - e0 - n * P) / (Th * c); k = x < .5
            for v in np.unique(n[k]):
                m = k & (n == v)
                if v == 0: continue
                w = 1 / s[m] ** 2; g = np.sum(w * dp * a * np.clip((.5 - x[m]) / .35, 0, 1)) / w.sum(); o = np.sum(w * y[m]) / w.sum(); e = w.sum() ** -.5
                if g < .02 or g < 3 * e: continue
                if o > .5 * g and o > 3.5 * e: hit.add((j, int(v)))
                elif o < .35 * g and g > 5 * e: miss.add((j, int(v)))
    return hit, miss - hit
