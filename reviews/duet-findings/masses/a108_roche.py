"""A108: Roche-model fits to the pulsation-cleaned, phase-binned TESS light curves (masses/a108-cleaned-binned.csv,
written by a108_pulsation.py), with Gaia's q = 0.278 and the donor at its Roche lobe. Compares the gainer's radius with
the radius its 12.14 c/d radial fundamental mode implies. Needs numpy, scipy, pandas and ellc (pip install ellc; it
compiles with gfortran). Run from the repository root."""
import numpy as np, pandas as pd, ellc
from scipy.optimize import least_squares

P, T0 = 6.4161826, 3233.51625
M1s, M2s, asini = 1.497, 0.416, 18.0                      # Gaia SB2 M sin^3 i (Msun) and a sin i (Rsun), masses/sb2-masses.csv
q = M2s / M1s
RL2 = 0.49 * q ** (2 / 3) / (0.6 * q ** (2 / 3) + np.log(1 + q ** (1 / 3)))   # Eggleton (1983), donor's lobe / a
LD1, LD2 = [0.25, 0.30], [0.50, 0.20]                      # quadratic limb darkening, ~7500 K and ~4500 K in the TESS band
KW = dict(q=q, t_zero=T0, period=P, shape_1='roche', shape_2='roche', ld_1='quad', ldc_1=LD1, ld_2='quad', ldc_2=LD2, gdc_1=0.4)


def model(x, r1, inc, sb, norm, l3, gd2, heat2, fill=0.9995):
    return norm * ellc.lc(x * P + T0, radius_1=r1, radius_2=fill * RL2, sbratio=sb, incl=inc, light_3=l3, gdc_2=gd2, heat_2=heat2, **KW)


def shares(r1, inc, sb, gd2, heat2, fill=0.9995):
    t = T0 + P * np.array([0.0, 0.25, 0.5])
    f1, f2 = ellc.fluxes(t, radius_1=r1, radius_2=fill * RL2, sbratio=sb, incl=inc, gdc_2=gd2, heat_2=heat2, **KW)
    return f1 / (f1 + f2), (f2[1] - 0.5 * (f2[0] + f2[2])) / f2[1]


d = pd.read_csv('reviews/duet-findings/masses/a108-cleaned-binned.csv')
print(f'donor Roche lobe R_L/a = {RL2:.3f}; Gaia M sin^3 i = {M1s} + {M2s} Msun, a sin i = {asini} Rsun')
for lc, g in d.groupby('light_curve', sort=False):
    x, y, e = g.phase.values, g.flux.values, np.maximum(g.flux_err.values, 5e-4)
    print(f'== {lc}')
    for gd2, heat2, freel3 in [(0.1, 0.0, False), (0.1, 0.3, False), (0.3, 0.3, False), (0.3, 0.3, True)]:
        def res(p):
            r1, inc, sb, norm = p[:4]; l3 = p[4] if freel3 else 0.0
            try:
                m = model(x, r1, inc, sb, norm, l3, gd2, heat2)
            except Exception:
                return 1e2 * np.ones_like(y)
            return (y - m) / e
        best = None
        for inc0 in (72, 76, 80):
            p0 = [0.12, inc0, 0.15, 1.0] + ([0.0] if freel3 else [])
            lo = [0.05, 60, 0.01, 0.8] + ([-0.5] if freel3 else []); hi = [0.2, 90, 1.0, 1.2] + ([0.6] if freel3 else [])
            s = least_squares(res, p0, bounds=(lo, hi))
            if best is None or s.cost < best.cost:
                best = s
        r1, inc, sb = best.x[:3]; l3 = best.x[4] if freel3 else 0.0
        m = model(x, *best.x[:4], l3, gd2, heat2); sh, amp = shares(r1, inc, sb, gd2, heat2)
        a = asini / np.sin(np.radians(inc)); M1 = M1s / np.sin(np.radians(inc)) ** 3
        R1 = r1 * a; Rpuls = (M1 / (0.033 / (1 / 12.1378)) ** 2) ** (1 / 3)     # Q = 0.033 d for the radial fundamental
        print(f'   donor gravity darkening {gd2}, irradiation {heat2}, third light {"free" if freel3 else "0"}: r1 {r1:.4f}, i {inc:.1f} deg, '
              f'sb ratio {sb:.3f}, l3 {l3:+.2f}; rms {1e3 * np.std(y - m):.1f} ppt; gainer share of light at quadrature {sh[1]:.2f}; '
              f'donor double wave {amp:.2f} of its light; masses {M1:.2f} + {M2s / np.sin(np.radians(inc)) ** 3:.2f} Msun, a {a:.1f} Rsun, '
              f'gainer R {R1:.2f} Rsun (radial-fundamental density gives {Rpuls:.2f})')
    r = y - m
    print('   residual of the last fit, maxima: phase 0.22-0.32 {:+.1f} ppt, 0.68-0.78 {:+.1f} ppt'.format(1e3 * r[(x > 0.22) & (x < 0.32)].mean(), 1e3 * r[(x > 0.68) & (x < 0.78)].mean()))
