"""TIC 422151460: a physical eclipse model of the dips at Gaia's conjunctions (transits at A in sectors 81 and 92, an
occultation at B in sector 54) on Gaia's eccentric orbit.

Light: QLP SAP (shallow_leads_tide.py), whole-sector tide of harmonic order N (2 and 4) with both conjunctions masked
(D/2 + 0.5 d + 2.97 d about each). Model: batman, Gaia's P, e and omega held (omega is the giant's; batman's w is the
same true-anomaly angle, so its transit is conjunction A), quadratic limb darkening (0.55, 0.15) for the giant. Free:
the transit time, a/R1, R2/R1, b and the companion's share of the light (occultation depth); a linear baseline per event
over +-3.5 d. Least squares with errors scaled to the residual rms; Delta chi2 against no eclipse, and against the
transit alone or the occultation alone. The fitted a/R1 is compared with Gaia's: a = a1 sin i (1 + M1/M2) for the
photometric R1 and masses that reproduce f(M) at i = 90 deg.

Run from the repository root: python3 reviews/duet-findings/yield/tic422151460_model.py
Needs numpy, scipy, pandas, astropy, tess-point, batman-package. Writes tic422151460-model-output.txt."""
import importlib.util, sys
import numpy as np, pandas as pd, batman
from scipy.optimize import least_squares

HERE = 'reviews/duet-findings/yield/'
spec = importlib.util.spec_from_file_location('slt', HERE + 'shallow_leads_tide.py')
slt = importlib.util.module_from_spec(spec); a_ = sys.argv; sys.argv = a_[:1]; spec.loader.exec_module(slt); sys.argv = a_
TIC = 422151460
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)

g = pd.read_csv(slt.ROWS).set_index('tic').loc[TIC]; ge = pd.read_csv(slt.GE).set_index('tic').loc[TIC]
P, e, w = g.period, g.eccentricity, g.arg_periastron
cen = slt.centres(g)
T, F, S = [], [], []
for s in slt.sectors(g):
    z = slt.glb.load(TIC, s)
    if z is None: continue
    T.append(z[0]); F.append(z[1]); S.append(np.full(len(z[0]), s))
T, F, S = np.concatenate(T), np.concatenate(F), np.concatenate(S)
D = P/np.pi*np.arcsin(min(1, (ge.R1 + max(ge.M2, 0.08)**0.8)/ge.a_Rsun)); hw = 2.97
K1 = g.semi_amplitude_primary
fM = 1.0361e-7*(1 - e**2)**1.5*K1**3*P                        # mass function, Msun
a1 = 1.9758e-2*np.sqrt(1 - e**2)*K1*P                         # a1 sin i, Rsun
P_(f'TIC {TIC}: P {P:.5f} d, e {e:.3f}, omega {w:.1f} deg, K1 {K1:.2f} km/s, f(M) {fM:.4f} Msun, a1 sin i {a1:.2f} Rsun, '
   f'photometric R1 {ge.R1:.2f} Rsun, edge-table M2 {ge.M2:.2f} Msun, a {ge.a_Rsun:.1f} Rsun (a/R1 {ge.a_Rsun/ge.R1:.2f})')


def events(R):
    out = []
    for k, c0 in (('A', cen['A']), ('B', cen['B'])):
        for n in np.arange(np.round((T.min() - c0)/P) - 1, np.round((T.max() - c0)/P) + 2):
            c = c0 + n*P; m = np.abs(T - c + 0.5) < 3.5
            if m.sum() > 100 and (np.abs(T - c + 0.5) < 0.5).sum() > 10: out.append((k, int(S[m][0]), T[m], R[m]))
    return out


