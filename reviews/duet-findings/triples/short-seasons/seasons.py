"""Stars whose hidden pair eclipsed for a season and stopped: TIC 387238782, TIC 153592466, R5722 (TIC 142413020), R9427 (TIC 384628841), R9547 (TIC 375356349) and
R7310 (TIC 366256144); and the class for R5754 (TIC 339166307), whose own script is r5754.py.  Three stars under gravity (gravity and
discs from ../t259232393.py) fitted to all the light at once: TESS, ASAS-SN by visit, ZTF by night; the size Gaia measured for the star's
own path (a0), and Gaia's velocities, 33 of 153592466 and 35 of R5722.  A is the lone star, B and C the pair.  light.npz comes from prepare.py.

    python3 seasons.py starts KEY SEC SEED   times first: random orbits put through the eclipses and the empty dates (4 processes; starts-KEY.json)
    python3 seasons.py light KEY SEC         the best starts of each family put through all the light (solutions.json)
    NOA0=1 python3 seasons.py weigh SEC      TIC 387238782's third star held at each weight, Gaia's orbit size left out (weigh-387.json)
    NOZTF=1 python3 seasons.py shares SEC    R5722 fitted without ZTF's light, at three shares of the measured light (r5722-shares.json)
    python3 seasons.py r5722                 those fits against ZTF, which they have not seen (r5722-output.txt)
    python3 seasons.py yearly 9427           R9427's fits, or R9547's, against ASAS-SN's yearly depths, which they have not seen (r9427-output.txt, r9547-output.txt)
    python3 seasons.py say [KEY ...]         writes output.txt (2 min), or prints the stars named
    python3 seasons.py figure                seasons.png
"""
import os, sys, json, time
os.environ['OMP_NUM_THREADS'] = '1'
H = os.path.dirname(os.path.abspath(__file__)) + '/'
sys.path[:0] = [H + '..', H + '../hidden-pairs']
import numpy as np, numba as nb, t259232393 as M
from scipy.optimize import least_squares
from weigh import r1, day, RC

NAMES = 'mA mB mC RA RB RC fB fC/fB D P2 T0 e2cosw e2sinw cosi2 P1 phase1 e1cosw e1sinw cosi1 node'.split()
KMS = 6.957e5 / 86400.; NP = 28; E2MAX = .7; WHERE = H; LOOSE = '5722', '9427', '9547', '5754', '7310'


@nb.njit(fastmath=True)
def lose(p, T, Z, out, R, U, g0, h, D, uA, uP):
    """light of the three stars, 1 out of eclipse; D: share of the measured light that is theirs"""
    RA, RB, Rc = p[3], p[4], p[5]; fB = p[6]; fC = fB * p[7]; lA = 1 - fB - fC
    for i in range(len(T)):
        r = M.at(R, U, g0, h, T[i]); z = (p[1] * r[1, 2] + p[2] * r[2, 2]) / (p[1] + p[2]); r = M.at(R, U, g0, h, T[i] + z * Z)
        b = r[1] - r[0]; c = r[2] - r[0]; f = 0.; dB = np.hypot(b[0], b[1]); dC = np.hypot(c[0], c[1])
        if dB < RA + RB: f += lA * M.hid(dB, RA, RB, uA) if b[2] > 0 else fB * M.hid(dB, RB, RA, uP)
        if dC < RA + Rc: f += lA * M.hid(dC, RA, Rc, uA) if c[2] > 0 else fC * M.hid(dC, Rc, RA, uP)
        x = b - c; dd = np.hypot(x[0], x[1])
        if dd < RB + Rc: f += fC * M.hid(dd, Rc, RB, uP) if x[2] > 0 else fB * M.hid(dd, RB, Rc, uP)
        out[i] = 1 - D * f
    return out


@nb.njit(fastmath=True)
def sep(R, U, g0, h, t, w, n):
    """time and distance of B's and C's nearest pass on the sky within w of t"""
    best = 1e9; bt = t
    for i in range(n + 1):
        x = t - w + 2 * w * i / n; r = M.at(R, U, g0, h, x); d = np.hypot(r[1, 0] - r[2, 0], r[1, 1] - r[2, 1])
        if d < best: best = d; bt = x
    s = 2 * w / n
    for _ in range(3):
        q = np.empty(3)
        for k in range(3): r = M.at(R, U, g0, h, bt + (k - 1) * s); q[k] = (r[1, 0] - r[2, 0]) ** 2 + (r[1, 1] - r[2, 1]) ** 2
        c = q[0] - 2 * q[1] + q[2]
        if c > 0: bt += max(-s, min(s, .5 * s * (q[0] - q[2]) / c))
        s /= 5
    r = M.at(R, U, g0, h, bt); return bt, np.hypot(r[1, 0] - r[2, 0], r[1, 1] - r[2, 1])


def gaia(p, W, h, A, B, P, ks):
    """how the wide orbit's own conjunctions, in Gaia's years, sit against Gaia's: offset (days) of those with the pair in front (A + P k) and behind (B + P k), and the period's miss"""
    R, U, g0 = W; o = []
    for t0, f in ((A, True), (B, False)): d = np.array([M.conj(p, R, U, g0, h, t0 + P * k, f) - t0 - P * k for k in ks]).clip(-120, 120); o += [d.mean(), np.polyfit(ks, d, 1)[0]]
    return o


def path(p, TE, a, b, h=.08): return M.path(p, TE, a, b, h)


Z = dict(np.load(H + 'light.npz'))


A0 = not os.environ.get('NOA0')      # NOA0=1: leave out the size of Gaia's own orbit, so that the eclipses alone weigh the third star


class T387:
    TE = 1770.; h = .2; sc = np.array([.05, .03, .03, .05, .03, .03, .01, .02, .02, .3, 3, .02, .02, .003, .01, .001, .01, .01, .001, .05])
    LO = np.array([.1, .6, .6, .1, .6, .6, .15, .5, .5, 488, 1650, -.5, -.5, -.05, 34.5, -.05, -.75, -.75, -.05, -7.]); HI = np.array([3., 1.5, 1.5, 3, 1.8, 1.8, .6, 1.6, 1.05, 518, 1990, .5, .5, .05, 71., .05, .75, .75, .05, 7.])
    def prior(s, q, W, geo=False):
        m = q[0] + q[1] + q[2]; lA = 1 - q[6] * (1 + q[7]); a = 4.2083 * (m * q[9] ** 2) ** (1 / 3) / 215.03
        o = min((np.array([(d[0]) / 13, d[1] / 1.42, d[2] / 13, d[3] / 1.42]) for d in (gaia(q, W, s.h, 717.454, 916.899, 502.854, np.arange(-1, 3)), gaia(q, W, s.h, 916.899, 1220.308, 502.854, np.arange(-1, 2)))), key=lambda x: (x * x).sum())
        r = np.r_[o, (np.hypot(q[11], q[12]) - .191) / .05, max(0, abs(q[13]) - .0157) / .018, ((q[0] / m - lA) * a - .640) / (.018 if A0 else 9.), (q[1] + q[2] - 2.1) / .15]
        return r if geo else np.r_[r, min(0, lA) / .01, (q[4] - r1(q[1])) / .1, (q[5] - r1(q[2])) / .1, np.log(q[7] / (q[2] / q[1]) ** 4.5) / .15, (q[8] - .9) / .1, (q[3] - r1(q[0])) / .1]


