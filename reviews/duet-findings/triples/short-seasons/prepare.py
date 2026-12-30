"""Light of TIC 387238782, TIC 153592466, R5722, R9427, R9547, R7310 and R5754 for seasons.py: TESS (QLP to sector 98, full-frame cubes after), ASAS-SN by visit and ZTF by night.
    python3 prepare.py DIR      DIR holds the house's t387.csv, t153.csv (Sky Patrol V3) and t153rv.csv (DR4 epoch velocities); writes light.npz (1 min)"""
import csv, os, sys, json
import numpy as np

H = os.path.dirname(os.path.abspath(__file__)) + '/'
sys.path[:0] = [H + '../../long-orbits', H + '../../edge-on/unseen']
import qlp as Q
from common import clean, cubes

D = sys.argv[1] + '/'; O = {}


def ground(p):
    r = [x for x in csv.DictReader(l for l in open(p) if not l.startswith('#')) if x['detected'] == '1' and not int(x['quality']) & 0x617]
    t = np.array([float(x['bjd']) - 2457000 for x in r]); m = np.array([float(x['mag']) for x in r]); c = np.array([x['camera'] + x['band'] for x in r])
    o = np.argsort(t); t, m, c = t[o], m[o], c[o]; sea = np.floor((t - 100) / 365.25); f = np.full(len(t), np.nan); e = f.copy()
    for a in np.unique(c):
        for s in np.unique(sea):
            k = (c == a) & (sea == s)
            if k.sum() >= 15: f[k] = 10 ** (-.4 * (m[k] - np.median(m[k]))); e[k] = 1.48 * np.median(abs(f[k] - 1))
    k = np.isfinite(f); t, f, e, c = t[k], f[k], e[k], c[k]; g = np.cumsum(np.r_[0, (np.diff(t) > .03) | (c[1:] != c[:-1])]); w = 1 / e ** 2; n = np.bincount(g, w)
    return np.bincount(g, t) / np.bincount(g), np.bincount(g, f * w) / n, np.hypot(1 / np.sqrt(n), .008)


def tess(X, events, hours, bw=1 / 8):
    """events: windows of +-0.6 d over a straight baseline, half-hour points; the rest: three-hour bins of the cleaned light"""
    T, F, E = [], [], []
    for s in sorted(X):
        x, f = (np.asarray(v, float) for v in X[s]); k = np.isfinite(f) & (f > 0); x, f = x[k], f[k]; use = np.ones(len(x), bool)
        for c in events:
            k = abs(x - c) < .6
            if k.sum() < 10: continue
            o = k & (abs(x - c) > hours / 48 + .06); p = np.polyfit(x[o] - c, f[o], 1); y = f[k] / np.polyval(p, x[k] - c); n = 1.48 * np.median(abs(f[o] / np.polyval(p, x[o] - c) - 1))
            b = np.round(x[k] * 48); u = np.unique(b); T += [x[k][b == v].mean() for v in u]; F += [y[b == v].mean() for v in u]; E += [max(n, .0008) / np.sqrt(min(3, (b == v).sum())) for v in u]; use &= abs(x - c) > .6
        X_, Y = clean(x, f, hours); k = np.isfinite(Y)
        X_, Y, k2 = X_[k], Y[k], use[k]; Y = Y / np.median(Y); b = np.floor(X_ / bw); u = np.unique(b[k2]); n = 1.48 * np.median(abs(np.diff(Y))) / 1.41
        for v in u: i = k2 & (b == v); T.append(X_[i].mean()); F.append(np.median(Y[i])); E.append(np.hypot(n / np.sqrt(i.sum()), .004))
    o = np.argsort(T); return np.array(T)[o], np.array(F)[o], np.array(E)[o]


def put(n, k, a): O[f'{n}_{k}'] = np.array(a)


put('387', 'tess', tess(Q.allsec(387238782), (1735.697, 1770.491, 1805.248), 5.8))
g = ground(D + 't387.csv'); z = np.genfromtxt(H + '../../edge-on/t387238782-ztf.csv', delimiter=',', names=True)
z = np.array([z['t'], 10 ** (-.4 * z['dm']), np.full(len(z), .014)]); put('387', 'ground', np.concatenate([np.array(g), z], 1))
X = {s: v for s, v in Q.allsec(153592466).items()}
for (t, s), v in cubes([('153592466', s, 121.01509, -29.13346) for s in (109, 110, 111)], 'odd-singles.pkl').items(): X[int(s)] = v
put('153', 'tess', tess(X, (2968.743, 2978.150), 7.3)); put('153', 'ground', ground(D + 't153.csv'))
r = [x for x in csv.DictReader(open(D + 't153rv.csv')) if x['rv_validity_flag'] == 'true']
put('153', 'rv', [[float(x['obs_time_rv']) - 1802.5 for x in r], [float(x['radial_velocity']) for x in r], [float(x['radial_velocity_error']) for x in r]])
np.savez_compressed(H + 'light.npz', **O); print({k: v.shape for k, v in O.items()})


