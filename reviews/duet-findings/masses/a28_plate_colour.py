"""A28: what the blue Harvard plates should see, relative to TESS, for the two-star eclipse model
(R1 = 2.34, R2 = 6.15 Rsun, the larger star giving 66% of the TESS light; Fable 5.1's vet4 shape fit)
and with a third star in the aperture. Blackbody fluxes integrated over boxcar passbands:
TESS 600-1000 nm, photographic blue 360-500 nm, Gaia BP 400-650, RP 650-1000 (approximate).
The primary eclipse covers the small star, so depth ~ f_cov * share of the small star."""
import numpy as np
h, c, k = 6.626e-34, 2.998e8, 1.381e-23
def band(T, lo, hi):
    l = np.linspace(lo, hi, 400) * 1e-9
    return np.trapezoid(l * 1 / l**5 / (np.exp(h * c / (l * k * T)) - 1), l)   # photon-weighted
B = dict(T=(600, 1000), pg=(360, 500), BP=(400, 650), RP=(650, 1000))
R1, R2, share2_T = 2.34, 6.15, 0.66
J_T = (share2_T / (1 - share2_T)) / (R2 / R1) ** 2           # S2/S1 in TESS
print(f'TESS surface-brightness ratio S2/S1 = {J_T:.3f}')
def shares(T1, T2, T3=None, l3_T=0.0):
    out = {}
    for b, (lo, hi) in B.items():
        f1 = R1**2 * band(T1, lo, hi); f2 = R2**2 * band(T2, lo, hi); out[b] = [f1, f2]
    # scale a third star to give l3_T of the TESS light
    if T3:
        f3T = l3_T / (1 - l3_T) * (out['T'][0] + out['T'][1]); s = f3T / band(T3, *B['T'])
        for b, (lo, hi) in B.items(): out[b].append(s * band(T3, lo, hi))
    return {b: v[0] / sum(v) for b, v in out.items()}, out
from math import log10
print(f"{'T1':>6} {'T2':>6} {'l3_T':>5} {'T3':>6} {'share1_T':>8} {'share1_pg':>9} {'pg/TESS depth':>13} {'(BP-RP) shift vs 2-star':>8}")
for T1 in (6500, 7500, 8500, 9500):
    # solve T2 for the TESS ratio
    Ts = np.linspace(3000, T1, 3000)
    r = np.array([band(t, *B['T']) / band(T1, *B['T']) for t in Ts]); T2 = Ts[np.argmin(abs(r - J_T))]
    base, fl = shares(T1, T2)
    col0 = -2.5 * log10(sum(fl['BP']) / sum(fl['RP']))
    for l3, T3 in [(0, None), (0.3, 4500), (0.3, 6000), (0.3, 8000), (0.4, 4500)]:
        sh, fl = shares(T1, T2, T3, l3) if T3 else shares(T1, T2)
        col = -2.5 * log10(sum(fl['BP']) / sum(fl['RP']))
        print(f"{T1:6d} {T2:6.0f} {l3:5.2f} {T3 or 0:6d} {sh['T']:8.3f} {sh['pg']:9.3f} {sh['pg']/sh['T']:13.2f} {col-col0:+8.3f}")