class T153:
    TE = 2973.; h = .12; sc = np.array([.05, .02, .02, .05, .02, .02, .005, .03, .02, .05, .5, .02, .02, .003, .01, .001, .01, .01, .001, .05])
    LO = np.array([1., .6, .6, 1., .6, .6, .03, .4, .6, 236., 2980, -.5, -.5, -.05, 12, -.7, -.85, -.85, -.08, -7.]); HI = np.array([2.3, 1.3, 1.3, 3, 1.4, 1.4, .3, 2.5, 1.05, 251., 3026, .5, .5, .05, 45, 1.2, .85, .85, .08, 7.])
    def prior(s, q, W, geo=False):
        m = q[0] + q[1] + q[2]; lA = 1 - q[6] * (1 + q[7]); a = 4.2083 * (m * q[9] ** 2) ** (1 / 3) / 215.03
        r = np.array([(q[0] - 1.5) / .15, (q[3] - 1.8) / .25, max(0, abs(q[13]) - .0211) / .0132, (((q[1] + q[2]) / m - (1 - lA)) * a - .379) / .012, (q[4] - r1(q[1])) / .06, (q[5] - r1(q[2])) / .06,
                         np.log(q[7] / (q[2] / q[1]) ** 4.5) / .2, np.log(q[6] / lA / (.13 * (q[1] / .9) ** 4.5)) / .4, (q[8] - .97) / .04]); return r[[0, 2, 3, 4, 5]] if geo else r


class T5722:
    """R5722: the star Gaia measures is one of the pair (B), a star just leaving the main sequence (Gaia: 5,670 K, M_G 3.3, so 2 solar radii)"""
    TE = 2400.; h = .08; sc = np.array([.03, .03, .02, .03, .03, .02, .01, .02, .02, .1, .5, .02, .02, .01, .003, .001, .01, .01, .003, .03]); who = 1
    LO = np.array([.1, .6, .3, .1, .6, .3, .3, .001, .5, 130, 2290, -.7, -.7, -.45, 16.1, -.8, -.6, -.6, -.12, -7.]); HI = np.array([2.5, 1.8, 1.4, 2.5, 3., 1.6, .999, 1.2, 1.05, 139, 2510, .7, .7, .45, 16.6, 1.2, .6, .6, .12, 7.])
    def prior(s, q, W, geo=False):
        m = q[0] + q[1] + q[2]; lA = 1 - q[6] * (1 + q[7]); a = 4.2083 * (m * q[9] ** 2) ** (1 / 3) / 215.03
        r = np.r_[(q[9] - 134.63) / 1., (np.hypot(q[11], q[12]) - .331) / .08, max(0, abs(q[13]) - .098) / .08, (q[1] - 1.15) / .12]
        return r if geo else np.r_[r, (abs(q[0] / m - lA) * a - .174) / .02, min(0, lA) / .01, (q[4] - 2.0) / .3, (q[5] - r1(q[2])) / .06, (q[8] - .95) / .06, (q[3] - r1(q[0])) / .1]


class T9427:
    """R9427 (TIC 384628841): no velocities.  Gaia's orbit has significance 8.8 at G 14.2, where hidden pairs' orbits have errors near 0.0155 mas, so a photocentre path of 0.12 au"""
    early = 150.; TE = 2380.; h = .06; sc = np.array([.05, .03, .02, .03, .02, .02, .01, .02, .02, .1, 1., .03, .03, .01, .002, .001, .01, .01, .002, .03])
    LO = np.array([.1, .5, .3, .1, .5, .3, .3, .02, .5, 214, 2260, -.75, -.75, -.6, 10.5, -.8, -.6, -.6, -.15, -7.]); HI = np.array([2.5, 1.5, 1.4, 2.5, 2.5, 1.6, .999, 1.3, 1.05, 229, 2500, .75, .75, .6, 10.8, .8, .6, .6, .15, 7.])
    def prior(s, q, W, geo=False):
        lA = 1 - q[6] * (1 + q[7]); D = [gaia(q, W, s.h, a, b, 221.225, np.arange(-3, 3)) for a, b in ((846.9, 913.5), (913.5, 1068.1))]
        o = min((np.array([d[0] / 18, d[1] / 1.4, d[2] / 18, d[3] / 1.4]) for d in D), key=lambda x: (x * x).sum()); r = np.r_[o, (np.hypot(q[11], q[12]) - .39) / .21, (q[1] - 1.) / .12, (abs(q[0] / q[:3].sum() - lA) * 4.2083 * (q[:3].sum() * q[9] ** 2) ** (1 / 3) / 215.03 - .120) / .035]
        return r if geo else np.r_[r, min(0, lA) / .01, (q[4] - r1(q[1]) - .1) / .15, (q[5] - r1(q[2])) / .06, (q[8] - .95) / .06, (q[3] - r1(q[0])) / .1, (max(lA, 1e-4) - .5 * q[0] ** 4.5) / .1]


class T9547:
    """R9547 (TIC 375356349): as R9427; the photocentre's path, by the same rule, is 0.39 au"""
    early = 250.; TE = 2300.; h = .07; sc = T9427.sc
    LO = np.array([.1, .5, .3, .1, .5, .3, .05, .02, .5, 217, 2180, -.75, -.75, -.6, 13.2, -.8, -.6, -.6, -.15, -7.]); HI = np.array([2.5, 1.6, 1.5, 2.5, 2.5, 1.8, .999, 1.3, 1.05, 233, 2430, .75, .75, .6, 13.55, .8, .6, .6, .15, 7.])
    def prior(s, q, W, geo=False):
        lA = 1 - q[6] * (1 + q[7]); D = [gaia(q, W, s.h, a, b, 224.66, np.arange(-3, 3)) for a, b in ((956.6, 1034.9), (1034.9, 1181.3))]
        o = min((np.array([d[0] / 18, d[1] / 1., d[2] / 18, d[3] / 1.]) for d in D), key=lambda x: (x * x).sum()); r = np.r_[o, (np.hypot(q[11], q[12]) - .343) / .08, (q[1] - 1.) / .15, (abs(q[0] / q[:3].sum() - lA) * 4.2083 * (q[:3].sum() * q[9] ** 2) ** (1 / 3) / 215.03 - .39) / .12]
        return r if geo else np.r_[r, min(0, lA) / .01, (q[4] - r1(q[1]) - .1) / .15, (q[5] - r1(q[2])) / .06, (q[8] - .9) / .1, (q[3] - r1(q[0])) / .1, (max(lA, 1e-4) - .5 * q[0] ** 4.5) / .1]


