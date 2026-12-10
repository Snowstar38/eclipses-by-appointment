"""R1179 (TIC 27540746, P 8.8799 d): do its two eclipses allow DR4's e sin w = -0.324?

DR4's SB1 gives e 0.333 +- 0.062, w 274.1 deg, so e sin w = -0.32 +- 0.06, while the secondary's
phase (0.4862) needs only e cos w = -0.021. The two eclipses last 3.29 and 3.19 h. Equal lengths
alone do not decide it: with e sin w = -0.32 the primary is crossed at 0.72 and the secondary at
1.40 times the circular speed, and a grazing primary with a near-central secondary can make the
lengths match. The speed decides it, so this fit puts a prior on it from the host.

QLP raw SAP flux, every sector to 98, quality 0, each event divided by a straight line through
its points more than 0.6 eclipse-lengths out, stacked and binned per cadence. Both stacks are
fitted together with gaia-geometry/eclipse_shape.py's limb-darkened two-sphere model as in
gaia-geometry/secondary_shape.py: shared k, b1, primary speed v1 and e sin w, with
b2 = b1 q, v2 = v1 / q, q = (1 + e sin w)/(1 - e sin w), the primary's depth scale D and the
companion's light L2 free. The prior: v1 = 2 pi a / (P R1) (1 + e sin w) / sqrt(1 - e^2), with
R1 1.166 Rsun and M1 1.12 Msun (host table, earthshine-pop-results-855.csv), M2 0.6 +- 0.3 Msun,
log-normal width 0.15 in v. Fitted twice: e sin w free, and fixed at DR4's -0.324.

usage: python3 r1179_shape.py [repo-root=.]   (NumPy, SciPy; QLP from the public bucket)
"""
import importlib.util, math, os, sys
import numpy as np
from scipy.optimize import least_squares

root = sys.argv[1] if len(sys.argv) > 1 else '.'
here = os.path.dirname(os.path.abspath(__file__))


def mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec)
    argv = sys.argv; sys.argv = [argv[0], root]; spec.loader.exec_module(m); sys.argv = argv
    return m


es = mod('es', os.path.join(here, '..', 'gaia-geometry', 'eclipse_shape.py'))
q = mod('q', os.path.join(here, '..', 'ffi-pixels', 'qlp_lc.py'))
TIC, P, PH2 = 27540746, 8.8799016, 0.48639
R1, M1, M2, ECOSW = 1.166, 1.12, 0.6, -0.021

T, F, C = [], [], []
for s, p in q.sectors(TIC):
    d = q.read(p, cols=('TIME', 'SAP_FLUX', 'QUALITY'))
    ok = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0)
    if ok.sum() < 100: continue
    t = d['TIME'][ok]; T.append(t); F.append(d['SAP_FLUX'][ok] / np.median(d['SAP_FLUX'][ok])); C.append(np.full(t.size, float(np.median(np.diff(t)))))
t, f, c = map(np.concatenate, (T, F, C))

# primary centre from a running-median-flattened fold
fl = f / np.array([np.median(f[np.abs(t - x) < 0.5]) for x in t])
nb = 600; idx = ((t / P) % 1 * nb).astype(int)
med = np.array([np.median(fl[idx == i]) if (idx == i).sum() > 2 else 1.0 for i in range(nb)])
tc1 = (np.argmin(med) + 0.5) / nb * P
W = 3.3 / 24


def stack(tc):
    dt = (t - tc + P / 2) % P - P / 2; cyc = np.round((t - tc) / P); keep = np.abs(dt) < 1.5 * W
    dt, ff, cc, cy = dt[keep], f[keep], c[keep], cyc[keep]
    ok = np.zeros(dt.size, bool); fn = ff.copy()
    for n in np.unique(cy):
        m = cy == n; o = m & (np.abs(dt) > 0.6 * W)
        if (o & (dt < 0)).sum() < 4 or (o & (dt > 0)).sum() < 4: continue
        pf = np.polyfit(dt[o], ff[o], 1); fn[m] = ff[m] / np.polyval(pf, dt[m]); ok[m] = True
    dt, ff, cc = dt[ok], fn[ok], cc[ok]
    Tb, Fb, Cb, Sb = [], [], [], []
    for cv in np.unique(np.round(cc, 4)):
        m = np.round(cc, 4) == cv; oot = m & (np.abs(dt) > 0.6 * W)
        if oot.sum() < 10: continue
        sc = 1.4826 * np.median(np.abs(ff[oot] - np.median(ff[oot]))); w = max(W / 50, cv / 3)
        ii = np.floor(dt[m] / w).astype(int)
        for i in np.unique(ii):
            j = ii == i
            if j.sum() < 2: continue
            Tb.append(dt[m][j].mean()); Fb.append(ff[m][j].mean()); Sb.append(sc / math.sqrt(j.sum())); Cb.append(math.sqrt(cv ** 2 + w ** 2))
    return np.array(Tb), np.array(Fb), np.array(Cb), np.array(Sb)


