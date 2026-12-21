"""R3241 (TIC 198181362): does the inclination run of r3241_model.py depend on its third light of 0.30?
Gaia DR3 has no source within 21" (0.15% of the target's flux to G 20), and the pair's DR4 astrometric orbit (P 237 d,
a0 0.311 mas) with its epoch velocities at the dark-companion amplitude leaves the 237-d body about 0.00 +- 0.01 of the
light, so L3 0.30 has to be a star inside Gaia's image or a trade against the grazing geometry.
Same data, model and per-eclipse noise as r3241_model.py; the free fit is redone, then refitted with L3 held at each
value of the grid (warm-started from the free fit), the noise frozen at the free fit's so that the chi2 values compare.
Prints the light-curve chi2 change, r1, r2, J and the twelve |cos i| and e sin w for each L3.
Run from the repository root:  python3 reviews/duet-findings/triples/r3241_thirdlight.py > reviews/duet-findings/triples/r3241-thirdlight-output.txt
Writes r3241-thirdlight-epochs.csv next to this script. Needs numpy, scipy, astropy, pandas; network (QLP cache as r3241_model.py)."""
import os, sys, json
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3241_model as M

GRID = [0.0, 0.05, 0.10, 0.20]


def fit(p0, ev, sig, lo, hi, xs, S, nfev):
    r = least_squares(M.resid, np.clip(p0, np.array(lo) + 1e-12, np.array(hi) - 1e-12), args=(ev, sig), bounds=(lo, hi),
                      x_scale=xs, jac_sparsity=S, max_nfev=nfev)
    return r


def report(tag, r, ev, chi0=None):
    r1, r2, J, L3, ci, ecc, tf = M.unpack(r.x, ev); c = float(np.sum(r.fun**2))
    print(f'{tag}: chi2 {c:.0f}' + (f' (change {c - chi0:+.0f})' if chi0 is not None else '') +
          f'  r1 {r1:.4f} r2 {r2:.4f} (sum {r1 + r2:.4f}) J {J:.3f} L3 {L3:.3f}')
    print('   |cos i| ' + ' '.join(f'{abs(x):.4f}' for x in ci))
    print('   e sin w ' + ' '.join(f'{ecc[M.ECC[k]][1]:+.3f}' for k in range(M.NE)))
    print('   e cos w ' + ' '.join(f'{ecc[M.ECC[k]][0]:+.4f}' for k in range(M.NE)), flush=True)
    return c, r1, r2, J, L3, ci, ecc


def main():
    ev = M.load(); nf = sum(e['free'] for e in ev)
    sig = np.ones(len(ev))*1.5e-3
    ci0 = [0.060, 0.058, 0.056, 0.054, 0.052, 0.050, 0.040, 0.038, 0.036, 0.034, 0.032, 0.030]
    p0 = [0.030, 0.025, 0.6, 0.05] + ci0 + [0.06, 0.0]*M.NECC + [e['tc0'] for e in ev if e['free']]
    lo = [0.005, 0.005, 0.05, 0.0] + [-0.2]*M.NE + [-0.3, -0.3]*M.NECC + [e['tc0'] - 0.08 for e in ev if e['free']]
    hi = [0.12, 0.12, 3.0, 0.9] + [0.2]*M.NE + [0.3, 0.3]*M.NECC + [e['tc0'] + 0.08 for e in ev if e['free']]
    xs = [1e-3, 1e-3, 0.02, 0.01] + [1e-3]*M.NE + [1e-3, 3e-3]*M.NECC + [5e-4]*nf
    S = M.sparsity(ev, len(p0))
    for it in range(3):
        r = fit(p0, ev, sig, lo, hi, xs, S, 60 if it < 2 else 150)
        k = M.NE - M.LATE; nsig = []
        for i, e in enumerate(ev):
            m = len(e['t']); nsig.append(max(np.std(r.fun[k:k + m])*sig[i], 3e-4)); k += m
        sig = np.array(nsig); p0 = r.x
    r = fit(p0, ev, sig, lo, hi, xs, S, 150)       # free fit at the frozen noise
    print(f'R3241: {len(ev)} eclipse windows, {sum(len(e["t"]) for e in ev)} points; noise frozen after three passes')
    rows = []
    c0, *rest = report('L3 free', r, ev); rows.append(('free',) + tuple([c0] + rest))
    xfree = r.x.copy()
    for L in GRID:
        lo2, hi2 = list(lo), list(hi); lo2[3], hi2[3] = L - 1e-7 if L > 0 else 0.0, L + 1e-7
        p = xfree.copy(); p[3] = L
        # scale the starting radii so the starting depths are about right: undiluted eclipses are deeper by 1/(1 - L3)
        rL = fit(p, ev, sig, lo2, hi2, xs, S, 250)
        c, *rest = report(f'L3 held at {L:.2f}', rL, ev, c0); rows.append((f'{L:.2f}',) + tuple([c] + rest))
    out = []
    for tag, c, r1, r2, J, L3, ci, ecc in rows:
        for k in range(M.NE):
            out.append(dict(l3=tag, chi2=round(c, 1), r1=r1, r2=r2, J=J, L3=L3, epoch=k, sectors='-'.join(map(str, M.GROUPS[k])),
                            cos_i=abs(ci[k]), ecosw=ecc[M.ECC[k]][0], esinw=ecc[M.ECC[k]][1]))
    pd.DataFrame(out).to_csv(os.path.join(HERE, 'r3241-thirdlight-epochs.csv'), index=False)


if __name__ == '__main__':
    main()
