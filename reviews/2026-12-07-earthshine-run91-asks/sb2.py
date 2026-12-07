"""TIC 143428987: SB2 orbit from Gaia DR4 RvsEpochParametersDouble at the TESS eclipse period (3.823104 d), circular.
Each epoch's two velocities are assigned to the stars by the better match; phase zero free; then a 3-sigma clip on
per-epoch residuals. Star A is the one receding after phase 0 of the fit."""
import numpy as np
from scipy.optimize import least_squares
d = np.genfromtxt('r143428987-sb2-assigned.csv', delimiter=',', skip_header=1, names=['btjd', 'ph', 'v_A', 'e_A', 'v_B', 'e_B'])
t = d['btjd']; va = np.r_[d['v_A']]; vb = d['v_B']; ea = d['e_A']; eb = d['e_B']
v1 = np.r_[va]; v2 = vb
P, T0 = 3.823104, 1509.58382
def model(p, t):
    g, KA, KB, dph = p; s = np.sin(2*np.pi*((t - T0)/P - dph)); return g - KA*s, g + KB*s
def assign(p, v1, v2):
    a, b = model(p, t); sw = np.abs(v1-a)+np.abs(v2-b) > np.abs(v2-a)+np.abs(v1-b)
    return np.where(sw, v2, v1), np.where(sw, v1, v2), np.where(sw, eb, ea), np.where(sw, ea, eb)
def fit(mask, p0, floor):
    p = np.array(p0, float)
    for _ in range(10):
        A, B, EA, EB = assign(p, v1, v2)
        f = lambda q: np.r_[((A - model(q, t)[0])/np.hypot(EA, floor))[mask], ((B - model(q, t)[1])/np.hypot(EB, floor))[mask]]
        r = least_squares(f, p); p = r.x
    J = r.jac; C = np.linalg.inv(J.T @ J); chi2 = np.sum(r.fun**2); dof = len(r.fun) - 4
    return p, np.sqrt(np.diag(C)*max(chi2/dof, 1)), chi2, dof, A, B
m = np.ones(len(t), bool)
p, ep, chi2, dof, A, B = fit(m, [32, 103, 118, 0], 0)
print(f'all {m.sum()} epochs, quoted errors: g {p[0]:.1f} KA {p[1]:.1f} KB {p[2]:.1f} dphase {p[3]:+.4f}; chi2 {chi2:.0f}/{dof}')
for floor in (0, 5, 10):
    m = np.ones(len(t), bool)
    for it in range(5):
        p, ep, chi2, dof, A, B = fit(m, p, floor)
        ra, rb = A - model(p, t)[0], B - model(p, t)[1]; rr = np.hypot(ra/np.hypot(ea, floor), rb/np.hypot(eb, floor))
        sig = np.sqrt(chi2/dof); new = rr < 3*sig*np.sqrt(2)
        if (new == m).all(): break
        m = new
    M = 1.0361e-7*(p[1]+p[2])**3*P
    print(f'floor {floor:2d} km/s, {m.sum()}/{len(t)} epochs kept: gamma {p[0]:.2f}+-{ep[0]:.2f}, K_A {p[1]:.1f}+-{ep[1]:.1f}, K_B {p[2]:.1f}+-{ep[2]:.1f}, '
          f'phase offset {p[3]:+.4f}+-{ep[3]:.4f} ({p[3]*P*24:+.2f} h); chi2 {chi2:.0f}/{dof}; M sin^3 i {M:.2f}, q=K_A/K_B {p[1]/p[2]:.3f}')
    if floor == 5:
        for i in np.where(~m)[0]: print(f'    clipped BTJD {t[i]:.3f}: A {A[i]:.1f} (model {model(p,t)[0][i]:.1f}), B {B[i]:.1f} (model {model(p,t)[1][i]:.1f})')
        keep = p
inc = 86.1; s3 = np.sin(np.radians(inc))**3; p = keep; f = 1.0361e-7*(p[1]+p[2])**2*P
print(f'with DR4 EB i {inc} deg: M_A {f*p[2]/s3:.2f}, M_B {f*p[1]/s3:.2f} Msun, a {(p[1]+p[2])*P*86400/(2*np.pi)/6.957e5/np.sin(np.radians(inc)):.2f} Rsun')
print('residuals at the floor-0 fit (all epochs):')
p, ep, chi2, dof, A, B = fit(np.ones(len(t), bool), [32, 103, 118, 0], 0)
a, b = model(p, t)
for i in np.argsort(((t - T0)/P) % 1):
    print(f'  BTJD {t[i]:8.3f} phase {((t[i]-T0)/P)%1:.3f}  A {A[i]:7.1f} - {a[i]:7.1f} = {A[i]-a[i]:+6.1f}   B {B[i]:7.1f} - {b[i]:7.1f} = {B[i]-b[i]:+6.1f}')
print('\nsharp-lined star B alone (Gaia primary, vbroad 32 km/s), assignment from the floor-0 fit, iterative 3-sigma clip:')
p0 = p; mB = np.ones(len(t), bool)
for it in range(6):
    s = np.sin(2*np.pi*((t - T0)/P - p0[3])); X = np.c_[np.ones_like(s), s]
    x, *_ = np.linalg.lstsq(X[mB]/eb[mB, None], B[mB]/eb[mB], rcond=None); res = B - X @ x
    sig = np.std(res[mB]); new = np.abs(res) < 3*sig
    if (new == mB).all(): break
    mB = new
C = np.linalg.inv((X[mB]/sig).T @ (X[mB]/sig)); e_ = np.sqrt(np.diag(C))
print(f'  {mB.sum()}/{len(t)} kept, rms {sig:.1f} km/s: gamma {x[0]:.2f}+-{e_[0]:.2f}, K_B {x[1]:.1f}+-{e_[1]:.1f} km/s (phase from the joint fit)')
for q in (0.83, 0.90, 1.00):
    Ks = x[1]*(1 + q); M = 1.0361e-7*Ks**3*P/np.sin(np.radians(86.1))**3
    print(f'  if q = M_B/M_A = {q:.2f}: K_A {q*x[1]:.0f}, K_A+K_B {Ks:.0f} km/s, M_A+M_B {M:.2f} Msun at i 86.1')
