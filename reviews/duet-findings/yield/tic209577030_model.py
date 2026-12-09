"""TIC 209577030: a two-disc model of its transit (conjunction A) and total occultation (conjunction B) on Gaia's
circular orbit, and the masses and radii that Gaia's mass function then allows.

Light: the decorrelated FFI events of coherent_two_eclipsers.py (sectors 14, 41, 54; each event's residuals within
+-3 d with a linear baseline fitted jointly). Model: circular orbit at the eclipse period; the giant a limb-darkened
disc (linear law, u fixed at 0.6, TESS band; 0.5 and 0.7 as checks), the companion a uniform disc of radius k (in giant
radii) and TESS-band surface brightness J times the giant's mean; the transit's loss is the exact overlap area times the
giant's intensity at the companion's centre (small-k approximation); the occultation's is the hidden fraction of the
companion's light. Free: a/R1, b, k, J, the two kinds' reference times (B at T0, A at T0 + P/2 + dt), and per-event
baselines (offset and slope). Then, for M1 + M2 from Gaia's mass function at i = arccos(b R1/a) and an assumed M2 (or
M1), a, R1 and R2 follow.

Run from the repository root: python3 reviews/duet-findings/yield/tic209577030_model.py
Needs numpy, scipy, pandas, astropy, tess-point; network (FFI cubes, cached). Writes tic209577030-model-output.txt."""
import importlib.util, sys, warnings
import numpy as np, pandas as pd
from scipy.optimize import least_squares
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/yield/'
spec = importlib.util.spec_from_file_location('cte', HERE + 'coherent_two_eclipsers.py')
cte = importlib.util.module_from_spec(spec); a_ = sys.argv; sys.argv = a_[:1]; spec.loader.exec_module(cte); sys.argv = a_
TIC = 209577030; P = 37.18931; T0 = 1702.8340
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)


def overlap(d, r1, r2):
    d = np.asarray(d, float); A = np.zeros_like(d)
    full = d <= abs(r1 - r2); A[full] = np.pi*min(r1, r2)**2
    part = (d > abs(r1 - r2)) & (d < r1 + r2); dd = d[part]
    a1 = r1**2*np.arccos(np.clip((dd**2 + r1**2 - r2**2)/(2*dd*r1), -1, 1))
    a2 = r2**2*np.arccos(np.clip((dd**2 + r2**2 - r1**2)/(2*dd*r2), -1, 1))
    a3 = 0.5*np.sqrt(np.clip((-dd + r1 + r2)*(dd + r1 - r2)*(dd - r1 + r2)*(dd + r1 + r2), 0, None))
    A[part] = a1 + a2 - a3; return A


def model(t, aR, b, k, J, tB, dtA, u):
    ph = 2*np.pi*(t - tB)/P                       # 0 at B (occultation)
    ci = b/aR; d = aR*np.sqrt(np.sin(ph)**2 + ci**2*np.cos(ph)**2)
    front = np.cos(ph) < 0                         # half an orbit from B: companion in front (transit at A)
    phA = 2*np.pi*(t - (tB + P/2 + dtA))/P; dA = aR*np.sqrt(np.sin(phA)**2 + ci**2*np.cos(phA)**2)
    L1 = 1.0; L2 = J*k**2                          # giant's mean intensity 1 over area pi; companion's flux J pi k^2 / pi
    mu = np.sqrt(np.clip(1 - np.minimum(dA, 1)**2, 0, 1)); I = (1 - u*(1 - mu))/(1 - u/3)
    loss_tr = np.where(front, overlap(dA, 1, k)/np.pi*I, 0)
    loss_oc = np.where(~front, overlap(d, 1, k)/(np.pi*k**2)*L2, 0)
    return -(loss_tr + loss_oc)/(L1 + L2)


