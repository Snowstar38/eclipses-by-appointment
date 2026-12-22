"""R3244: is Gaia DR4's single-lined inner orbit (P 8.41197 +- 0.00181 d, e 0.166 +- 0.080, K 24.5 km/s) off the
eclipses (mean period 8.419009 d from the QLP primaries, e1 about 0.02) because it leaves out the 142-d third star's
reflex?

Data: DR4's 25 epoch velocities (reviews/2026-12-21-errata-flat-triples/R3244.csv, valid rows; BTJD = obs_time_rv
- 1802.5). Reflex: the pair's centre-of-mass velocity w(t) of the joint three-body fit of all sectors
(r3244-joint-leaveout.json '-1'; P2 142.65 d, m3 0.288 Msun, pair 1.2 + 0.27 Msun), integrated with errata's
nbodyrv.curves. Likelihood: Student t (nu 4) with a fitted jitter, as nbodyrv.py.
Fits of the inner orbit as a free Keplerian (P, K, e cos w, e sin w, T0) plus a constant:
  A  alone, as DR4 fits it;
  B  plus the reflex at its predicted size (k3 = 1);
  C  plus k3 w with k3 free;
  D  P held at the eclipse period, e held at 0 (B with a circular orbit).
Simulations: 300 sets of velocities at DR4's epochs, the inner orbit circular at the eclipse period with A's K, plus
the reflex, plus noise from the epoch errors and A's jitter (Student t, nu 4), each fitted as A: how often a fit
that leaves the reflex out returns DR4's e and period offset. The same with no reflex is the control.
Run from the repository root:  python3 reviews/duet-findings/triples/r3244_sb1_reflex.py > reviews/duet-findings/triples/r3244-sb1-reflex-output.txt
Needs numpy, scipy, rebound."""
import os, sys, json, math, multiprocessing as mp
import numpy as np
from scipy.optimize import minimize
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..', '2026-12-21-errata-flat-triples'))
sys.argv = [sys.argv[0], 'R3244']
import nbodyrv as V          # loads R3244's velocities and r3244_nbody's pair (1.2 + 0.27 Msun)
import r2347_nbody as N

P_ECL = 8.419009             # QLP primaries (r3244-model-events.csv), linear fit
DR4 = dict(P=8.411969, P_err=0.001814, e=0.165765, e_err=0.079691, K=24.505676)
t, v, ev = V.t, V.v, V.e
X = json.load(open(os.path.join(HERE, 'r3244-joint-leaveout.json')))['-1']['x']
U0, U1, W = V.curves(X, t.min() - 1, t.max() + 1)
w = W(t)
NSIM = 300


def nll(r, lnj, err=None):
    V.e = ev if err is None else err
    return V.nll_resid(r, lnj)


def fit(vv, wterm, k3=None, fixP=None, circ=False, starts=None):
    """free Keplerian (+ k3 w); returns (-2lnL, P, e, K, k3, lnj)"""
    best = None
    T0s = starts if starts is not None else [1800.0 + d for d in np.linspace(0, P_ECL, 6, endpoint=False)]
    for T0 in T0s:
        for P0 in ((fixP,) if fixP else (P_ECL, DR4['P'])):
            def f(p):
                P = fixP if fixP else p[0]
                K, c, s, T, g, k, lnj = p[1:]
                if circ: c = s = 0.0
                kk = k3 if k3 is not None else k
                return nll(vv - g - V.kep(t, P, K, c, s, T) - kk*wterm, lnj)
            p0 = [P0, 25.0, 0.05, 0.05, T0, float(np.median(vv)), 0.0, math.log(3.0)]
            r = minimize(f, p0, method='Nelder-Mead', options=dict(maxiter=20000, maxfev=20000, xatol=1e-9, fatol=1e-9))
            r = minimize(f, r.x, method='Nelder-Mead', options=dict(maxiter=20000, maxfev=20000, xatol=1e-9, fatol=1e-9))
            if best is None or r.fun < best.fun: best = r
    p = best.x; P = fixP if fixP else p[0]; e = 0.0 if circ else math.hypot(p[2], p[3])
    return 2*best.fun, P, e, abs(p[1]), (k3 if k3 is not None else p[6]), p[7], p


