"""TIC 317283941 (Gaia DR4 2996636344989955840, a 3.76-d SB1 the house screened as GD379): Gaia DR4 gives e 0.398 +- 0.104,
omega 247 deg; is the eclipsing pair that eccentric?
QLP SAP light curves of every TESS sector that holds it (6, 33, 87, 98), every primary and secondary window with both
sides covered (the 200-s sectors in 10-min bins), fitted with the physical eclipse model of triples/r3241_model.py (two limb-darkened spheres on a
Keplerian orbit; one shared shape, one |cos i|, third light 0; each primary its own mid-time; each sector's
secondaries placed at that sector's mean primary offset plus the Keplerian interval of the shared e cos w, e sin w,
so the secondary's phase and its duration against the primary's both constrain the orbit). Then the same fit with
e and omega held at Gaia DR4's (omega is the primary's, with conjunction A at nu + omega = 90 deg, the convention of
r3241_model.py), and at e 0.398 on the other omega that keeps the secondary near phase 0.5 (omega 90 and 270 deg).
Run from the repository root:  python3 reviews/duet-findings/gaia-errors/tic317283941_ecc.py > reviews/duet-findings/gaia-errors/tic317283941-ecc-output.txt
Needs numpy, scipy, pandas, astropy; network for QLP (cached)."""
import os, sys, math
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'triples'))
import r3241_model as M

M.TIC = 317283941; M.RA, M.DEC = 87.4087673864, -13.9297808008
M.P = 3.7617050; M.T0 = 938.86358; M.PH2 = 0.5002
M.GROUPS = [(6,), (33,), (87,), (98,)]; M.SECTORS = {6: 0, 33: 1, 87: 2, 98: 3}; M.NE = 4
M.LATE = M.NE; M.ECC = [0]*M.NE; M.NECC = 1; M.NS = 4 + M.NE + 2
M.WIN, M.OOT = 0.25, 0.10
E_G, W_G = 0.398, 247.0


def load():
    ev = []
    for s, k in M.SECTORS.items():
        t, f, cad = M.load_sector(s)
        if cad < 0.004:   # 200-s sectors: 10-min bins (the model integrates over the bin)
            nb = int(round(600/86400/cad)); m = (len(t)//nb)*nb
            t = t[:m].reshape(-1, nb).mean(1); f = f[:m].reshape(-1, nb).mean(1); cad = cad*nb
        ev += M.windows(t, f, cad, s, k)
    for e in ev: e['free'] = e['kind'] == 'P'
    return ev


def resid(q, ev, sig, fix):
    """q: r1, r2, J, ci, [ecw, esw if fix is None], primary mid-times"""
    if fix is None: r1, r2, J, ci, a, b = q[:6]; tf = q[6:]
    else: r1, r2, J, ci = q[:4]; a, b = fix; tf = q[4:]
    p = np.r_[r1, r2, J, 0.0, [ci]*M.NE, a, b, tf]
    return M.resid(p, ev, sig)


def fit(ev, fix=None, sig=None):
    tc = [e['tc0'] for e in ev if e['free']]
    if fix is None: p0, lo, hi = [0.09, 0.025, 0.1, 0.03, 0.0, 0.0], [0.02, 0.005, 0.0, 0.0, -0.5, -0.6], [0.25, 0.12, 2.0, 0.25, 0.5, 0.6]
    else: p0, lo, hi = [0.09, 0.025, 0.1, 0.03], [0.02, 0.005, 0.0, 0.0], [0.25, 0.12, 2.0, 0.25]
    p0 += tc; lo += [t - 0.05 for t in tc]; hi += [t + 0.05 for t in tc]
    own = sig is None
    if own: sig = np.full(len(ev), 2e-3)
    best = None
    for start in ([0.09, 0.025],):
        p0[:2] = start
        x = np.array(p0, float)
        for it in range(3 if own else 1):
            r = least_squares(resid, np.clip(x, np.array(lo) + 1e-9, np.array(hi) - 1e-9), args=(ev, sig, fix), bounds=(lo, hi), max_nfev=300)
            x = r.x
            if own and it < 2:
                k = 0; ns = []
                for i, e in enumerate(ev):
                    m = len(e['t']); ns.append(max(np.std(r.fun[k:k + m])*sig[i], 3e-4)); k += m
                sig = np.array(ns)
        c = float(np.sum(resid(x, ev, sig, fix)**2))
        if best is None or c < best[0]: best = (c, x, sig, r)
    return best


def main():
    ev = load()
    print(f'TIC 317283941: {len(ev)} eclipse windows: ' + ', '.join(f"s{s} {sum(1 for e in ev if e['sector'] == s and e['kind'] == 'P')} P + "
                                                               f"{sum(1 for e in ev if e['sector'] == s and e['kind'] == 'S')} S" for s in M.SECTORS))
    c0, x0, sig, r0 = fit(ev)
    J_ = r0.jac; C = np.linalg.pinv(J_.T @ J_); err = np.sqrt(np.diag(C))
    a, b = x0[4], x0[5]; e = math.hypot(a, b)
    print(f'free: chi2 {c0:.1f} for {len(r0.fun)} points; r1 {x0[0]:.4f} r2 {x0[1]:.4f} J {x0[2]:.3f} |cos i| {x0[3]:.4f}; '
          f'e cos w {a:+.4f} +- {err[4]:.4f}, e sin w {b:+.4f} +- {err[5]:.4f}, e {e:.3f}; secondary at phase {M.interval(a, b)/M.P:.4f}')
    for lab, fix in ((f'Gaia DR4 (e {E_G}, w {W_G:.0f})', (E_G*math.cos(math.radians(W_G)), E_G*math.sin(math.radians(W_G)))),
                     (f'e {E_G}, w 90', (0.0, E_G)), (f'e {E_G}, w 270', (0.0, -E_G))):
        c, x, _, _ = fit(ev, fix, sig)
        print(f'{lab}: chi2 {c:.1f} (delta {c - c0:+.1f}); secondary at phase {M.interval(*fix)/M.P:.4f}; r1 {x[0]:.4f} r2 {x[1]:.4f} |cos i| {x[3]:.4f}')
    print(f'a = {(1.33*(M.P/365.25)**2)**(1/3)*215.03:.1f} Rsun for 1.05 + 0.28 Msun, so R1 = {x0[0]*(1.33*(M.P/365.25)**2)**(1/3)*215.03:.2f} Rsun in the free fit')

if __name__ == '__main__':
    main()
