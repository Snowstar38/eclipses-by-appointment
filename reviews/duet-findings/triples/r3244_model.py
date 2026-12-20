"""R3244 (TIC 234331676, 8.419 d, a December 20 addition): its primary eclipse lengthens from 4.4 h (2020.7) to 5.3 h
(2025.6) at an unchanged depth (additions_duration_sweep.py --tag dec20). The physical eclipse model of r3241_model.py
(two limb-darkened spheres on a Keplerian orbit) on every QLP eclipse window of sectors 1-2 (2018.6, 30-min cadence),
28-29 (2020.7, 10 min), 68-69 (2023.6) and 95-96 (2025.6; 200 s): shared r1, r2, J, L3 and one e cos w, e sin w
(the 2-ppt secondaries can't be timed); cos i per epoch; every primary's mid-time free; the secondaries sit at their
epoch's mean primary offset plus the Keplerian interval. e cos w is held near -0.0115 (+-0.002), the value the secondary's
phase of 0.48533 gives, since the shallow secondaries can't fix it inside the model.
Run from the repository root:  python3 reviews/duet-findings/triples/r3244_model.py > reviews/duet-findings/triples/r3244-model-output.txt
Writes r3244-model-events.csv, r3244-model-epochs.csv and r3244-model-best.json next to this script."""
import os, sys, math, json
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3241_model as M

M.TIC = 234331676; M.P = 8.418994903852834; M.T0 = 2865.0062384885323; M.PH2 = 0.485332500482799
M.RA, M.DEC = 35.8271972233083, -67.4821411158613
M.GROUPS = [(1, 2), (28, 29), (68, 69), (95, 96)]
M.SECTORS = {s: k for k, g in enumerate(M.GROUPS) for s in g}
M.NE = len(M.GROUPS); M.LATE = M.NE; M.ECC = [0]*M.NE; M.NECC = 1
M.NS = 4 + M.NE + 2*M.NECC
M.WIN, M.OOT = 0.36, 0.17


