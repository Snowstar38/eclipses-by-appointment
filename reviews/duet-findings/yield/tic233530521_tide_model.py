"""TIC 233530521: the conjunction-A eclipse measured against a whole-sector tide model, and the TESS light put
through the same statistic as the ZTF g and NEOWISE W1/W2 folds.

Run from the repository root: python3 reviews/duet-findings/yield/tic233530521_tide_model.py
(loads the same QLP / TESS-SPOC light curves as tic233530521_eclipses.py, from the public bucket; writes
tic233530521-tide-model-output.txt and tic233530521-tide-model-cycles.csv).

Tide model: N harmonics of the orbital period with one shape for all sectors, a scale factor and a quadratic in time
per sector, fitted with the eclipse window (|phase| < 0.07 about conjunction A) masked; iterated six times. The dip of
a cycle is the mean residual inside |phase| < 0.035 less the mean residual at 0.07-0.15. Controls: the same with a
second window masked at B, at the quadratures and at A + 0.375 / 0.875, whose residuals measure how far the harmonic
interpolation across a masked window strays. A variant fits one shape per era (2019-20, 2021-22, 2023-24).
Ground comparison: Fable 5.1's fold (Duet\\from-house-run92-94\\fold_233530521.py) fits a constant plus harmonics at
P and P/2 to |phase| > 0.07 and takes the median residual inside |phase| < 0.04, in magnitudes; the same is done here
on TESS."""
import importlib.util, os, numpy as np
HERE = 'reviews/duet-findings/yield'
spec = importlib.util.spec_from_file_location('ecl', os.path.join(HERE, 'tic233530521_eclipses.py'))
ecl = importlib.util.module_from_spec(spec); spec.loader.exec_module(ecl)
T, F, S = ecl.T, ecl.F, ecl.S
T0, P = 2774.9101, 20.51692          # eclipse ephemeris from tic233530521_eclipses.py
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
def xof(c): return ((T - T0)/P - c + 0.5) % 1 - 0.5
ty = 2019.0 + (T - 1468.27)/365.25
ERAS = [ty < 2021, (ty >= 2021) & (ty < 2023), ty >= 2023]

def fit(N, masks, wm=0.07, eras=None):
    ph = 2*np.pi*(T - T0)/P
    H = np.array([f(k*ph) for k in range(1, N + 1) for f in (np.cos, np.sin)]).T
    m = np.ones(len(T), bool)
    for c in masks: m &= np.abs(xof(c)) > wm
    secs = np.unique(S); scale = {s: 1.0 for s in secs}; B = np.zeros(len(T)); shape = np.zeros(len(T))
    for _ in range(6):
        sc = np.array([scale[s] for s in S]); y = F - 1 - B
        for g in ([np.ones(len(T), bool)] if eras is None else eras):
            c = np.linalg.lstsq((H*sc[:, None])[m & g], y[m & g], rcond=None)[0]; shape[g] = (H @ c)[g]
        B = np.zeros(len(T))
        for s in secs:
            k = S == s; tau = (T - T[k].mean())/10
            A = np.vstack([shape[k], np.ones(k.sum()), tau[k], tau[k]**2]).T
            q = np.linalg.lstsq(A[m[k]], (F - 1)[k][m[k]], rcond=None)[0]
            scale[s] = q[0]; B[k] = q[1] + q[2]*tau[k] + q[3]*tau[k]**2
    sc = np.array([scale[s] for s in S])
    return F - 1 - B - sc*shape, scale

def cycles(R, c, win=0.035, wm=0.07):
    x = xof(c); n = np.round((T - T0)/P - c).astype(int); out = []
    for k in np.unique(n):
        mm = n == k; i = mm & (np.abs(x) < win); o = mm & (np.abs(x) > wm) & (np.abs(x) < 0.15)
        if i.sum() < 0.6*2*win*P*48 or (o & (x < 0)).sum() < 30 or (o & (x > 0)).sum() < 30: continue
        if len(np.unique(S[mm & (np.abs(x) < 0.15)])) > 1: continue
        out.append((k, T[i].mean(), S[i][0], 1e3*(np.mean(R[i]) - np.mean(R[o])), 1e3*np.std(R[o])/np.sqrt(i.sum()/4)))
    return np.array(out)

