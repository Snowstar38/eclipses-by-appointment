"""e sin(omega) from the eclipses alone, against Gaia's.

For the kind-0 systems of eclipse-shape.csv whose review keeps secondary windows
(secondary-windows.csv) and calls the secondary secure (secondary-phases.json), the primary
and secondary stacks are fitted together. Both eclipses share k = R2/R1; the secondary's
impact parameter and speed follow from the primary's through e sin w:

    b2 = b1 (1 + e sin w) / (1 - e sin w),   v2 = v1 (1 - e sin w) / (1 + e sin w)

so the ratio of the two eclipses' durations and shapes measures e sin w with no host star
assumed (speed free, no prior). The secondary is an occultation of the companion
(radius k, limb darkening u1 = 0.45, u2 = 0.20) by the primary and removes the companion's
share of the light, L2, a free parameter; the primary keeps D from eclipse_shape.py's model
(D + L2 <= 1 is not imposed). Each window is divided by a straight line through its
out-of-eclipse points; the secondary's centre is found from the stack first. Errors are
from the Jacobian, scaled by the reduced chi^2 when it exceeds 1.

usage: python3 secondary_shape.py [repo-root=.]   (SciPy; imports eclipse_shape.py)
writes secondary-shape.csv and prints the comparison (secondary-shape-output.txt)
"""
import csv, glob, importlib.util, json, math, os, sys
import numpy as np
from scipy.optimize import least_squares

root = sys.argv[1] if len(sys.argv) > 1 else '.'
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('es', os.path.join(here, 'eclipse_shape.py'))
es = importlib.util.module_from_spec(spec); sys.argv = [sys.argv[0], root]; spec.loader.exec_module(es)

def load_secondary(dirn, width):
    rows = list(csv.DictReader(open(os.path.join(dirn, 'secondary-windows.csv'))))
    x = np.array([float(r['days_from_search_phase']) for r in rows]); f = np.array([float(r['normalized_raw_sap']) for r in rows])
    key = np.array([f"{float(r['sector']):.0f}-{float(r['orbital_cycle']):.0f}" for r in rows])
    ok = np.isfinite(f) & np.isfinite(x); x, f, key = x[ok], f[ok], key[ok]
    # centre from the stack: lowest running median over a width-wide box
    grid = np.linspace(x.min() + width / 2, x.max() - width / 2, 400)
    med = np.array([np.median(f[np.abs(x - g) < width / 4]) if (np.abs(x - g) < width / 4).sum() > 5 else 9 for g in grid])
    xc = grid[np.argmin(med)]
    T, F, S, C = [], [], [], []
    for k in np.unique(key):
        m = key == k; dt = x[m] - xc; y = f[m]
        oot = np.abs(dt) > 0.8 * width
        if oot.sum() < 8 or (dt[oot] < 0).sum() < 3 or (dt[oot] > 0).sum() < 3 or (np.abs(dt) < 0.4 * width).sum() < 2:
            continue
        keep = np.abs(dt) < 3 * width
        p = np.polyfit(dt[oot], y[oot], 1); yn = y / np.polyval(p, dt)
        sc = 1.4826 * np.median(np.abs(yn[oot] - np.median(yn[oot])))
        cad = float(np.median(np.diff(np.sort(x[m]))))
        T.append(dt[keep]); F.append(yn[keep]); S.append(np.full(keep.sum(), max(sc, 1e-5))); C.append(np.full(keep.sum(), cad))
    if not T:
        return None
    t, fl, s, c = map(np.concatenate, (T, F, S, C))
    # same binning as the primary stack
    Tb, Fb, Cb, Sb = [], [], [], []
    for cv in np.unique(np.round(c, 4)):
        m = np.round(c, 4) == cv; w = max(width / 40, cv / 3); idx = np.floor(t[m] / w).astype(int); wt = 1 / s[m] ** 2
        for i in np.unique(idx):
            j = idx == i; W = wt[j].sum()
            Tb.append((t[m][j] * wt[j]).sum() / W); Fb.append((fl[m][j] * wt[j]).sum() / W); Sb.append(1 / math.sqrt(W)); Cb.append(math.sqrt(cv ** 2 + w ** 2))
    return np.array(Tb), np.array(Fb), np.array(Cb), np.array(Sb), len(T)

def occ_model(t, cad, k, b2, v2, L2, t0):
    tt = (t[:, None] + es.SUB[None, :] * cad[:, None]) - t0
    z = np.sqrt(b2 ** 2 + (v2 * tt) ** 2).ravel()
    # star 2 (radius k) behind star 1 (radius 1): in units of R2, occulter radius 1/k at z/k
    return 1 - L2 * es.blocked(z / k, 1 / k, 0.45, 0.20).reshape(tt.shape).mean(1)