def model(p, ev, which=('A', 'B')):
    t0, aR, k, b, fp = p[:5]
    inc = np.degrees(np.arccos(min(0.999, b/aR*(1 + e*np.sin(np.radians(w)))/(1 - e**2))))
    bp = batman.TransitParams(); bp.t0 = t0; bp.per = P; bp.rp = k; bp.a = aR; bp.inc = inc; bp.ecc = e; bp.w = w
    bp.u = [0.55, 0.15]; bp.limb_dark = 'quadratic'; bp.fp = fp
    m0 = batman.TransitModel(bp, np.array([t0])); bp.t_secondary = m0.get_t_secondary(bp)
    res = []
    for i, (kind, s, t, y) in enumerate(ev):
        base = p[5 + 2*i] + p[6 + 2*i]*(t - t.mean())
        if kind == 'A':
            f = batman.TransitModel(bp, t, supersample_factor=3, exp_time=0.0208).light_curve(bp) - 1 if 'A' in which else 0*t
        else:
            f = (batman.TransitModel(bp, t, transittype='secondary', supersample_factor=3, exp_time=0.0208).light_curve(bp) - 1 - fp
                 if 'B' in which else 0*t)
        res.append(y - base - f)
    return np.concatenate(res)


for N in (2, 4):
    masks = [(cen['A'] - 0.5, D/2 + 0.5 + hw), (cen['B'] - 0.5, D/2 + 0.5 + hw)]
    R, _, _ = slt.tide_fit(T, F, S, cen['A'], P, masks, N)
    ev = events(R)
    nb = 2*len(ev)
    p0 = [cen['A'] - 0.5 + P*np.round((3525 - cen['A'])/P), ge.a_Rsun/ge.R1, 0.055, 0.3, 0.002] + [0.0]*nb
    lo = [p0[0] - 1.0, 2.0, 0.01, 0.0, 0.0] + [-1]*nb; hi = [p0[0] + 1.0, 20.0, 0.2, 1.1, 0.02] + [1]*nb
    best = None
    for b0 in (0.1, 0.4, 0.7):
        for a0 in (5.0, 7.0, 9.0):
            q = list(p0); q[3] = b0; q[1] = a0
            r = least_squares(lambda p: model(p, ev), q, bounds=(lo, hi))
            if best is None or r.cost < best.cost: best = r
    n = sum(len(x[2]) for x in ev); s2 = 2*best.cost/(n - len(best.x))
    cov = np.linalg.pinv(best.jac.T @ best.jac)*s2; er = np.sqrt(np.diag(cov))
    chi = lambda r: 2*r.cost/s2
    def refit(which):
        q = list(best.x)
        return least_squares(lambda p: model(p, ev, which), q, bounds=(lo, hi))
    nul = least_squares(lambda p: model(p, ev, ()), best.x, bounds=(lo, hi))
    onlyA = refit(('A',)); onlyB = refit(('B',))
    t0, aR, k, b, fp = best.x[:5]
    tA_pred = cen['A'] + P*np.round((t0 - cen['A'])/P)
    P_(f'N={N}: events ' + ', '.join(f'{x[0]} s{x[1]}' for x in ev))
    P_(f'  transit time BTJD {t0:.3f} +- {er[0]:.3f} ({24*(t0 - tA_pred):+.1f} h from Gaia\'s conjunction A), a/R1 {aR:.2f} +- {er[1]:.2f}, '
       f'R2/R1 {k:.4f} +- {er[2]:.4f}, b {b:.2f} +- {er[3]:.2f}, companion share {1e3*fp:.2f} +- {1e3*er[4]:.2f} ppt')
    P_(f'  Delta chi2: no eclipse {chi(nul) - chi(best):.1f}, transit only {chi(onlyB) - chi(best):.1f} (occultation removed), '
       f'occultation only {chi(onlyA) - chi(best):.1f} (transits removed); rms {1e3*np.sqrt(s2):.2f} ppt')
    # what the fit implies
    R1 = ge.R1; a = aR*R1; R2 = k*R1
    # masses from a and f(M): a1 = a M2/(M1+M2), M2^3/(M1+M2)^2 = fM at sin i ~ 1
    q_ = a1/a                                               # M2/(M1+M2)
    Mtot = (a*6.957e8/1.496e11)**3/(P/365.25)**2
    P_(f'  at R1 {R1:.2f}: a {a:.1f} Rsun, R2 {R2:.2f} Rsun, M1+M2 {Mtot:.2f} Msun from Kepler, M2 {q_*Mtot:.2f} and M1 {(1 - q_)*Mtot:.2f} Msun '
       f'from a1 sin i; surface brightness ratio {fp/k**2:.2f}')
open(HERE + 'tic422151460-model-output.txt', 'w').write('\n'.join(OUT) + '\n')