def main():
    ev = M.load()
    nf = sum(e['free'] for e in ev)
    print(f'R3244 / TIC 234331676: {len(ev)} eclipse windows in QLP sectors {sorted(M.SECTORS)} ({nf} primaries with free mid-times)')
    sig = np.ones(len(ev))*1.5e-3
    p0 = [0.07, 0.013, 0.3, 0.05] + [0.05]*M.NE + [-0.0115, 0.0] + [e['tc0'] for e in ev if e['free']]
    lo = [0.01, 0.002, 0.0, 0.0] + [-0.2]*M.NE + [-0.0135, -0.3] + [e['tc0'] - 0.08 for e in ev if e['free']]
    hi = [0.15, 0.08, 5.0, 0.9] + [0.2]*M.NE + [-0.0095, 0.3] + [e['tc0'] + 0.08 for e in ev if e['free']]
    xs = [1e-3, 3e-4, 0.05, 0.01] + [1e-3]*M.NE + [3e-3, 3e-3] + [5e-4]*nf
    S = M.sparsity(ev, len(p0))
    for it in range(3):
        r = least_squares(M.resid, np.clip(p0, np.array(lo) + 1e-9, np.array(hi) - 1e-9), args=(ev, sig), bounds=(lo, hi),
                          x_scale=xs, jac_sparsity=S, max_nfev=60 if it < 2 else 150)
        k = 0; nsig = []
        for i, e in enumerate(ev):
            m = len(e['t']); nsig.append(max(np.std(r.fun[k:k + m])*sig[i], 3e-4)); k += m
        sig = np.array(nsig); p0 = r.x
        print(f'  pass {it}: chi2 {np.sum(r.fun**2):.0f}', flush=True)
    J_ = r.jac.toarray(); C = np.linalg.pinv(J_.T @ J_); err = np.sqrt(np.diag(C))
    r1, r2, J, L3, ci, ecc, tf = M.unpack(r.x, ev); tm = M.times(ev, tf, ecc)
    print(f'chi2 {np.sum(r.fun**2):.0f} for {len(r.fun)} points ({len(r.x)} parameters); per-eclipse noise {1e3*np.median(sig):.2f} ppt (median)')
    print(f'shared: r1 {r1:.4f} +- {err[0]:.4f}, r2 {r2:.4f} +- {err[1]:.4f}, (r1+r2) {r1+r2:.4f}, J {J:.3f} +- {err[2]:.3f}, L3 {L3:.3f} +- {err[3]:.3f}; '
          f'e cos w {ecc[0,0]:+.4f} +- {err[4+M.NE]:.4f}, e sin w {ecc[0,1]:+.4f} +- {err[5+M.NE]:.4f}')
    rows = []
    for k in range(M.NE):
        ts = [e['tc0'] for e in ev if e['epoch'] == k]; a, b = ecc[0]
        dP = 1e3*(1 - M.flux(np.array([0.0]), 'P', ci[k], a, b, r1, r2, J, L3, 1e-6)[0])
        # T14 of the model (first to last contact, d) from the sky separation
        dt = np.linspace(-0.4, 0.4, 8001); s = M.sep(dt, 'P', ci[k], a, b); inn = dt[s < r1 + r2]
        T14 = (inn.max() - inn.min())*24 if inn.size else 0.0
        rows.append(dict(epoch=k, sectors='-'.join(map(str, M.GROUPS[k])), btjd=round(float(np.mean(ts)), 1), year=round(2014.94 + np.mean(ts)/365.25, 2),
                         cos_i=ci[k], cos_i_err=err[4 + k], primary_ppt=dP, T14_h=T14,
                         n_primary=sum(1 for e in ev if e['epoch'] == k and e['kind'] == 'P')))
        print(f"  {rows[-1]['year']:.2f} (s{rows[-1]['sectors']}): |cos i| {abs(ci[k]):.4f} +- {err[4+k]:.4f} (impact {abs(ci[k])/(r1+r2):.2f} of r1+r2)  "
              f"model primary {dP:.1f} ppt, T14 {T14:.2f} h")
    pd.DataFrame(rows).to_csv(os.path.join(HERE, 'r3244-model-epochs.csv'), index=False)
    terr = {}; j = 0
    for i, e in enumerate(ev):
        if e['free']: terr[i] = err[M.NS + j]*1440; j += 1
    er = pd.DataFrame([dict(sector=e['sector'], epoch=e['epoch'], kind=e['kind'], cycle=e['cycle'], free=int(e['free']), t_mid=round(tm[i], 6),
                            t_err_min=round(terr.get(i, np.nan), 3), noise_ppt=round(sig[i]*1e3, 3), n=len(e['t'])) for i, e in enumerate(ev)])
    er.to_csv(os.path.join(HERE, 'r3244-model-events.csv'), index=False)
    json.dump(dict(r1=r1, r2=r2, J=J, L3=L3, cos_i=list(ci), ecc=ecc.tolist(), errors=err[:M.NS].tolist(), groups=M.GROUPS),
              open(os.path.join(HERE, 'r3244-model-best.json'), 'w'))
    pr = er[er.kind == 'P']; w = 1/np.hypot(pr.t_err_min, 0.3)**2
    A = np.c_[np.ones(len(pr)), pr.cycle]; c = np.linalg.lstsq(A*np.sqrt(w.values)[:, None], pr.t_mid*np.sqrt(w.values), rcond=None)[0]
    chi = np.sum(((pr.t_mid - A @ c)*1440/np.hypot(pr.t_err_min, 0.3))**2)
    print(f'primaries on one line: P {c[1]:.6f} d, T0 {c[0]:.5f}, chi2 {chi:.0f} for {len(pr)}')
    for k in range(M.NE):
        q = pr[pr.epoch == k]
        print(f"  s{'-'.join(map(str, M.GROUPS[k]))}: primary O - C (min) " + ' '.join(f'{(t - c[0] - c[1]*n)*1440:+.1f}+-{e_:.1f}' for t, n, e_ in zip(q.t_mid, q.cycle, q.t_err_min)))


if __name__ == '__main__':
    main()