def sim_fit(job):
    vv, T0, refl = job
    c, P, e, K, _, _, _ = fit(vv, 0*w, k3=0.0, starts=[T0])
    return refl, P, e


def main():
    print(f'R3244: Gaia DR4 epoch velocities ({len(t)} valid, BTJD {t.min():.0f}-{t.max():.0f}) and the 142-d reflex')
    print(f'reflex w(t) of the joint fit at the epochs: {w.min():+.1f} to {w.max():+.1f} km/s (rms {w.std():.1f})')
    print(f'DR4 SB1: P {DR4["P"]:.6f} +- {DR4["P_err"]:.6f} d ({(DR4["P"] - P_ECL)/DR4["P_err"]:+.1f} sigma from the eclipses\' {P_ECL}), '
          f'e {DR4["e"]:.3f} +- {DR4["e_err"]:.3f}, K {DR4["K"]:.1f}')
    res = {}
    for lab, kw in (('A  Keplerian alone', dict(wterm=0*w)), ('B  + reflex, k3 = 1', dict(wterm=w, k3=1.0)),
                    ('C  + k3 reflex, k3 free', dict(wterm=w)), ('D  circular at the eclipse period + reflex (k3 = 1)', dict(wterm=w, k3=1.0, fixP=P_ECL, circ=True)),
                    ('E  circular at the eclipse period, no reflex', dict(wterm=0*w, k3=0.0, fixP=P_ECL, circ=True))):
        if 'k3' not in kw and lab.startswith('A'): kw['k3'] = 0.0
        c, P, e, K, k3, lnj, p = fit(v, **kw)
        res[lab[0]] = (c, P, e, K, k3, lnj, p)
        print(f'  {lab:55s} -2lnL {c:7.2f}  P {P:.5f} ({(P - P_ECL)*1440:+6.1f} min)  e {e:.3f}  K {K:5.1f}  k3 {k3:+.2f}  jitter {math.exp(lnj):.1f} km/s')
    print(f'  reflex in (A -> B): -2lnL {res["B"][0] - res["A"][0]:+.2f}; with a circular orbit at the eclipse period (E -> D): {res["D"][0] - res["E"][0]:+.2f}')

    # simulations
    cA, PA, eA, KA, _, lnjA, pA = res['A']
    jit = math.exp(lnjA); rng = np.random.default_rng(11)
    sig = np.sqrt(ev**2 + jit**2)
    T0 = res['D'][6][4]; g0 = res['D'][6][5]
    noises = [sig*rng.standard_t(4, len(t))*math.sqrt(2/4) for _ in range(NSIM)]
    jobs = [(g0 + V.kep(t, P_ECL, KA, 0.0, 0.0, T0) + (w if refl else 0) + nz, T0, refl) for nz in noises for refl in (True, False)]
    with mp.Pool(4) as pool: got = pool.map(sim_fit, jobs)
    out = {True: [], False: []}
    for refl, P, e in got: out[refl].append((P, e))
    print(f'\n{NSIM} simulated sets: circular inner orbit at the eclipse period, K {KA:.1f}, noise = epoch errors + {jit:.1f} km/s (t, nu 4), fitted as A')
    for refl in (True, False):
        a = np.array(out[refl]); dP = (a[:, 0] - P_ECL)
        print(f'  {"with the reflex" if refl else "no reflex (control)":20s}: fitted e median {np.median(a[:, 1]):.3f} (16-84% {np.percentile(a[:, 1], 16):.3f}-{np.percentile(a[:, 1], 84):.3f}), '
              f'e >= {DR4["e"]:.3f} in {100*np.mean(a[:, 1] >= DR4["e"]):.0f}%; P offset median {np.median(dP)*1440:+.1f} min (16-84% {np.percentile(dP, 16)*1440:+.1f} to {np.percentile(dP, 84)*1440:+.1f}), '
              f'offset <= DR4\'s {(DR4["P"] - P_ECL)*1440:+.1f} min in {100*np.mean(dP <= DR4["P"] - P_ECL):.0f}%; both in {100*np.mean((a[:, 1] >= DR4["e"]) & (dP <= DR4["P"] - P_ECL)):.1f}%')


if __name__ == '__main__':
    main()
