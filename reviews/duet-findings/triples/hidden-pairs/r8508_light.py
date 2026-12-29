"""R8508 with the neighbour's light counted.  A star as bright as R8508 stands 28" away, inside the same TESS pixels, so only
about D = 0.47 of the light measured is R8508's (TGLC's depth of the 3.004-d eclipse over the cubes').  Same three stars under
gravity as weigh.py, with 1 - D (1 - model), the big star's size and weight from Gaia's distance and colour, both sides tried;
then ASAS-SN's green light, used in no fit (r8508-asassn.csv.gz).

    python3 r8508_light.py fit SIDE SEC     random starts on 4 processes; SIDE front or behind (r8508-light.json)
    python3 r8508_light.py say              writes r8508-light-output.txt (1 min)
"""
import os, sys, json, time
import numpy as np, numba as nb

H = os.path.dirname(os.path.abspath(__file__)) + '/'
sys.path.insert(0, H)
import weigh as V, t259232393 as M
from scipy.optimize import minimize_scalar

D = .47
UA, UG = .33, .62   # limb darkening of a 7,650-K star in TESS's band and in green


@nb.njit(fastmath=True)
def lose(p, T, out, R, U, g0, h, fB, fC, uA, uP):
    """light of the three stars, 1 out of eclipse (t259232393.lightN with the darkening and the shares free)"""
    RA, RB, RC = p[3], p[4], p[5]; lA = 1 - fB - fC
    for i in range(len(T)):
        r = M.at(R, U, g0, h, T[i]); b = r[1] - r[0]; c = r[2] - r[0]; f = 1.; dB = np.hypot(b[0], b[1]); dC = np.hypot(c[0], c[1])
        if b[2] > 0: f -= lA * M.hid(dB, RA, RB, uA)
        else: f -= fB * M.hid(dB, RB, RA, uP)
        if c[2] > 0: f -= lA * M.hid(dC, RA, RC, uA)
        else: f -= fC * M.hid(dC, RC, RA, uP)
        x = b - c; dd = np.hypot(x[0], x[1])
        if dd < RB + RC: f -= fC * M.hid(dd, RC, RB, uP) if x[2] > 0 else fB * M.hid(dd, RB, RC, uP)
        out[i] = f
    return out


def prior(q):
    """loose: the big star from Gaia's distance and colour, ordinary sizes, Gaia's period and eccentricity, dwarfs no hotter or cooler than 3,800-7,000 K"""
    T = temps(q); return np.array([(q[0] - 1.9) / .25, (q[3] - 2.7) / .4, (q[4] - V.r1(q[1])) / .1, (q[5] - V.r1(q[2])) / .1, (q[8] - 307.95) / 1., (np.hypot(q[10], q[11]) - .4248) / .09,
                     *((T - 5400) / 800), np.log(q[7] / (q[2] / q[1]) ** 4.5) / .3, (q[19] - .5) / .12])


B = [list(x) for x in V.B8]
B[0][:8] = [1., .4, .4, 1.4, .4, .4, .003, .2]; B[1][:8] = [3., 2., 2., 4.5, 2.2, 2.2, .25, 3.]
for x, v in zip(B, (.25, .7, .01)): x.append(v)
V.K['l front'] = ('R8508', 1562.4, .05, False, prior, tuple(B), .12); V.K['l behind'] = ('R8508', 1562.4, .05, True, prior, tuple(B), .12)


class Star(V.Star):
    GR = None
    def light(s, q, T=None, green=None):
        if T is None:
            b = np.flatnonzero(s.X > .012); T = np.r_[s.T, s.T[b] - s.X[b] / 3, s.T[b] + s.X[b] / 3]; o = s.light(q, T); n = len(s.T)
            o[b] = (o[b] + o[n:n + len(b)] + o[n + len(b):]) / 3; return o[:n]
        p = V.el(q[:19], s.behind); R, U, g0 = M.path(p, s.TE, min(T.min(), s.TE) - 3, max(T.max(), s.TE) + 3, s.h); x = (T - g0) / s.h; i = x.astype(int)
        z = (p[1] * R[:, 1, 2] + p[2] * R[:, 2, 2]) / (p[1] + p[2]); z = z[i] + (z[i + 1] - z[i]) * (x - i); fB, fC = q[6], q[6] * q[7]
        if green is None: return 1 - q[19] * (1 - lose(p, T + z * V.RC, np.empty(len(T)), R, U, g0, s.h, fB, fC, UA, .4))
        a, b, c = 1 - fB - fC, green[0] * fB, green[1] * fC; t = a + b + c
        return lose(p, T + z * V.RC, np.empty(len(T)), R, U, g0, s.h, b / t, c / t, UG, .7)
    def res(s, q, sc=1.):
        r = V.Star.res(s, q, sc)
        if s.GR is None: return r
        t, y, e = s.GR
        if np.hypot(q[15], q[16]) > .8 or np.hypot(q[10], q[11]) > .9: return np.r_[r, np.full(len(t), 5.)]
        x = (y - 1 + .86 * (1 - s.light(q, t, green(q)))) / e; return np.r_[r, np.sign(x) * np.sqrt(5 * np.log1p(x * x / 4)) / sc]


