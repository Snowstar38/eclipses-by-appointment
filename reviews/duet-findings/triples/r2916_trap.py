"""R2916: what T14 does r2916_band.py's trapezoid fit report for a given chord?  Two equal limb-darkened stars (k = 1,
quadratic u 0.4, 0.25), eclipse light sampled at each cadence (30 min, 10 min, 200 s) and exposure-averaged exactly as
r2916_band.model averages it, fitted with r2916_band's free trapezoid (shift, depth, T14, flat part) over +-1.6 x 2.4 h.
The table holds T14_trapezoid / chord, chord = (P/pi) asin(sqrt(rho^2 - cos^2 i)/sin i), on a grid of rho = (R1+R2)/a and
x = cos i / rho; r2916_nbody.py --trap uses it in place of the chord, so model durations are measured as the data are.
python3 r2916_trap.py -> r2916-trap-table.npz (and prints the ratio at a few grid points)"""
import os, math
import numpy as np
from scipy.optimize import least_squares
from scipy.interpolate import RegularGridInterpolator
HERE = os.path.dirname(os.path.abspath(__file__))
import r2916_band as RB
P = 3.276626795; D = RB.D; U = (0.4, 0.25)
RG = (np.arange(1200) + 0.5)/1200; IR = 1 - U[0]*(1 - np.sqrt(1 - RG**2)) - U[1]*(1 - np.sqrt(1 - RG**2))**2; WR = IR*RG; WR /= WR.sum()
RHO = np.round(np.arange(0.10, 0.3401, 0.02), 3); XG = np.r_[np.linspace(0, 0.95, 20), 0.97, 0.985, 0.995]; CAD = (1800/86400, 600/86400, 200/86400)
TABLE = os.path.join(HERE, 'r2916-trap-table.npz')


def blocked(p, z):
    z = np.atleast_1d(z); out = np.zeros(len(z)); m = z < 1 + p
    if m.any():
        zz = np.maximum(z[m], 1e-9)[:, None]; c = (RG[None, :]**2 + zz**2 - p**2)/(2*RG[None, :]*zz)
        out[m] = (WR[None, :]*np.arccos(np.clip(c, -1, 1))/math.pi).sum(1)
    return out


def chord(rho, c): return P/math.pi*math.asin(min(1, math.sqrt(max(rho**2 - c**2, 0))/math.sqrt(1 - c**2)))


def ratio(rho, x, ex):
    c = x*rho; aR = 2/rho; t = np.arange(-1.6*D, 1.6*D, min(ex, 2/1440)); ts = t[:, None] + RB.SUB[None, :]*ex
    z = aR*np.sqrt(c**2 + (1 - c**2)*np.sin(2*np.pi*ts/P)**2)
    fl = 1 - blocked(1.0, z.ravel()).reshape(z.shape).mean(1)/2
    r = least_squares(lambda p: fl - RB.model(t, p, ex), [0, max(1 - fl.min(), 1e-4), min(chord(rho, c), 2.4*D), 0.2*D],
                      bounds=([-0.03, 0, 0.05*D, 0], [0.03, 0.5, 2.5*D, 2*D]))
    return r.x[2]/chord(rho, c)


def build():
    R = np.array([[[ratio(r, x, ex) for x in XG] for r in RHO] for ex in CAD])
    np.savez(TABLE, rho=RHO, x=XG, cad=np.array(CAD), ratio=R); return R


def interpolator():
    if not os.path.exists(TABLE): build()
    d = np.load(TABLE); f = [RegularGridInterpolator((d['rho'], d['x']), d['ratio'][i], bounds_error=False, fill_value=None) for i in range(3)]
    def T14(P1, rho, cosi, cad):
        """trapezoid T14 (days) for chord parameters; cad: 0 = 30 min, 1 = 10 min, 2 = 200 s per point"""
        cosi = np.abs(np.atleast_1d(cosi)); x = np.clip(cosi/rho, 0, 0.995); ch = P1/np.pi*np.sqrt(np.clip(rho**2 - cosi**2, 0, None))
        rr = np.array([f[k]([[min(max(rho, RHO[0]), RHO[-1]), xx]])[0] for xx, k in zip(x, cad)])
        return np.where(cosi < rho, ch*rr, 0.0)
    return T14


if __name__ == '__main__':
    R = build()
    import pandas as pd
    b = pd.read_csv(os.path.join(HERE, 'r2916-band.csv')); b = b[(b.sector > 8) | (b.kind == 'P')]
    yr, T, eT = b.year.values, b.T14_h.values, np.maximum(b.err_T14.values, 0.03)
    cad = np.where(b.sector.values <= 26, 0, np.where(b.sector.values <= 55, 1, 2)); TF = interpolator()
    def chordT(q): rho, c0, c1 = q; c = c0 + c1*(yr - 2023); return P/np.pi*np.arcsin(np.sqrt(np.clip(rho**2 - c**2, 1e-12, None))/np.sqrt(1 - c**2))*24
    def trapT(q): rho, c0, c1 = q; return TF(P, rho, c0 + c1*(yr - 2023), cad)*24
    for lab, fn in (('chord set against the trapezoid T14 (r2916_band.py)', chordT), ('trapezoid T14 of the model chord (this table)', trapT)):
        r = least_squares(lambda q: (fn(q) - T)/eT, [0.135, 0.106, -0.006], bounds=([0.05, 0, -0.05], [0.4, 0.3, 0.05]))
        C = np.linalg.inv(r.jac.T @ r.jac)*max(1, 2*r.cost/(len(T) - 3)); e = np.sqrt(np.diag(C))
        print(f'{lab}: rho {r.x[0]:.4f} +- {e[0]:.4f}, cos i(2023.0) {r.x[1]:.4f} +- {e[1]:.4f}, d cos i/dt {r.x[2]:+.5f} +- {e[2]:.5f} per yr '
              f'({math.degrees(abs(r.x[2])):.2f} +- {math.degrees(e[2]):.2f} deg/yr), chi2 {2*r.cost:.1f} for {len(T) - 3}')
    for i, ex in enumerate(CAD):
        print(f'cadence {ex*86400:.0f} s: ratio at rho 0.14 for x 0, 0.5, 0.8, 0.95: ' + ', '.join(f'{R[i][2][j]:.3f}' for j in (0, 10, 16, 19))
              + f'; at rho 0.30: ' + ', '.join(f'{R[i][10][j]:.3f}' for j in (0, 10, 16, 19)))