def main():
    shape = {r['tic']: r for r in csv.DictReader(open(os.path.join(here, 'eclipse-shape.csv')))}
    phases = {}
    for f in glob.glob(os.path.join(root, 'reviews/**/secondary-phases.json'), recursive=True):
        for tic, v in json.load(open(f)).items():
            phases[tic] = v
    out = []
    for tic, r in shape.items():
        d = os.path.join(root, r['source'])
        sp = phases.get(tic)
        if not (sp and sp.get('secure_secondary') and os.path.exists(os.path.join(d, 'secondary-windows.csv'))):
            continue
        Lp = es.load(d); Ls = load_secondary(d, float(sp['width_days']))
        if Lp is None or Ls is None:
            continue
        tp, fp, cp, spn, dur, nwp = Lp; ts, fs, cs, ssn, nws = Ls
        u1, u2 = es.ld(float(r['teff']))
        k0, b0, v0, D0 = float(r['k_free']), float(r['b_free']), float(r['v_free_over_host']), float(r['D_free'])
        P = float(r['P']); e = float(r['e']); esw_g = float(r['esinw'])
        a_ = (float(r['m1']) + float(r['m2'])) ** (1 / 3) * (P / 365.25) ** (2 / 3) * 215.03
        vh = 2 * math.pi / P * a_ / float(r['r1']) * (1 + esw_g) / math.sqrt(max(1 - e * e, 1e-6))
        lnv0 = math.log(v0 * vh)
        dep2 = float(sp['depth_ppt']) / 1000

        def res(p, scale=(1.0, 1.0)):
            k, b1, lnv, D, t0p, esw, L2, t0s = p
            q = (1 + esw) / (1 - esw)
            m1 = es.model([k, b1, lnv, D, t0p], tp, cp, u1, u2)
            m2 = occ_model(ts, cs, k, b1 * q, math.exp(lnv) / q, L2, t0s)
            return np.concatenate([(fp - m1) / (spn * scale[0]), (fs - m2) / (ssn * scale[1])])
        best = None
        for esw0 in (esw_g, 0.0, -0.1, 0.1):
            for kk in (k0, max(k0 * 1.3, 0.05)):
                x0 = [kk, min(b0, 1.2), lnv0, min(max(D0, 0.02), 0.99), 0.0, esw0, min(max(dep2 / 0.8, 0.002), 0.9), 0.0]
                lo = [0.01, 0, lnv0 - 3, 0.005, -0.3 * dur, -0.6, 1e-4, -0.5 * float(sp['width_days'])]
                hi = [2.0, 2.5, lnv0 + 3, 1.0, 0.3 * dur, 0.6, 1.0, 0.5 * float(sp['width_days'])]
                x0 = [min(max(v, l + 1e-6), h - 1e-6) for v, l, h in zip(x0, lo, hi)]
                try:
                    rr = least_squares(res, x0, bounds=(lo, hi), x_scale=[0.05, 0.1, 0.1, 0.1, 0.002, 0.02, 0.01, 0.002], max_nfev=300)
                except Exception:
                    continue
                if best is None or rr.cost < best.cost:
                    best = rr
        if best is None:
            continue
        rp = res(best.x)[:tp.size]; rs = res(best.x)[tp.size:]
        sc = (max(1.0, math.sqrt((rp ** 2).mean())), max(1.0, math.sqrt((rs ** 2).mean())))
        best = least_squares(lambda p: res(p, sc), best.x, bounds=(lo, hi), x_scale=[0.05, 0.1, 0.1, 0.1, 0.002, 0.02, 0.01, 0.002], max_nfev=300)
        J = best.jac
        try:
            cov = np.linalg.inv(J.T @ J); err = math.sqrt(cov[5, 5])
        except np.linalg.LinAlgError:
            err = float('nan')
        x = best.x
        row = dict(review_id=r['review_id'], tic=tic, tier=r['tier'], P=P, e_gaia=e, esinw_gaia=esw_g, secondary_phase=round(float(sp['phase']), 4),
                   n_prim_windows=nwp, n_sec_windows=nws, red_chi2_prim=round(sc[0] ** 2, 2), red_chi2_sec=round(sc[1] ** 2, 2),
                   k=round(x[0], 4), b1=round(x[1], 3), D=round(x[3], 3), L2=round(x[6], 4), esinw_phot=round(x[5], 4), esinw_phot_err=round(err, 4),
                   pull=round((x[5] - esw_g) / err, 2) if err == err and err > 0 else '')
        out.append(row)
        print(row, flush=True)
    out.sort(key=lambda z: int(z['review_id'][1:]))
    with open(os.path.join(here, 'secondary-shape.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()), lineterminator='\n'); w.writeheader(); w.writerows(out)

if __name__ == '__main__':
    main()