def main():
    cte.OUT.clear(); data = []
    import contextlib, io
    g = pd.read_csv(cte.fd.slt.ROWS).set_index('tic').loc[TIC]
    from tess_stars2px import tess_stars2px_function_entry as s2p
    o = s2p(TIC, g.ra, g.dec); geo = {int(s): (int(cam), int(ccd), float(col), float(row)) for s, cam, ccd, col, row in zip(o[3], o[4], o[5], o[6], o[7])}
    for s, kind, c, mode in cte.EV[TIC]:
        t, y, pcs = cte.fd.lc(TIC, s, *geo[s], None); ph = 2*np.pi*t/g.period; m = np.ones(len(t), bool)
        for e in cte.EV[TIC]: m &= np.abs(t - e[2]) > 1.5
        H = np.vstack([np.ones_like(t), t - t.mean(), (t - t.mean())**2] + [f(j*ph) for j in (1, 2) for f in (np.cos, np.sin)] + list(pcs)).T
        cf, *_ = np.linalg.lstsq(H[m], y[m], rcond=None); R = y - H @ cf; k = np.abs(t - c) < 3
        data.append((s, kind, t[k], R[k], np.std(R[m])))
    ne = len(data)
    def resid(p, u):
        aR, b, k, J, tB, dtA = p[:6]; out = []
        for i, (s, kind, t, y, sd) in enumerate(data):
            c = cte.EV[TIC][i][2]; base = p[6 + 2*i] + p[7 + 2*i]*(t - c)
            out.append((model(t, aR, b, k, J, tB, dtA, u) + base - y)/sd)
        return np.concatenate(out)
    for u in (0.6, 0.5, 0.7):
        best = None
        for b0 in (0.1, 0.4, 0.7):
            p0 = [6.0, b0, 0.11, 3.0, T0, 0.0] + [0, 0]*ne
            lo = [2, 0, 0.02, 0.1, T0 - 0.2, -0.3] + [-.05, -.05]*ne; hi = [30, 1.2, 0.4, 30, T0 + 0.2, 0.3] + [.05, .05]*ne
            sol = least_squares(resid, p0, bounds=(lo, hi), args=(u,))
            if best is None or sol.cost < best.cost: best = sol
        r = best.fun; chi2 = r @ r; dof = len(r) - len(best.x); C = np.linalg.pinv(best.jac.T @ best.jac)*chi2/dof; e = np.sqrt(np.diag(C))
        aR, b, k, J, tB, dtA = best.x[:6]
        P_(f'u = {u}: a/R1 {aR:.2f} +- {e[0]:.2f}, b {b:.2f} +- {e[1]:.2f}, k = R2/R1 {k:.4f} +- {e[2]:.4f}, J {J:.2f} +- {e[3]:.2f} '
           f'(companion {1e3*J*k**2/(1 + J*k**2):.1f} ppt of the TESS light), tB {tB:.4f}, A offset from P/2 {24*dtA:+.2f} h; chi2 {chi2:.0f} on {dof} dof')
        if u == 0.6: keep = (aR, b, k, J)
    aR, b, k, J = keep; i = np.degrees(np.arccos(b/aR))
    G = 6.674e-11; MS = 1.989e30; RS = 6.957e8
    fM = (g.period*86400)*(g.semi_amplitude_primary*1e3)**3*(1 - g.eccentricity**2)**1.5/(2*np.pi*G)/MS
    si = np.sin(np.radians(i))
    P_(f'Gaia mass function f(M) = {fM:.4f} Msun; inclination {i:.1f} deg (u = 0.6)')
    for M2 in (1.0, 1.2, 1.4, 1.6):
        # solve M1 from f(M) = (M2 sin i)^3/(M1 + M2)^2
        M1 = np.sqrt((M2*si)**3/fM) - M2
        a = (G*(M1 + M2)*MS*(P*86400)**2/(4*np.pi**2))**(1/3)/RS; R1 = a/aR; R2 = k*R1
        P_(f'  M2 {M2:.1f} Msun: M1 {M1:.2f} Msun, a {a:.1f} Rsun, R1 {R1:.1f} Rsun, R2 {R2:.2f} Rsun, log g1 {np.log10(27400*M1/R1**2):.2f}')
    open(HERE + 'tic209577030-model-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
