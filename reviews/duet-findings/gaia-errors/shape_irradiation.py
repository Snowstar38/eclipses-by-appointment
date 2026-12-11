"""Why four circular partial eclipsers fit two spheres only with e sin w of +0.15 (dr4_esinw_shape.py's mismatches,
R1104, R1215, R1221 and R1282): a Roche model with the companion lit by its host.

dr4_esinw_shape.py fits each row's primary and secondary stacks (QLP SAP flux, every window divided by a line through
its points more than 0.6 eclipse lengths out) with two limb-darkened spheres. On the 17 orbits that must be circular,
the four whose fits miss most (dchi2 at e sin w = 0 of 25-54 with no speed prior) have the four largest host radii
(1.69-2.09 Rsun); with a parabola per window, no speed prior and the occulted star's limb darkening free together
(EBA_ALL=1, dr4-esinw-shape-all.csv), R1282 and R1104 fit at zero and R1215 and R1221 still ask for e sin w = +0.165.

Here the same stacks are fitted with ellc (Maxted 2016): Roche-shaped stars, the host's gravity darkening (exponent
0.32 below 6,300 K, 1 above, as in double_wave_roche.py), quadratic limb darkening (eclipse_shape.ld for the host,
0.45/0.20 for the companion), q = M2/M1 from DR4's mass function, exposure time per cadence, and the model put
through the data's own line division. Free: R1/a, R2/R1, i, the surface-brightness ratio, third light and the
centres of the two stacks; and in turn
  circ       e = 0, no irradiation;
  circ+heat  e = 0, the companion's facing side lit by the host (ellc heat_2, its albedo-like coefficient free 0-5);
  ecc        e sin w free (e cos w = 0), no irradiation.
Printed per row: chi2 of each (errors scaled so the ecc fit has reduced chi2 1 per stack), the fitted e sin w and
heat_2. If circ+heat matches ecc, the e sin w the spheres ask for is the companion's lit face.
Fits: circ from four starts, circ+heat from circ's best, ecc from both at e sin w of +-0.03 and +-0.1, then circ and circ+heat again from all three bests (the nested fits are local, so each is started from the others'). Controls: four partial rows that fit at zero (R1175, R1339, R1261, R1609).
Run from the repository root (NumPy, SciPy, ellc (needs gfortran); QLP from the public bucket):
python3 reviews/duet-findings/gaia-errors/shape_irradiation.py [ids] -> shape-irradiation-output.txt (the file holds the
eight rows run one per process and joined in this order; ellc's limiting-radius messages left out)"""
import os, sys, math, importlib.util, numpy as np
from scipy.optimize import least_squares
import ellc
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.abspath(os.path.join(here, '..', '..', '..'))
spec = importlib.util.spec_from_file_location('ds', os.path.join(here, 'dr4_esinw_shape.py')); ds = importlib.util.module_from_spec(spec)
argv = sys.argv; sys.argv = ['x', root]; spec.loader.exec_module(ds); sys.argv = argv
IDS = (sys.argv[1].split(',') if len(sys.argv) > 1 else ['R1104', 'R1215', 'R1221', 'R1282', 'R1175', 'R1339', 'R1261', 'R1609'])
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
S = {s['id']: s for s in ds.sample()}


def stacks(s):
    t, f, c = ds.lightcurve(s['tic']); P = s['P']
    fl = f / np.array([np.median(f[np.abs(t - x) < max(0.5, 2 * s['W1'])]) for x in t]) if t.size < 60000 else f
    nb = int(min(2000, max(300, 4 * P / s['W1']))); idx = ((t / P) % 1 * nb).astype(int)
    med = np.array([np.median(fl[idx == i]) if (idx == i).sum() > 2 else 1.0 for i in range(nb)])
    tc1 = (np.argmin(med) + 0.5) / nb * P
    return ds.stack(t, f, c, tc1, P, s['W1']), ds.stack(t, f, c, tc1 + s['ph2'] * P, P, s['W2'])


def lc_window(tt, cad, W, phase0, P, pars, s, u1, u2, gd1, mode):
    r1, k, inc, sb, l3, dt0, heat, esw = pars
    out = np.empty_like(tt)
    for cv in np.unique(np.round(cad, 5)):
        m = np.round(cad, 5) == cv
        tg = phase0 * P + tt[m] + dt0
        fs = math.sqrt(abs(esw)) * np.sign(esw) if mode == 'ecc' else 0.0
        try:
            fl = ellc.lc(tg, radius_1=r1, radius_2=r1 * k, sbratio=sb, incl=inc, light_3=l3, t_zero=0.0, period=P,
                         q=s['q'], f_c=0.0, f_s=fs, ldc_1=[u1, u2], ldc_2=[0.45, 0.20], ld_1='quad', ld_2='quad',
                         gdc_1=gd1, heat_2=(heat if mode == 'heat' else None), shape_1='roche', shape_2='roche',
                         t_exp=float(cv), n_int=min(7, max(1, int(round(cv / 0.0021)))), grid_1='sparse', grid_2='sparse')
        except Exception:
            fl = np.full(m.sum(), np.nan)
        out[m] = fl
    o = np.abs(tt) > 0.6 * W
    if o.sum() >= 3 and np.all(np.isfinite(out)):
        out = out / np.polyval(np.polyfit(tt[o], out[o], 1), tt)
    return out