class T5754:
    """R5754 (TIC 339166307): three stars of type B or A behind two magnitudes of dust, no velocities; Gaia's photocentre goes round on 0.557 au.  Crowded sky: each sector's depths may be off by a factor (sf)"""
    early = 350.; TE = 2800.; h = .09; sf = .10; sc = np.array([.1, .06, .06, .1, .05, .05, .01, .03, .02, .3, 3., .03, .03, .01, .002, .001, .01, .01, .002, .03])
    LO = np.array([.3, .8, .8, .3, .8, .8, .05, .2, .5, 393, 2600, -.6, -.6, -.25, 18.75, -.8, -.6, -.6, -.2, -7.]); HI = np.array([9., 7., 7., 7., 5., 5., .7, 1.6, 1.05, 405, 3005, .6, .6, .25, 18.83, .8, .6, .6, .2, 7.])
    def prior(s, q, W, geo=False):
        lA = 1 - q[6] * (1 + q[7]); D = [gaia(q, W, s.h, a, b, 398.964, np.arange(-1, 3)) for a, b in ((765.345, 965.519), (965.519, 1164.31))]
        o = min((np.array([d[0] / 20, d[1] / 2.2, d[2] / 20, d[3] / 2.2]) for d in D), key=lambda x: (x * x).sum()); r = np.r_[o, (np.hypot(q[11], q[12]) - .256) / .09, max(0, abs(q[13]) - .0054) / .052, np.log(q[1:3].sum() / 6.) / .4, (abs(q[0] / q[:3].sum() - lA) * 4.2083 * (q[:3].sum() * q[9] ** 2) ** (1 / 3) / 215.03 - .557) / .035]
        return r if geo else np.r_[r, min(0, lA) / .01, np.log(q[4] / r1(q[1]) / 1.15) / .2, np.log(q[5] / r1(q[2]) / 1.15) / .2, np.log(q[3] / r1(q[0]) / 1.15) / .3, np.log(q[7] / (q[2] / q[1]) ** 3) / .3, (q[8] - .9) / .1, np.log(max(lA, 1e-3) / q[6] / (q[0] / q[1]) ** 3) / .5]


class T7310:
    """R7310 (TIC 366256144): no velocities; Gaia's photocentre goes round on 0.624 au, most of what the wide orbit allows"""
    early = 400.; TE = 2350.; h = .08; sf = .06; sc = np.array([.05, .03, .02, .03, .02, .02, .01, .02, .02, .1, 1., .03, .03, .01, .002, .001, .01, .01, .002, .03])
    LO = np.array([.1, .4, .3, .05, .4, .3, .005, .02, .5, 376, 2155, -.7, -.7, -.45, 16.6, -.8, -.6, -.6, -.15, -7.]); HI = np.array([2.5, 1.5, 1.5, 2.5, 2.2, 1.7, .999, 1.3, 1.05, 387, 2545, .7, .7, .45, 16.7, .8, .6, .6, .15, 7.])
    def prior(s, q, W, geo=False):
        lA = 1 - q[6] * (1 + q[7]); D = [gaia(q, W, s.h, a, b, 381.349, np.arange(-1, 3)) for a, b in ((805.151, 933.251), (933.251, 1186.5))]
        o = min((np.array([d[0] / 10, d[1] / 1.2, d[2] / 10, d[3] / 1.2]) for d in D), key=lambda x: (x * x).sum()); r = np.r_[o, (np.hypot(q[11], q[12]) - .372) / .05, max(0, abs(q[13]) - .087) / .1, (max(q[0], q[1]) - 1.05) / .12, (abs(q[0] / q[:3].sum() - lA) * 4.2083 * (q[:3].sum() * q[9] ** 2) ** (1 / 3) / 215.03 - .624) / .025]
        return r if geo else np.r_[r, min(0, lA) / .01, (q[4] - r1(q[1]) - .03) / .1, (q[5] - r1(q[2])) / .06, (q[8] - .95) / .06, (q[3] - r1(q[0])) / .15, np.log(q[7] / (q[2] / q[1]) ** 4.5) / .4, (0 if lA < .5 else np.log(q[6] / lA / (q[1] / q[0]) ** 4.5) / .4)]


SPOTTED = {'9427': (1671.38774, 1676.9117, 10.6639595), '9547': (2289.39931, 2296.9163, 13.3825383), '5754': (2357.953, 2348.3704, 18.7886), '7310': (2355.0661, 2347.1, 16.649)}      # main and second eclipse, period


CLASSES = {'387': T387, '153': T153, '5722': T5722, '9427': T9427, '9547': T9547, '5754': T5754, '7310': T7310}      # ../turning/turning.py adds its own