tp, fp, cp, sp = stack(tc1); ts, fs, cs, ss = stack(tc1 + PH2 * P)
u1, u2 = es.ld(6039)
a_rsun = ((M1 + M2) * (P / 365.25) ** 2) ** (1 / 3) * 215.03
vcirc = 2 * math.pi * a_rsun / (P * R1)


def occ(tt_, cad, k, b2, v2, L2, t0):
    tt = (tt_[:, None] + es.SUB[None, :] * cad[:, None]) - t0
    z = np.sqrt(b2 ** 2 + (v2 * tt) ** 2).ravel()
    return 1 - L2 * es.blocked(z / k, 1 / k, 0.45, 0.20).reshape(tt.shape).mean(1)


def res(p, fix=None, sc=(1.0, 1.0)):
    k, b1, lnv, D, t1, esw, L2, t2 = p
    if fix is not None: esw = fix
    qq = (1 + esw) / (1 - esw); e = math.hypot(esw, ECOSW)
    m1 = es.model([k, b1, lnv, D, t1], tp, cp, u1, u2)
    m2 = occ(ts, cs, k, b1 * qq, math.exp(lnv) / qq, L2, t2)
    lv0 = math.log(vcirc * (1 + esw) / math.sqrt(1 - e * e))
    return np.concatenate([(fp - m1) / (sp * sc[0]), (fs - m2) / (ss * sc[1]), [(lnv - lv0) / 0.15]])


lo = [0.05, 0, math.log(vcirc) - 2, 0.01, -0.05, -0.6, 1e-4, -0.05]
hi = [2.0, 3.0, math.log(vcirc) + 2, 1.0, 0.05, 0.6, 0.9, 0.05]
out = {}
for lab, fix in (('free', None), ('DR4', -0.324)):
    best = None
    for esw0 in ((-0.324,) if fix is not None else (-0.3, -0.03, 0.1)):
        for kk in (0.25, 0.45, 0.7):
            for bb in (0.2, 0.6, 0.9, 1.1, 1.6):
                x0 = [kk, bb, math.log(vcirc * (1 + esw0)), 0.4, 0, esw0, 0.03, 0]
                x0 = [min(max(v, l + 1e-6), h - 1e-6) for v, l, h in zip(x0, lo, hi)]
                r = least_squares(lambda p: res(p, fix), x0, bounds=(lo, hi), max_nfev=400)
                if best is None or r.cost < best.cost: best = r
    out[lab] = best
r0 = res(out['free'].x); n1 = tp.size
sc = (max(1, math.sqrt(np.mean(r0[:n1] ** 2))), max(1, math.sqrt(np.mean(r0[n1:-1] ** 2))))
print(f'stacks: {tp.size} + {ts.size} bins; error scales {sc[0]:.2f}, {sc[1]:.2f}; circular v = {vcirc:.2f} R1/d')
chi = {}
for lab, fix in (('free', None), ('DR4', -0.324)):
    r = least_squares(lambda p: res(p, fix, sc), out[lab].x, bounds=(lo, hi), max_nfev=400)
    chi[lab] = 2 * r.cost; x = r.x; esw = x[5] if fix is None else fix
    err = ''
    if fix is None:
        cov = np.linalg.inv(r.jac.T @ r.jac); err = f' +- {math.sqrt(cov[5, 5]):.3f}'
    qq = (1 + esw) / (1 - esw)
    print(f'{lab:4s}: e sin w {esw:+.3f}{err}, k {x[0]:.3f}, b1 {x[1]:.3f}, b2 {x[1] * qq:.3f}, v1/v_circ {math.exp(x[2]) / vcirc:.2f}, '
          f'D {x[3]:.3f}, L2 {x[6]:.4f}, chi2 {chi[lab]:.1f}')
print(f'delta chi2 (DR4 - free) = {chi["DR4"] - chi["free"]:.1f}')