def asassn():
    """ASAS-SN's green points (the house's Sky Patrol V3 file): each camera's season over its own median"""
    d = np.genfromtxt(H + 'r8508-asassn.csv.gz', delimiter=',', names=True, dtype=None, encoding=None); t, m = d['t'], d['mag']; c = np.char.add(d['camera'].astype(str), np.floor((t - 200) / 365.25).astype(int).astype(str)); f = np.full(len(t), np.nan); e = f.copy()
    for a in np.unique(c):
        k = c == a
        if k.sum() > 30: f[k] = 10 ** (-.4 * (m[k] - np.median(m[k]))); e[k] = 1.48 * np.median(abs(f[k] - 1))
    k = np.isfinite(f); return t[k], f[k], e[k]


def temps(q, TA=7650.):
    """temperatures of B and C from their light per area against A's, black bodies in TESS's band (0.79 um)"""
    lA = 1 - q[6] * (1 + q[7]); s = np.array([q[6] / q[4] ** 2, q[6] * q[7] / q[5] ** 2]) / (lA / q[3] ** 2); return 14388 / .79 / np.log1p(np.expm1(14388 / .79 / TA) / s)


def green(q, TA=7650.):
    """a dwarf's light over the big star's, green (0.475 um) against TESS's band"""
    P = lambda l, T: 1 / np.expm1(14388 / l / T); return [(P(.475, T) / P(.79, T)) / (P(.475, TA) / P(.79, TA)) for T in temps(q, TA)]


def lnL(l, y, e, nu=4.): return -.5 * (nu + 1) * np.log1p(((y - 1 + l) / e) ** 2 / nu).sum()


def make(side):
    n, TE, h, be, pr, b, sf = V.K['l ' + side]; Z = V.Z
    return Star({x: Z[f'{n}_{x}'] for x in 'tyegox'}, [(a, int(s)) for a, s in zip(Z[n + '_kind'], Z[n + '_sector'])], TE, h, be, pr, *b, sf)


def start(side):
    if side == 'behind': q = np.array(json.load(open(H + 'weigh-solutions.json'))['R8508'][0]); q[6] = .08
    else: q = np.array(json.load(open(H + 'r8508-front.json'))); q[0] = 1.9; q[1:3] = [1., 1.05]; q[3:6] = [2.7, 1., 1.03]; q[6:8] = [.05, 1.1]
    q = np.r_[q, .45]
    return q


def errors(S, q):
    """from the curvature, as if one point in four were its own"""
    r = S.res(q); n = len(S.T); J = np.empty((len(r), 20)); h = S.SC * .02
    for i in range(20): a, b = q.copy(), q.copy(); a[i] += h[i]; b[i] -= h[i]; J[:, i] = (S.res(a) - S.res(b)) / (2 * h[i])
    J[:n] /= np.sqrt(4 * (r[:n] ** 2).mean()); return np.sqrt(np.diag(np.linalg.pinv(J.T @ J)))


def search(a):
    side, sd, TL, q0 = a; g = np.random.default_rng(sd); S = make(side); S.GR = asassn(); t = time.time(); best = (1e99, None)
    while time.time() - t < TL:
        if q0 is None and (best[1] is None or time.time() - t < TL * .5):
            q = start(side); q[[10, 11]] += g.normal(size=2) * .15; q[12] = g.normal() * .008; q[14] += g.normal() * .02; q[17] = g.normal() * .06
            q[18] = g.choice([0, np.pi]) + g.normal() * .3; q[[15, 16]] = g.normal(size=2) * .02; q[1:3] *= 1 + .12 * g.normal(size=2); q[3] *= 1 + .1 * g.normal()
            x = S.clip(q)
            for sc in (8., 3.): x = S.fit(x, sc, 'soft_l1', 12)
        else:
            x = S.clip((best[1] if best[1] is not None else np.array(q0)) + S.SC * g.normal(size=20) * g.choice([.3, 1, 3])); x = S.fit(x, 2., 'soft_l1', 10)
        x = S.fit(x, 1., 'linear', 12); v = S.cost(x, 1e3)
        if v < best[0]: best = (v, x)
    return best[0], list(best[1])