class Star:
    who = 0
    def __init__(s, k, only=None):
        s.k = k; c = CLASSES[k](); s.who = getattr(c, 'who', 0); s.sf = getattr(c, 'sf', 0); NEAR = .45 if k == '5754' else .3; s.TE, s.h, s.sc, s.LO, s.HI, s.prior, s.c = c.TE, c.h, c.sc, c.LO, c.HI, c.prior, c
        a, b = Z[k + '_tess'], Z[k + '_ground'] if k != '5722' or os.environ.get('NOZTF') else np.array(ztf5722()); s.T, s.F, s.E = np.concatenate([a, b], 1); s.n = a.shape[1]; s.rv = Z[k + '_rv'] if k + '_rv' in Z else None
        if k in SPOTTED:      # each sector's errors widened to its own scatter away from the eclipses, and 6% of the depth allowed for spots within them
            c0, c1, P = SPOTTED[k]; u = abs(((s.T[:, None] - np.array([c0, c1])) / P + .5) % 1 - .5).min(1) * P; g = np.cumsum(np.r_[0, np.diff(s.T) > 20])
            for i in np.unique(g): j = g == i; s.E[j] *= max(1, 1.48 * np.median(abs((s.F[j & (u > NEAR)] - 1) / s.E[j & (u > NEAR)])))
            s.E = np.hypot(s.E, np.where(u < NEAR / 2, .06 * (1 - s.F).clip(0), 0))
        s.sec = np.cumsum(np.r_[0, np.diff(s.T) > 5]) if s.sf else None; s.sfg = np.array([s.sf if s.T[s.sec == i].mean() < 4030 else getattr(c, 'sf_new', s.sf) for i in range(s.sec[-1] + 1)]) if s.sf else None; s.span = min(s.T.min(), s.TE, 1e9 if s.rv is None else s.rv[0].min()) - 5, s.T.max() + 5; s.span = min(s.span[0], getattr(c, 'early', 1e9)), s.span[1]
    def light(s, q):
        R, U, g0 = path(q, s.TE, *s.span, s.h); o = np.empty(len(s.T)); n = s.n
        o[:n] = lose(q, s.T[:n], RC, np.empty(n), R, U, g0, s.h, q[8], .4, .4); o[n:] = lose(q, s.T[n:], RC, np.empty(len(s.T) - n), R, U, g0, s.h, min(1., q[8] + .05), .65, .65); return o, (R, U, g0)
    def velocity(s, q, W):
        v = np.array([-KMS * (M.at(*W, s.h, t)[s.who, 2] - M.at(*W, s.h, t - .02)[s.who, 2]) / .02 for t in s.rv[0] + .01]); w = 1 / (s.rv[2] ** 2 + (1.5 if s.who == 0 else 5.) ** 2); 
        if s.who: v = v - v.mean(); y = s.rv[1]; g = np.linalg.solve([[w.sum(), (w * v).sum()], [(w * v).sum(), (w * v * v).sum() + 11.]], [(w * y).sum(), (w * v * y).sum() + 11.]); s.kappa = np.clip(g[1], .5, 1.); v = v * s.kappa      # the third star's lines, unresolved, pull a pair star's swing in by one factor
        g = ((s.rv[1] - v) * w).sum() / w.sum(); return v + g, np.sqrt(w)
    def res(s, q, f=1., parts=False):
        if np.hypot(q[16], q[17]) > .85 or np.hypot(q[11], q[12]) > E2MAX: return np.full(len(s.T) + (0 if s.rv is None else s.rv.shape[1]) + NP, 20.)
        m, W = s.light(q); G = np.zeros(0)
        if s.sf:      # each sector's depths times its own factor near one: neighbours' light in the pixels
            g = np.ones(s.sec[-1] + 1); d = (1 - m) / s.E; y = (1 - s.F) / s.E; g = (np.bincount(s.sec, d * y) + s.sfg ** -2.) / (np.bincount(s.sec, d * d) + s.sfg ** -2.); m = 1 - g[s.sec] * (1 - m); G = (g - 1) / s.sfg; s.scale = g
        r = [(s.F - m) / s.E / f]
        if s.rv is not None: v, w = s.velocity(q, W); r.append((s.rv[1] - v) * w)
        r.append(np.r_[s.prior(q, W), G, np.zeros(NP)][:NP])
        if parts: return r, m
        r = np.concatenate(r); return np.where(np.isfinite(r), r, 20.).clip(-200, 200)
    def cost(s, q, cap=5.):
        r = s.res(q, parts=True)
        if isinstance(r, np.ndarray): return 1e9      # an orbit past the allowed stretch
        r, m = r; return sum((x.clip(-cap, cap) ** 2).sum() for x in r[:-1]) + (r[-1] ** 2).sum()
    def flat(s):
        """the same sum with no eclipse at all"""
        return (((s.F - 1) / s.E).clip(-5, 5) ** 2).sum()
    def fit(s, q, f=1., n=12):
        lo, hi = s.LO, s.HI; q = np.clip(q, lo + 1e-8, hi - 1e-8); return least_squares(lambda x: s.res(x, f), q, bounds=(lo, hi), x_scale=s.sc, loss='soft_l1', f_scale=2., max_nfev=n).x


# the times-first search: eclipses (time, error, greatest distance of the two stars' middles, exact depth known?), empty stretches, wide events
EV = {'387': [(970.749, .10, .9, 0), (1074.542, .09, .6, 0), (1352.845, .09, .6, 0), (1457.557, .10, .8, 0), (1700.822, .12, 1.0, 0), (1735.6972, .004, 1.27, 1), (1770.4905, .004, 1.28, 1), (1805.2477, .004, 1.35, 1)],
      '153': [(2968.743, .004, 1.0, 0), (2978.150, .004, 1.0, 0), (2544.80, .10, 1.0, 0)],
      '5722': [(t, .006, 2.0, 0) for t in (1714.56, 1730.934, 1878.159, 1894.482, 1910.875, 2434.144, 2614.044, 2630.389, 2646.732, 2663.087, 1722.543, 1886.11, 1902.545, 1918.958, 2426.02, 2442.442, 2638.75, 2655.098)],
      '9547': [(t, .009, 1.35, 0) for t in (1553.364, 1566.746, 1547.573, 1560.955, 2289.399, 2302.782, 2283.533, 2296.916, 3025.504, 3038.880)],
      '5754': [(t, .005, 5., 0) for t in (1606.4137, 1615.6144, 2310.8090, 2320.3818, 2329.5855, 2339.1744, 2348.3704, 2357.9488, 3043.5578, 3053.1386, 3062.3385, 3071.9228, 3081.1277, 3090.7048, 4048.8061, 4067.5883, 4076.8223, 4086.3658, 4095.6004, 4105.1506, 4114.3878, 4123.9341)],
      '7310': [(t, .004, 1.9, 0) for t in (1605.8812, 1614.4046, 1622.5191, 2338.4285, 2355.0661, 3071.0124, 3079.8037, 3087.6503)],
      '9427': [(t, .004, 1.3, 0) for t in (1628.728, 1650.059, 1660.716, 1671.389, 1682.055, 2364.551, 2385.869, 3100.353, 3111.014, 3121.674, 1634.26, 1644.922, 1655.586, 1666.25, 1676.91, 2370.071, 2380.729, 3105.867, 3116.537)]}

ORB = ((2383.3, .17, .30), (2395.5, -.24, .235))      # R5722's wide orbit by its velocities alone: time of the pair in front near 2400, e cos w, e sin w


@nb.njit(fastmath=True)
def low(R, U, g0, h, a, b, ex, n):
    """least distance of B and C in a..b, away from the times ex"""
    best = 1e9; x = a
    while x < b:
        ok = True
        for z in ex:
            if abs(x - z) < .6: ok = False
        if ok: r = M.at(R, U, g0, h, x); best = min(best, np.hypot(r[1, 0] - r[2, 0], r[1, 1] - r[2, 1]))
        x += n
    return best


@nb.njit(fastmath=True)
def hide(R, U, g0, h, t):
    """distance on the sky from A to the nearer of its companions behind it"""
    r = M.at(R, U, g0, h, t); d = 300.
    for j in (1, 2):
        if r[j, 2] < r[0, 2]: d = min(d, np.hypot(r[j, 0] - r[0, 0], r[j, 1] - r[0, 1]))
    return d