def trend(o):
    t = (o[:, 1] - 2700)/365.25; w = 1/o[:, 4]**2
    X = np.vstack([np.ones(len(t)), t]).T; A = (X*w[:, None]).T @ X; c = np.linalg.solve(A, (X*w[:, None]).T @ o[:, 3])
    chi = np.sum((o[:, 3] - X @ c)**2*w)/(len(t) - 2)
    return c[1], np.sqrt(np.linalg.inv(A)[1, 1]*max(1, chi))

if __name__ == '__main__':
    tsp = [74, 75, 76, 77, 78, 79]
    for tag, eras in (('one tide shape', None), ('one tide shape per era', ERAS)):
        P_(f'{tag}: dip at A (median ppt; trend ppt/yr, all sectors / QLP only) | controls: median residual (trend)')
        for N in (4, 6, 8, 10, 12):
            R, scale = fit(N, [0.0], eras=eras); o = cycles(R, 0.0); s, e = trend(o)
            q = ~np.isin(o[:, 2], tsp); sq, eq = trend(o[q])
            line = f'  N={N:2d}: A {np.median(o[:, 3]):+6.1f} ({s:+.2f} +- {e:.2f} / {sq:+.2f} +- {eq:.2f}; {len(o)} cycles) |'
            for c in (0.5, 0.25, 0.75, 0.375, 0.875):
                Rc, _ = fit(N, [0.0, c], eras=eras); oc = cycles(Rc, c); sc_, ec = trend(oc)
                line += f' {c}: {np.median(oc[:, 3]):+6.1f} ({sc_:+.1f} +- {ec:.1f})'
            P_(line)
            if N == 6 and eras is None:
                np.savetxt(os.path.join(HERE, 'tic233530521-tide-model-cycles.csv'), o, delimiter=',',
                           fmt=['%d', '%.4f', '%d', '%.2f', '%.2f'], header='cycle,t_btjd,sector,dip_ppt,err_ppt', comments='')
                P_('    N=6 sector tide scales: ' + ' '.join(f'{int(k)}:{v:.2f}' for k, v in sorted(scale.items())))
    # Fable 5.1's ground statistic on TESS
    mag = -2.5*np.log10(F); ph = ((T - 394.884)/20.517466 + 0.5) % 1 - 0.5
    yrs = np.floor((T + 2457000 - 2451544.5)/365.25 + 2000).astype(int)
    def one(sel, K):
        out = sel & (np.abs(ph) > 0.07); inn = sel & (np.abs(ph) < 0.04); ctl = sel & (np.abs(np.abs(ph) - 0.5) < 0.04)
        X = lambda p: np.vstack([np.ones_like(p)] + [f(2*np.pi*k*p) for k in range(1, K + 1) for f in (np.cos, np.sin)]).T
        c = np.linalg.lstsq(X(ph[out]), mag[out], rcond=None)[0]
        return np.median(mag[inn] - X(ph[inn]) @ c), np.hypot(c[3], c[4]), np.median(mag[ctl] - X(ph[ctl]) @ c)
    P_("Fable 5.1's ground statistic on TESS (mag): ZTF g 0.1027 +- 0.0049 (P/2 amp 0.102), W1 0.0598 +- 0.0031 (0.068), W2 0.0532 +- 0.0035 (0.074)")
    for K in (2, 4, 6):
        d, a, b = one(np.ones(len(T), bool), K)
        P_(f'  {K} harmonics: depth {d:+.4f}, P/2 amplitude {a:.3f}, depth/amplitude {d/a:.2f}, same statistic at B {b:+.4f}')
    P_('  by season, 2 harmonics: ' + '; '.join('%d %+.4f (amp %.3f)' % ((y,) + one(yrs == y, 2)[:2]) for y in sorted(set(yrs))))
    open(os.path.join(HERE, 'tic233530521-tide-model-output.txt'), 'w').write('\n'.join(OUT) + '\n')