def fit(s, st, mode, starts=None):
    (tp, fp, cp, sp), (ts, fs_, cs, ss) = st
    u1, u2 = ds.es.ld(s['teff']); gd1 = 0.32 if s['teff'] < 6300 else 1.0
    W1, W2 = s['W1'], s['W2']
    def res(p):
        r1, k, inc, sb, l3, d1, d2, heat, esw = p
        m1 = lc_window(tp, cp, W1, 0.0, s['P'], (r1, k, inc, sb, l3, d1, heat, esw), s, u1, u2, gd1, mode)
        ph2 = 0.5 + (0.0 if mode != 'ecc' else 0.0)
        m2 = lc_window(ts, cs, W2, ph2, s['P'], (r1, k, inc, sb, l3, d2, heat, esw), s, u1, u2, gd1, mode)
        r = np.concatenate([(fp - m1) / sp, (fs_ - m2) / ss])
        return np.where(np.isfinite(r), r, 1e3)
    a = ((s['M1'] + s['M2']) * (s['P'] / 365.25) ** 2) ** (1 / 3) * 215.03; r10 = s['R1'] / a
    k0 = math.sqrt(max(s['d1'], 1e-3))
    lo = [0.02, 0.05, 60, 0.0, 0.0, -0.3 * W1, -0.3 * W2, 0.0, -0.4]
    hi = [0.4, 2.0, 90, 5.0, 0.95, 0.3 * W1, 0.3 * W2, 5.0 if mode == 'heat' else 1e-6, 0.4 if mode == 'ecc' else 1e-6]
    best = None
    if starts is None:
        starts = [[r1, kk, inc, 0.3, 0.2, 0, 0, 0.0, 0.0] for kk in (0.8 * k0, 1.3 * k0) for inc in (82, 86) for r1 in (r10,)]
    for x0 in starts:
                x0 = list(x0); x0[7] = (x0[7] if x0[7] > 0.01 else 0.5) if mode == 'heat' else 0.0
                if mode != 'ecc': x0[8] = 0.0
                x0 = [min(max(v, l + 1e-7), h - 1e-7) for v, l, h in zip(x0, lo, hi)]
                try:
                    r = least_squares(res, x0, bounds=(lo, hi), max_nfev=120, x_scale='jac')
                except Exception:
                    continue
                if best is None or r.cost < best.cost: best = r
    rr = res(best.x); n1 = tp.size
    return best.x, np.sum(rr[:n1] ** 2), np.sum(rr[n1:] ** 2), n1, rr.size - n1


for rid in IDS:
    s = dict(S[rid]); s['q'] = s['M2'] / s['M1']
    st = stacks(s)
    res = {'circ': fit(s, st, 'circ')}
    res['heat'] = fit(s, st, 'heat', [res['circ'][0]])
    st_e = [[*b[:8], e0] for b in (res['circ'][0], res['heat'][0]) for e0 in (-0.1, -0.03, 0.03, 0.1)]
    res['ecc'] = fit(s, st, 'ecc', st_e)
    res['circ'] = fit(s, st, 'circ', [res['circ'][0], res['heat'][0], res['ecc'][0]])
    res['heat'] = fit(s, st, 'heat', [res['heat'][0], res['circ'][0], res['ecc'][0]])
    x, c1, c2, n1, n2 = res['ecc']; sc1, sc2 = max(1, c1 / n1), max(1, c2 / n2)
    chi = {m: res[m][1] / sc1 + res[m][2] / sc2 for m in res}
    P_(f"{rid} P {s['P']:.4f} d, R1 {s['R1']:.2f} Rsun, Teff {s['teff']:.0f} K, q {s['q']:.2f}; {n1} + {n2} bins, error scales {math.sqrt(sc1):.2f}, {math.sqrt(sc2):.2f}")
    for m, lab in (('ecc', 'e sin w free'), ('circ', 'circular'), ('heat', 'circular + lit companion')):
        p = res[m][0]
        P_(f"   {lab:26s} chi2 {chi[m]:7.1f} (dchi2 vs ecc {chi[m] - chi['ecc']:+6.1f}); R1/a {p[0]:.4f}, k {p[1]:.3f}, i {p[2]:.2f}, sb {p[3]:.3f}, l3 {p[4]:.3f}"
           + (f", e sin w {p[8]:+.3f}" if m == 'ecc' else '') + (f", heat_2 {p[7]:.2f}" if m == 'heat' else ''))
open(os.path.join(here, 'shape-irradiation-output.txt'), 'w').write('\n'.join(OUT) + '\n')