class Times:
    def __init__(s, k):
        s.S = Star(k); s.k = k; s.ht = min(.1, SPOTTED[k][2] / 150) if k in SPOTTED else .1; t = np.sort(s.S.T[:s.S.n]); g = np.split(t, np.flatnonzero(np.diff(t) > .45) + 1); s.span = [(x[0] + .1, x[-1] - .1) for x in g if x[-1] - x[0] > 1.2]; s.ex = np.array([e[0] for e in EV[k] if e[1] < .01]); s.free = [0, 1, 2] + list(range(9, 20))
    def res(s, v, b, f, n):
        S = s.S; p = b.copy(); p[s.free] = v
        if np.hypot(p[16], p[17]) > .85 or np.hypot(p[11], p[12]) > E2MAX: return np.full(n, 60.)
        chord = EV[s.k][0][3] == 2
        if chord: p[3], p[4], p[5] = r1(p[0]), r1(p[1]), r1(p[2])
        W = path(p, S.TE, *S.span, s.ht); o = []
        for t, e, d, exact in EV[s.k]:
            x, q = sep(*W, s.ht, t, min(3., .3 * p[14]), 60)
            if chord:      # d: half the eclipse's length, which with the pair's speed gives how far off centre it passes
                Rs = p[4] + p[5]; v = 2 * np.pi * 4.2083 * ((p[1] + p[2]) / p[14]) ** (1 / 3); b_ = np.sqrt(max(0., Rs * Rs - (.95 * v * d) ** 2)); o += [(x - t) / max(e, f), (q - b_) / (.2 * Rs) if b_ > 0 or q > .5 * Rs else 0.]; continue
            o += [(x - t) / max(e, f), (q - d) / .15 if exact else max(0, q - d) / .25]
        for a, c in s.span: o.append(max(0, p[4] + p[5] - low(*W, s.ht, a, c, s.ex, .05)) / .2)
        if s.k == '153':
            for t in (1174.534, 1658.194): o.append(max(0, hide(*W, s.ht, t) - 1.2) / max(.4, 20 * f))
        if S.rv is not None: h = S.h; S.h = s.ht; u, w = S.velocity(p, W); S.h = h; o += list((S.rv[1] - u) * w)
        h = S.c.h; S.c.h = s.ht; o += list(S.prior(p, W, True)); S.c.h = h; o = np.array(o); return np.where(np.isfinite(o), o, 60).clip(-300, 300)


def starts(a):
    k, TL, sd, P0, P1 = a; g = np.random.default_rng(sd); X = Times(k); S = X.S; t0 = time.time(); O = [tuple(x) for x in json.load(open(WHERE + f'starts-{k}.json'))[sd % 4:24:4]] if os.path.exists(WHERE + f'starts-{k}.json') else []; F = X.free; old = len(O)
    while time.time() - t0 < TL:
        P = g.uniform(P0, P1); b = np.zeros(20); e = g.random() * .6; w = g.random() * 2 * np.pi
        if k == '387':
            side = g.integers(2); b[:9] = [1.1, 1, 1, 1., 1, 1, .45, 1, .9]; b[9:13] = [502.85, *((1723., -.16, -.10) if side == 0 else (1922.6, .16, .10))]; b[12] *= g.choice([1, -1]); b[15] = .4905 / P
            if P > 50: w = np.pi / 2 * g.choice([1, -1]) + g.normal() * .1
            b[16:18] = e * np.cos(w), e * np.sin(w); b[18] = g.choice([1, -1]) * 1.28 / (4.2083 * (2 * P * P) ** (1 / 3))
        elif k == '9427':
            b[:9] = [.5, 1., .75, .5, 1.05, .74, .75, .3, .95] if g.random() < .4 else [.85, 1., .75, .82, 1.05, .74, .5, .3, .95]; w2 = g.random() * 6.3; b[9:13] = 221.2 + g.normal(), g.uniform(2280, 2490), .39 * np.cos(w2), .39 * np.sin(w2); b[15] = (2380.729 - S.TE) / P; b[16:18] = -.03, g.normal() * .1; b[18] = g.choice([1, -1]) * .03
        elif k == '9547':
            b[:9] = [.5, 1., .85, .5, 1.05, .82, .65, .45, .9] if g.random() < .4 else [1.1, 1., .8, 1.15, 1.05, .78, .28, .4, .9]; w2 = g.random() * 6.3; b[9:13] = 224.66 + g.normal(), g.uniform(2188, 2412), .343 * np.cos(w2), .343 * np.sin(w2); b[15] = (2296.916 - S.TE) / P; b[16:18] = -.097, g.normal() * .1; b[18] = g.choice([1, -1]) * .02
        elif hasattr(S.c, 'first'): b = S.c.first(g, P)
        elif k == '5754':
            m = np.exp(g.normal() * .25); b[:9] = [g.uniform(1.5, 5) * m, 3 * m, 3 * m, 2.6, 2.6, 2.6, g.uniform(.15, .45), 1, .9]; w2 = g.random() * 6.3; b[9:13] = 398.96 + g.normal() * 1.5, g.uniform(2601, 3000), .256 * np.cos(w2), .256 * np.sin(w2); u = g.random() < .5; b[15] = ((2809.5 if u else 2800.2) - S.TE) / P; b[16:18] = -.016 if u else .016, g.normal() * .1; b[18] = g.choice([1, -1]) * .05
        elif k == '7310':
            b[:9] = [1.05, .75, .75, 1.05, .74, .74, .08, 1, .95] if g.random() < .5 else [1.4, 1.05, .9, .6, 1.05, .88, .6, .5, .95]; w2 = g.random() * 6.3; b[9:13] = 381.35 + g.normal(), g.uniform(2160, 2540), .372 * np.cos(w2), .372 * np.sin(w2); u = g.random() < .5; b[15] = ((2355.066 if u else 2347.1) - S.TE) / P; b[16:18] = .033 if u else -.033, g.normal() * .1; b[18] = g.choice([1, -1]) * .035
        elif k == '5722':
            b[:9] = [.8, 1.15, .82, .75, 2.0, .8, .75, .1, .95]; w2 = g.integers(2)      # the two readings of Gaia's velocities, 14 km/s in 134.6 d over 33 in 16.351 d
            b[9:13] = 134.63 + g.normal() * .7, ORB[w2][0] + g.normal() * 9, ORB[w2][1] + g.normal() * .05, ORB[w2][2] + g.normal() * .05; b[15] = (2393.16 - S.TE) / P; b[16:18] = .011, g.normal() * .1; b[18] = g.choice([1, -1]) * .012
        else:
            b[:9] = [1.5, .89, .89, 1.8, .87, .87, .1, 1, .97]; b[9:13] = 243.161 + g.normal() * 1.5, 3002.98, -.0325, .278; first = g.random() < .5; fr = 9.407 / P if first else 1 - 9.407 / P; ec = np.pi / 2 * (fr - .5)
            if abs(ec) > .75: continue
            b[15] = ((2968.743 if first else 2978.150) - S.TE) / P; b[16:18] = ec, np.clip(g.normal() * .3, -.3, .3); b[18] = g.normal() * .02
        b[13] = g.normal() * (.1 if k in LOOSE else .015); b[14] = P; b[19] = g.normal() * .35 + (np.pi if g.random() < .4 else 0) if k not in LOOSE else g.uniform(-np.pi, np.pi); hop = len(O) > 4 and g.random() < .6
        if hop: O.sort(key=lambda x: x[0]); b = np.array(O[min(int(g.exponential(1.5)), len(O) - 1)][1]) + S.sc * g.normal(size=20) * g.choice([2, 6, 15])       # a step from one of the best so far
        b = np.clip(b, S.LO + 1e-9, S.HI - 1e-9); v = b[F]
        if np.hypot(b[11], b[12]) > E2MAX - .01 or np.hypot(b[16], b[17]) > .84: continue
        n = 2 * len(EV[k]) + len(X.span) + {'153': 2}.get(k, 0) + (0 if S.rv is None else S.rv.shape[1]) + len(S.prior(b, path(b, S.TE, *S.span, S.h), True))
        try:
            for f, l, m in ((.05, 'soft_l1', 12), (.01, 'linear', 14)) if hop else ((.4, 'soft_l1', 10), (.1, 'soft_l1', 12), (.02, 'soft_l1' if k in LOOSE else 'linear', 12)): v = least_squares(X.res, v, args=(b, f, n), bounds=(S.LO[F], S.HI[F]), x_scale=S.sc[F], loss=l, max_nfev=m).x
        except (ValueError, np.linalg.LinAlgError): continue
        p = b.copy(); p[F] = v; p[3:6] = [r1(z) for z in p[:3]] if EV[k][0][3] == 2 else p[3:6]; O.append((float((X.res(v, b, .004, n) ** 2).sum()), p.tolist()))
    return O[old:] if old == 0 else O