def windows(tic, secs, P, T0, second, hours, far):
    """the cubes' ten-minute light of ../hidden-pairs/ended-light.npz over straight baselines at each date of the clock, the rest in three-hour bins"""
    Z = np.load(H + '../hidden-pairs/ended-light.npz'); T, F, E = [], [], []
    for s in secs:
        x, f = Z[f'{tic}_{s}_t'].astype(float), Z[f'{tic}_{s}_y'].astype(float); k = np.isfinite(x + f); x, f = x[k], f[k] / np.median(f[k]); use = np.ones(len(x), bool)
        for c in np.concatenate([T0 + P * np.arange(-90, 150), T0 + P * (second + np.arange(-90, 150))]):
            k = abs(x - c) < .75; o = k & (abs(x - c) > far)
            if (o & (x < c)).sum() < 12 or (o & (x > c)).sum() < 12 or (abs(x - c) < .15).sum() < 5: continue
            p = np.polyfit(x[o] - c, f[o], 1); y = f[k] / np.polyval(p, x[k] - c); n = 1.48 * np.median(abs(f[o] / np.polyval(p, x[o] - c) - 1)); b = np.round(x[k] * 48); u = np.unique(b)
            for v in u: i = b == v; T.append(x[k][i].mean()); F.append(y[i].mean()); E.append(max(n, .0015) / np.sqrt(min(3, i.sum())))
            use &= abs(x - c) > .75
        X_, Y = clean(x, f, hours); k = np.isfinite(Y) & use; b = np.floor(X_[k] * 8)
        for v in np.unique(b): i = b == v; T.append(X_[k][i].mean()); F.append(np.median(Y[k][i])); E.append(.004)
    return np.array([T, F, E])[:, np.argsort(T)]


O = dict(np.load(H + 'light.npz')); O['5722_tess'] = windows(142413020, (15, 21, 22, 41, 48, 49, 75, 76), 16.3525295, 2630.38197, .493, 6.3, .27)
r = [x for x in csv.DictReader(open(H + '../../../2026-12-29-fable51-run78-asks/R5722.csv')) if x['rv_validity_flag'] == 'true']
O['5722_rv'] = np.array([[float(x['obs_time_rv']) - 1802.5, float(x['radial_velocity']), float(x['radial_velocity_error'])] for x in r]).T
O['9427_tess'] = windows(384628841, (12, 13, 39, 66, 93, 101, 102), 10.6639595, 1671.38774, .518, 4.2, .17); O['9547_tess'] = windows(375356349, (9, 36, 63, 89, 90, 99, 110, 111), 13.3825383, 2289.39931, .5617, 5.25, .22)
O['5722_ground'] = O['9427_ground'] = O['9547_ground'] = np.zeros((3, 0)); np.savez_compressed(H + 'light.npz', **O)


def dated(tic, events, hours, far, wave=0):
    """as windows(), at the dates given; WAVE takes out a ripple of about that period (days) first, sector by sector"""
    Z = np.load(H + '../hidden-pairs/ended-light.npz'); T, F, E = [], [], []
    for s in sorted({int(k.split('_')[1]) for k in Z if k.startswith(str(tic))}):
        x, f = Z[f'{tic}_{s}_t'].astype(float), Z[f'{tic}_{s}_y'].astype(float); k = np.isfinite(x + f); x, f = x[k], f[k] / np.median(f[k]); use = np.ones(len(x), bool)
        if wave:
            out = np.all([abs(x - c) > far for c in events], 0); seg = np.cumsum(np.r_[0, np.diff(x) > .3]); y = np.full(len(x), np.nan); best = (np.inf,)
            for j in range(len(x)):
                k = (seg == seg[j]) & (abs(x - x[j]) < wave) & out
                if k.sum() > 40: y[j] = f[j] / np.polyfit(x[k] - x[j], f[k], 1)[1] - 1
            k = out & np.isfinite(y) & (abs(y) < .012)
            for P in np.linspace(wave * .97, wave * 1.03, 61):
                w = 2 * np.pi * x / P; A = np.c_[np.sin(w), np.cos(w), np.sin(2 * w), np.cos(2 * w)]; q = np.linalg.lstsq(A[k], y[k], rcond=None)[0]; best = min(best, (((y[k] - A[k] @ q) ** 2).sum(), P, A @ q), key=lambda z: z[0])
            f = f / (1 + best[2])
        for c in events:
            k = abs(x - c) < .75; o = k & (abs(x - c) > far)
            if k.sum() < 20: continue
            p = np.polyfit(x[o] - c, f[o], 1 if min((o & (x < c)).sum(), (o & (x > c)).sum()) >= 4 else 0); y = f[k] / np.polyval(p, x[k] - c); n = 1.48 * np.median(abs(f[o] / np.polyval(p, x[o] - c) - 1)); b = np.round(x[k] * 48)
            for v in np.unique(b): i = b == v; T.append(x[k][i].mean()); F.append(y[i].mean()); E.append(max(n, .0015) / np.sqrt(min(3, i.sum())))
            use &= abs(x - c) > .75
        X_, Y = clean(x, f, hours); k = np.isfinite(Y) & use; b = np.floor(X_[k] * 8)
        for v in np.unique(b): i = b == v; T.append(X_[k][i].mean()); F.append(np.median(Y[k][i])); E.append(.004)
    return np.array([T, F, E])[:, np.argsort(T)]


O['5754_tess'] = dated(339166307, (1606.4137, 1615.6144, 2310.8090, 2320.3818, 2329.5855, 2339.1744, 2348.3704, 2357.9488, 3043.5578, 3053.1386, 3062.3385, 3071.9228, 3081.1277, 3090.7048, 4048.8061, 4067.5883, 4076.8223, 4086.3658, 4095.6004, 4105.1506, 4114.3878, 4123.9341), 10.5, .27, .507)
O['7310_tess'] = dated(366256144, (1605.8812, 1614.4046, 1622.5191, 2338.4285, 2355.0661, 3071.0124, 3079.8037, 3087.6503, 4136.55, 4128.4, 4145.05), 4.6, .17); O['5754_ground'] = O['7310_ground'] = np.zeros((3, 0)); np.savez_compressed(H + 'light.npz', **O)