if __name__ == '__main__':
    F = H + 'r8508-light.json'; J = json.load(open(F)) if os.path.exists(F) else {}
    if sys.argv[1] == 'fit':
        from concurrent.futures import ProcessPoolExecutor
        side, TL = sys.argv[2], float(sys.argv[3]); N = 4; q0 = J.get(side, [None, None])[1] if len(sys.argv) > 4 else None
        with ProcessPoolExecutor(N) as e: R = sorted(e.map(search, [(side, i + int(time.time()) % 1000 * 10, TL, q0) for i in range(N)]), key=lambda z: z[0])
        print(side, [round(r[0]) for r in R])
        for r in R[:2]: print(' '.join('%s=%.4f' % z for z in zip(V.NAMES + ['D'], r[1])))
        if side not in J or R[0][0] < J[side][0]: J = json.load(open(F)) if os.path.exists(F) else {}; J[side] = [R[0][0], R[0][1]]; json.dump(J, open(F, 'w'))
    if sys.argv[1] == 'say':
        out = []
        def say(x): out.append(x); print(x)
        t, y, e = asassn(); kd = V.Z['R8508_kind']; say('ASAS-SN green: %d points, BTJD %.0f to %.0f' % (len(t), t.min(), t.max())); L = {}
        for side in ('front', 'behind'):
            S = make(side); q = np.array(J[side][1]); r = S.res(q); m = len(S.T); w = np.isin(S.k, np.flatnonzero(kd == 'wide')); p = V.el(q[:19], S.behind)
            say('\n%s: chi2 %.0f; TESS light %.0f for %d points, its two passages %.0f for %d; the two orbits lean %.1f deg' % (side, (r ** 2).sum(), (r[:m] ** 2).sum(), m, (r[:m][w] ** 2).sum(), w.sum(), M.lean(p)))
            say('  ' + ' '.join('%s=%.5g(%.1g)' % z for z in zip(V.NAMES + ['D'], q, errors(S, q))))
            say('  the pair gives %.1f and %.1f%% of the light in TESS\'s band' % (100 * q[6], 100 * q[6] * q[7]) + ', at %.0f and %.0f K' % tuple(temps(q)))
            g = 1 - S.light(q, t, green(q)); n = np.round((t - 1562.41) / 308.05); near = abs(t - 1562.41 - 308.05 * n) < 1.6; P = V.passages(S, q, t.min(), 4395.); far = np.zeros(len(t), bool)
            for a in P:
                if min(abs(a[0] - 1562.41 - 308.05 * k) for k in range(-5, 11)) > 5: far |= (t > a[0]) & (t < a[1])
            k0 = lnL(0 * g, y, e)
            for lab, k in (('the passages TESS knows', near), ('the other end of the orbit', far), ('the pair\'s own eclipses', ~near & ~far)):
                u = k & (g > .004); a = np.linspace(-1, 4, 501); v = np.array([lnL(x * g[u], y[u], e[u]) for x in a]); b = v.argmax(); i = np.flatnonzero(v > v[b] - .5)
                say('  %s: %d points where the model loses light; best scale on the model %.2f (%.2f to %.2f); 2 ln L against no eclipse: model as it is %+.1f' % (lab, u.sum(), a[b], a[i[0]], a[i[-1]], 2 * (lnL(g[u], y[u], e[u]) - lnL(0 * g[u], y[u], e[u]))))
            L[side] = 2 * (lnL(.86 * g, y, e) - k0); say('  all of ASAS-SN, 14%% of its light a neighbour\'s: 2 ln L %+.1f against no eclipses' % L[side])
            for a in V.passages(S, q, 4380., 4980.): say('    %s to %s, %s, up to %.1f%% of the star\'s light (TESS\'s pixels: %.1f%%)' % (V.day(a[0]), V.day(a[1]), a[4], a[3] / q[19], a[3]))
        say('\nin front over behind, ASAS-SN alone: 2 ln L %+.1f' % (L['front'] - L['behind']))
        open(H + 'r8508-light-output.txt', 'w').write('\n'.join(out) + '\n')