def polish(a):
    k, L, sd, TL = a; g = np.random.default_rng(sd); S = Star(k); t0 = time.time(); O = []
    for q in L:
        q = np.array(q)
        for f, n in ((6., 6), (2., 6), (1., 8)): q = S.fit(q, f, n)
        O.append((S.cost(q), q))
        if time.time() - t0 > TL * .6: break
    b = min(O, key=lambda z: z[0])
    while time.time() - t0 < TL:
        x = S.fit(b[1] + S.sc * g.normal(size=20) * g.choice([.3, 1, 3]), 2., 6); x = S.fit(x, 1., 8); c = S.cost(x)
        O.append((c, x))
        if c < b[0]: b = (c, x)
    return [(c, list(x)) for c, x in sorted(O, key=lambda z: z[0])[:3]]


def held(a):
    q, w, sd, TL = a; g = np.random.default_rng(sd); S = Star('387'); S.LO, S.HI = S.LO.copy(), S.HI.copy(); q = np.array(q); t0 = time.time(); S.LO[3] = .001; q[3] = .002; b = (1e9, q)
    for m in np.linspace(q[0], w, 4)[1:]: S.LO[0], S.HI[0] = m - .01, m + .01; q[0] = m; q = S.fit(q, 1.5, 6)
    while True:
        x = S.fit(q, 1., 8); c = S.cost(x); b = min(b, (c, x), key=lambda z: z[0])
        if time.time() - t0 > TL: return float(b[0]), b[1]
        q = b[1] + S.sc * g.normal(size=20) * g.choice([.3, 1, 3])


def shared(a):
    """R5722 with its share of the measured light held at D: the same eclipses, other sizes"""
    D, TL = a; q = np.array(next(iter(json.load(open(H + 'solutions.json'))['5722'].values()))[1]); X = Star('5722'); X.LO, X.HI = X.LO.copy(), X.HI.copy(); g = np.random.default_rng(int(D * 100)); t0 = time.time()
    for d in np.linspace(q[8], D, 4)[1:]: X.LO[8], X.HI[8] = d - .01, d + .01; q[8] = d; q = X.fit(q, 1.5, 8)
    b = (1e9, q)
    while time.time() - t0 < TL:
        x = X.fit(q, 1., 9); c = X.cost(x); b = (c, x) if c < b[0] else b; q = b[1] + X.sc * g.normal(size=20) * g.choice([.3, 1, 3])
    return D, round(float(b[0]), 1), np.round(b[1], 7).tolist()


def ztf5722():
    """ZTF's points of R5722 (DR23; no fit has seen them), each camera over its own median"""
    d = np.genfromtxt(H + 'r5722-ztf.csv.gz', delimiter=',', names=True, dtype=None, encoding=None); f, e = np.ones(len(d)), np.ones(len(d))
    for o in np.unique(d['obj']): k = d['obj'] == o; f[k] = 10 ** (-.4 * (d['mag'][k] - np.median(d['mag'][k]))); e[k] = np.hypot(1.48 * np.median(abs(f[k] - 1)), .006)
    return d['t'], f, e


def lean(p): c1, c2 = p[13], p[18]; return np.degrees(np.arccos(np.clip(c1 * c2 + np.sqrt(1 - c1 * c1) * np.sqrt(1 - c2 * c2) * np.cos(p[19]), -1, 1)))


def errors(S, q):
    """from the curvature, each point's error widened to the scatter left"""
    r = S.res(q); n = len(S.T); J = np.empty((len(r), 20)); h = S.sc * .02
    for i in range(20): a, b = q.copy(), q.copy(); a[i] += h[i]; b[i] -= h[i]; J[:, i] = (S.res(a) - S.res(b)) / (2 * h[i])
    k = abs(r) < 5; return np.sqrt(np.diag(np.linalg.pinv(J[k].T @ J[k])) * max(1, (r[:n][k[:n]] ** 2).mean()))


def groups(E, gap):
    O = []
    for x in E:
        if O and x[0] - O[-1][-1][0] < gap: O[-1].append(x)
        else: O.append([x])
    return O


def eclipses(S, q, a, b):
    """every dip of the model from a to b: (middle, depth, hours)"""
    X = Star.__new__(Star); X.__dict__.update(S.__dict__); t = np.arange(a, b, .02); X.T = t; X.n = len(t); X.span = min(a, S.TE) - 5, b + 5; m = X.light(np.r_[q[:8], 1., q[9:]])[0]; e = np.flatnonzero(np.diff(np.r_[0, (m < .997).astype(int), 0])); O = []
    for u, v in zip(e[::2], e[1::2]): j = u + m[u:v].argmin(); O.append((t[j], 1 - m[j], 24 * (t[v - 1] - t[u])))
    return O


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    do = sys.argv[1]
    if do == 'starts':
        k, TL, sd = sys.argv[2], float(sys.argv[3]), int(sys.argv[4]); R = {'387': [(34.5, 35.), (69., 70.)] * 2, '153': [(13, 20), (20, 25), (25, 31), (31, 42)], '5722': [(16.32, 16.38)] * 4, '9427': [(10.655, 10.675)] * 4, '9547': [(13.36, 13.41)] * 4, '5754': [(18.765, 18.815)] * 4, '7310': [(16.63, 16.67)] * 4}[k]
        if len(sys.argv) > 5: R = [(float(sys.argv[5]), float(sys.argv[6]))] * 4
        F = H + f'starts-{k}.json'
        with ProcessPoolExecutor(4) as e: O = [x for r in e.map(starts, [(k, TL, sd + i, *R[i]) for i in range(4)]) for x in r]
        O = sorted({round(x[0], 2): x for x in (json.load(open(F)) if os.path.exists(F) else []) + O}.values(), key=lambda x: x[0])[:150]; json.dump([[round(c, 1), np.round(p, 6).tolist()] for c, p in O], open(F, 'w')); print(len(O))
        for c, p in O[:14]: print(' ', round(c, 1), ' '.join('%s=%.3f' % (a, p[i]) for i, a in enumerate(NAMES) if i in (0, 1, 2, 9, 11, 12, 13, 14, 16, 17, 18, 19)))
    if do == 'light':
        # the best starts, one for each period and sense of turning, each on its own process; then random steps from the survivors
        k, TL = sys.argv[2], float(sys.argv[3]); O = json.load(open(H + f'starts-{k}.json')); F = H + 'solutions.json'; J = json.load(open(F)) if os.path.exists(F) else {}; fam = {}
        for c, p in O:
            f = '%.1f d, %s' % (p[14], 'with' if np.cos(p[19]) > 0 else 'against'); f = f if k == '153' else f.split('.')[0] + ' d,' + f.split(',')[1]
            if f not in fam or len(fam[f]) < 3: fam.setdefault(f, []).append(p)
        old = J.get(k, {}); jobs = [(k, fam[f] + ([old[f][1]] if f in old else []), i, TL) for i, f in enumerate(list(fam)[:int(sys.argv[4])])]; names = list(fam)
        if len(sys.argv) > 5: f = sys.argv[5]; names = [f] * 4; jobs = [(k, [old[f][1]], i + int(time.time()) % 999, TL) for i in range(4)]
        with ProcessPoolExecutor(4) as e: R = list(e.map(polish, jobs))
        if len(sys.argv) > 5: old.pop(f)
        for f, r in zip(names, R):
            if f not in old or r[0][0] <= old[f][0] or len(sys.argv) < 6: old[f] = [round(r[0][0], 1), np.round(r[0][1], 7).tolist()]
        J[k] = dict(sorted(old.items(), key=lambda z: z[1][0])); json.dump(J, open(F, 'w'), indent=0)
        for f in list(J[k])[:12]: print(f, J[k][f][0], ' '.join('%s=%.3f' % z for z in zip(NAMES, J[k][f][1])))
    if do == 'shares':
        with ProcessPoolExecutor(4) as e: R = list(e.map(shared, [(d, float(sys.argv[2])) for d in (.51, .8, .93)]))
        json.dump(R, open(H + 'r5722-shares.json', 'w'))
    if do == 'r5722':
        out = []
        def say(x): out.append(x); print(x)
        R = json.load(open(H + 'r5722-shares.json')); t, f, e = ztf5722(); S = Star('5722'); say('ZTF, %d points BTJD %.0f to %.0f, in no fit.  Without eclipses chi2 (each point 25 at most) %.0f.' % (len(t), t.min(), t.max(), (((f - 1) / e).clip(-5, 5) ** 2).sum())); L = []
        for D, c, q in R:
            q = np.array(q); X = Star('5722'); X.T = t; X.n = len(t); X.span = 1100., t.max() + 5; m = X.light(q)[0]; k = m < .985; y = 1 - f; b = 1 - m; w = 1 / e ** 2
            u = k & (abs(y - b) < 5 * e); a = (w * y * b)[u].sum() / (w * b * b)[u].sum(); nights = np.unique(np.floor(t[k] - .1))
            say('share of the light %.2f: fit chi2 %.0f; masses %.2f %.2f %.2f, radii %.2f %.2f %.2f; lean %.1f deg; e1 %.3f; ZTF chi2 %.0f, %d points on %d nights where over 1.5%% is due, depth seen over foretold %.2f +- %.2f' % (D, c, *q[1:3], q[0], *q[4:6], q[3], lean(q), np.hypot(q[16], q[17]), (((f - m) / e).clip(-5, 5) ** 2).sum(), k.sum(), len(nights), a, 1 / np.sqrt((w * b * b)[u].sum())))
            E = [x for x in eclipses(S, q, -400., 9000.) if x[1] * D > .01 and x[2] < 14]; say('   seasons: ' + '; '.join('%s to %s, %d dips' % (day(g[0][0])[:10], day(g[-1][0])[:10], len(g)) for g in groups(E, 100) if len(g) > 5)); L.append([(x[0], x[1] * D) for x in eclipses(S, q, 4390., 4950.)])
        say('\nnext eclipses, by the three fits (middle, UTC; percent of the light in TESS\'s pixels):')
        for x, d in L[-1]:
            z = [min(l, key=lambda v: abs(v[0] - x)) for l in L]
            if d > .01 and max(abs(v[0] - x) for v in z) < 1: say('  %s (%s h)  %s' % (day(np.mean([v[0] for v in z])), ' '.join('%+.1f' % (24 * (v[0] - np.mean([v[0] for v in z]))) for v in z), ' '.join('%.0f%%' % (100 * v[1]) for v in z)))
        open(H + 'r5722-output.txt', 'w').write('\n'.join(out) + '\n')
    if do == 'say':
        J = json.load(open(H + 'solutions.json')); out = []
        def say(x): out.append(x); print(x)
        for k in sys.argv[2:] or J:
            S = Star(k); say('\n==== TIC %s: %d TESS points, %d nights from the ground; with no eclipse at all chi2 %.0f' % ({'387': 387238782, '153': 153592466, '5722': 142413020, '9427': 384628841, '9547': 375356349, '5754': 339166307, '7310': 366256144}[k], S.n, len(S.T) - S.n, S.flat()))
            for f in list(J[k])[:6]:
                c, q = J[k][f]; q = np.array(q); r, m = S.res(q, parts=True); e = errors(S, q); n = S.n; T, y = S.T, (S.F - 1) / S.E
                say('\n%s: chi2 %.0f (TESS %.0f, ground %.0f%s, priors %.1f); the two orbits lean %.1f deg' % (f, c, (r[0][:n].clip(-5, 5) ** 2).sum(), (r[0][n:].clip(-5, 5) ** 2).sum(), ', velocities %.1f for %d' % ((r[1] ** 2).sum(), len(r[1])) if len(r) > 2 else '', (r[-1] ** 2).sum(), lean(q)))
                say('  ' + ' '.join('%s=%.5g(%.1g)' % z for z in zip(NAMES, q, e))); lA = 1 - q[6] * (1 + q[7]); say('  light of A %.2f; e1 %.3f, e2 %.3f' % (lA, np.hypot(q[16], q[17]), np.hypot(q[11], q[12])))
                G = [x for x in zip(T[n:], y[n:], m[n:]) if x[2] < .985 or x[1] < -3.5]; say('  ground nights in a foretold eclipse, or 3.5 sigma faint: ' + ', '.join('%.2f seen %.0f%% foretold %.0f%%' % (t, -100 * a * S.E[n:][abs(T[n:] - t) < 1e-9][0], 100 - 100 * b) for t, a, b in G))
                E = eclipses(S, q, -1000., 14000.); say('  seasons (dips over 1%): ' + '; '.join('%s to %s, %d dips, to %.0f%%' % (day(g[0][0])[:7], day(g[-1][0])[:7], len(g), 100 * max(x[1] for x in g)) for g in groups([x for x in E if x[1] > .01], 400)))
                say('  next: ' + ', '.join('%s %.0f%%' % (day(x[0]), 100 * x[1]) for x in E if x[0] > 4381 and x[1] > .01)[:400])
        if len(sys.argv) < 3: open(H + 'output.txt', 'w').write('\n'.join(out) + '\n')
    if do == 'yearly':
        # the median main eclipse of each year on the house's clock and box (0.012 of a turn each side), against ASAS-SN's (reviews/2026-12-29-fable51-run78-asks/yearly_t0.txt), which no fit has seen
        import re; k_ = sys.argv[2]; c0, _, P0 = SPOTTED[k_]; b = ''; Y = []; on = False; out = []
        for l in open(H + '../../../2026-12-29-fable51-run78-asks/yearly_t0.txt'):
            if l[0] == 'R': on = l.startswith('R' + k_); b = l.split()[1][0]
            z = re.match(r' +(\d{4}): depth +(-?\d+) \+- +(\d+)', l)
            if on and z: Y.append((int(z[1]), b, int(z[2]), int(z[3])))
        for f, (c, q) in json.load(open(H + 'solutions.json'))[k_].items():
            q = np.array(q); X = Star(k_); M_ = []
            for y, *_ in Y: a = (y - 2000) * 365.25 - 5455.5; t = np.arange(a, a + 365, .01); t = t[abs(((t - c0) / P0 + .5) % 1 - .5) < .012]; X.T = t; X.n = 0; X.span = min(a, X.TE) - 5, max(a + 370, X.TE) + 5; M_.append(-2500 * np.log10(np.median(X.light(np.r_[q[:8], q[8] - .05, q[9:]])[0])))
            M_ = np.array(M_); D, e = (np.array([v[i] for v in Y], float) for i in (2, 3)); k = (M_ * D / e ** 2).sum() / (M_ ** 2 / e ** 2).sum()
            out.append('%s: fit chi2 %.0f; ASAS-SN chi2 for %d years: %.0f with no eclipses, %.0f with the model\'s at %.2f of their depth\n  ' % (f, c, len(Y), (D ** 2 / e ** 2).sum(), ((D - k * M_) ** 2 / e ** 2).sum(), k) + ', '.join('%d%s seen %d+-%d model %.0f' % (*v, m) for v, m in zip(Y, M_)) + ' (mmag)')
            E = [x for x in eclipses(X, q, -4000., 24000.) if x[2] < 14]
            for d in (.01, .05): out.append('  over %.0f%%: ' % (100 * d) + '; '.join('%.1f to %.1f, %d dips, to %.0f%%' % (2014.94 + g[0][0] / 365.25, 2014.94 + g[-1][0] / 365.25, len(g), 100 * q[8] * max(x[1] for x in g)) for g in groups([x for x in E if x[1] * q[8] > d], 400)))
            if k_ == '9547': out.append('  dips over 10%, 2017 on: ' + ', '.join('%s %.0f%% %.0f h' % (day(x[0]), 100 * q[8] * x[1], x[2]) for x in E if x[1] * q[8] > .1 and 750 < x[0] < 8500))
        print('\n'.join(out)); open(H + f'r{k_}-output.txt', 'w').write('\n'.join(out) + '\n')
    if do == 'weigh':
        # TIC 387238782: the third star held at each weight, with Gaia's orbit size left out of the fit (run with NOA0=1); what the eclipses alone say
        J = json.load(open(H + 'solutions.json'))['387']; TL = float(sys.argv[2]); fam = [f for f in J if f.startswith('34')][:2]; W = [.6, .9, 1.2, 1.6, 2.0]
        with ProcessPoolExecutor(4) as e: R = list(e.map(held, [(J[f][1], w, i, TL) for i, (f, w) in enumerate((f, w) for f in fam for w in W)]))
        O = {f: [[w, round(R[i * len(W) + j][0], 1), np.round(R[i * len(W) + j][1], 6).tolist()] for j, w in enumerate(W)] for i, f in enumerate(fam)}; json.dump(O, open(H + 'weigh-387.json', 'w'))
        for f in O: print(f, ', '.join('%.1f: %.1f' % (w, c) for w, c, _ in O[f]))
    if do == 'figure':
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
        J = json.load(open(H + 'solutions.json')); K = [k for k in ('387', '153', '5722', '9427', '9547') if k in J]; ti = {'9427': 'R9427', '9547': 'R9547', '387': 'TIC 387238782', '153': 'TIC 153592466', '5722': 'R5722'}
        f, a = plt.subplots(len(K), 2, figsize=(14, 3.6 * len(K)), facecolor='#fcfcfb', gridspec_kw=dict(width_ratios=[3, 1.3]), squeeze=False); yr = lambda t: 2014.94 + np.asarray(t) / 365.25
        for r, k in enumerate(K):
            S = Star(k); nm = next(iter(J[k])); q = np.array(J[k][nm][1]); E = eclipses(S, q, -400., 7300.); m = S.light(q)[0]; x = a[r, 0]
            x.vlines(yr([e[0] for e in E]), 0, [100 * e[1] for e in E], color='#2a78d6', lw=1.6, alpha=.55, label='the model\'s eclipses')
            t, y, n = S.T, 100 * (1 - S.F), S.n; i = np.arange(len(t)) >= n; g = i & (y / S.E / 100 > 3.5) & (m < .985); x.plot(yr(t[g]), y[g], 'o', color='#eb6834', ms=7, label='ground telescopes')
            D = [e for e in E if (abs(t[:n] - e[0]) < .1).any() and e[1] > .003]; x.plot([yr(e[0]) for e in D], [max(0, y[:n][abs(t[:n] - e[0]) < .1].max()) for e in D], 'D', color='#0b0b0b', ms=6, label='TESS, at a foretold eclipse')
            b = np.unique(np.floor(t[:n] / 3) * 3 + 1.5); x.plot(yr(b), np.full(len(b), -1.), '|', color='#0b0b0b', ms=6, label='TESS watching'); x.set_xlim(2013.9, 2034.9); x.set_ylabel('light lost (%)'); x.set_title(f'{ti[k]}: {nm}', loc='left', fontsize=11); x.legend(frameon=False, fontsize=8, loc='upper right')
            x = a[r, 1]; D = sorted(D, key=lambda e: -e[1])[:4]
            for j, e in enumerate(sorted(D)):
                u = (abs(t[:n] - e[0]) < .5); x.plot((t[:n][u] - e[0]) * 24, 100 * S.F[:n][u] - 8 * j, '.', color='#0b0b0b', ms=4); o = np.argsort(t[:n][u]); x.plot((t[:n][u] - e[0])[o] * 24, 100 * m[:n][u][o] - 8 * j, color='#2a78d6', lw=1.6); x.text(-11.5, 100.6 - 8 * j, day(e[0])[:10], fontsize=8)
            x.set_title('TESS and the model (each 8% lower)', loc='left', fontsize=10); x.set_xlabel('hours')
            for x in a[r]: x.set_facecolor('#fcfcfb'); x.grid(color='#e1e0d9', lw=.6); [x.spines[z].set_visible(False) for z in ('top', 'right')]
        plt.tight_layout(); plt.savefig(H + 'seasons.png', dpi=90)
