"""Expected apsidal motion (general relativity + tides) against the timing hints the Supplement reports.
For each system: the GR advance per cycle, 6 pi G M / (c^2 a (1 - e^2)); the classical tidal term,
2 pi sum_j k2_j (R_j/a)^5 [15 f(e) m_other/m_j + g(e) (1 + m_other/m_j) (Omega_j/n)^2], with
f(e) = (1 + 3e^2/2 + e^4/8)/(1 - e^2)^5, g(e) = (1 - e^2)^-2 and pseudo-synchronous rotation (Hut 1981);
and the change this makes, on an edge-on Keplerian orbit, in the interval from the primary to the secondary
eclipse (d(dt)/d(omega), computed exactly), which is what the Supplement's hints measure.
Parameters are those the Supplement entries give (Gaia's e and omega where the entry uses them); k2 spans
0.002-0.006 (late-F to G stars, main sequence to slightly evolved), and radii span the entry's range.
Run from the repository root: python3 reviews/duet-findings/timing/apsidal_rates.py
"""
import numpy as np
GM_C2_RSUN = 1.4766 / 695700.0          # G Msun / c^2 in solar radii
def a_rsun(P, M): return 4.2084 * (M * P ** 2) ** (1 / 3)   # P in d, M in Msun
def f_e(e): return (1 + 1.5 * e ** 2 + e ** 4 / 8) / (1 - e ** 2) ** 5
def g_e(e): return 1 / (1 - e ** 2) ** 2
def pseudo_sync(e): return (1 + 7.5 * e ** 2 + 45 / 8 * e ** 4 + 5 / 16 * e ** 6) / ((1 + 3 * e ** 2 + 3 / 8 * e ** 4) * (1 - e ** 2) ** 1.5)
def dw_gr(P, M1, M2, e): return 6 * np.pi * GM_C2_RSUN * (M1 + M2) / (a_rsun(P, M1 + M2) * (1 - e ** 2))
def dw_tide(P, M1, M2, R1, R2, e, k2):
    a = a_rsun(P, M1 + M2); W2 = pseudo_sync(e) ** 2
    s = sum(k2 * (R / a) ** 5 * (15 * f_e(e) * mo / m + g_e(e) * (1 + mo / m) * W2) for R, m, mo in ((R1, M1, M2), (R2, M2, M1)))
    return 2 * np.pi * s
def t_conj(e, w, P, which):      # time from periastron of the conjunction at true anomaly 90-w (A) or 270-w (B)
    nu = (np.pi / 2 - w) if which == 'A' else (3 * np.pi / 2 - w)
    E = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(nu / 2), np.sqrt(1 + e) * np.cos(nu / 2))
    return ((E - e * np.sin(E)) / (2 * np.pi) * P) % P
def interval(e, w, P, prim):     # primary-to-secondary interval, primary at conjunction prim
    other = 'B' if prim == 'A' else 'A'
    return (t_conj(e, w, P, other) - t_conj(e, w, P, prim)) % P
def dinterval_dw(e, w, P, prim, h=1e-5): return (interval(e, w + h, P, prim) - interval(e, w - h, P, prim)) / (2 * h)
def dtprim_dw(e, w, P, prim, h=1e-5):   # shift of the primary eclipse itself relative to a fixed mean-anomaly ephemeris
    return (t_conj(e, w + h, P, prim) - t_conj(e, w - h, P, prim)) / (2 * h)

# label, P, e, omega (deg), M1, M2, R1 range, R2 range, secondary phase seen, the hint (what, value, error, unit), baseline cycles
CASES = [
 ('A47', 24.10512, 0.446, 68.1, 1.10, 1.22, (1.26, 1.26), (1.83, 1.83), 0.61564, ('interval change over 120 cycles', -8.6, 2.5, 'min'), 120),
 ('A48', 43.19607, 0.173, 0.7, 1.3, 0.78, (1.37, 1.45), (0.73, 0.77), None, ('Harvard-plate shift of the eclipse centre over 830 cycles', 228, None, 'min'), 830),
 ('A49', 28.09888, 0.0862, 356.7, 1.1, 0.50, (1.64, 1.75), (0.46, 0.49), None, ('P_B - P_A', 0.00011, 0.000041, 'd'), 65),
 ('A82', 19.605278, 0.186, 36.0, 0.908, 0.923, (1.1, 1.3), (1.1, 1.3), None, ('interval change, sector 11 to 65 (75 cycles)', -49.0, None, 'min'), 75),
 ('A83', 6.422180, 0.234, 50.0, 0.98, 1.16, (1.0, 1.2), (1.2, 1.4), 0.60080, ('P_sec - P_prim', -5e-6, 1.4e-6, 'd'), 600),
 ('A110', 22.039984, 0.0415, 349.5, 1.094, 1.255, (1.2, 1.4), (1.1, 1.3), 0.49441, ('interval slope', -0.144, 0.057, 'min/yr'), 115),
 ('A113', 23.6371, 0.30, 19.0, 1.08, 0.98, (1.8, 2.6), (1.0, 1.5), 0.681, ('interval change over 6 yr', -14.0, None, 'min'), 93),
 ('A151', 3.9158631, 0.110, 332.7, 1.19, 0.65, (2.2, 2.6), (0.55, 0.65), 0.55932, ('P_sec - P_prim', 0.46 / 86400, 0.09 / 86400, 'd'), 560),
 ('A158', 14.6202, 0.218, 264.45, 1.16, 0.65, (1.76, 1.76), (0.53, 0.53), 0.4924, ('P_sec - P_prim', 1.3 / 86400, 0.39 / 86400, 'd'), 190),
]
CPY = 365.25
if __name__ != '__main__': CASES = []
else: print(__doc__.split('\n')[0])
if __name__ == '__main__': print('A113: its entry gives only the secondary phase (e cos omega = 0.28); e = 0.30, omega = 19 deg is one solution, and the bound below scans e sin omega over -0.5..0.5.\n')
for lab, P, e, wd, M1, M2, R1s, R2s, ph2, hint, ncyc in CASES:
    w = np.radians(wd)
    prim = min(('A', 'B'), key=lambda c: abs(interval(e, w, P, c) / P - (ph2 if ph2 else 0.5 + 2 / np.pi * e * np.cos(w))))
    gr = dw_gr(P, M1, M2, e)
    tid = [dw_tide(P, M1, M2, R1, R2, e, k2) for R1 in R1s for R2 in R2s for k2 in (0.002, 0.006)]
    lo, hi = gr + min(tid), gr + max(tid)
    dI = dinterval_dw(e, w, P, prim)          # d(interval)/d(omega), days per radian
    dP_lo, dP_hi = sorted((dI * lo, dI * hi))  # P_sec - P_prim, days per cycle
    what, val, err, unit = hint
    yr = lambda dw: np.degrees(dw) * CPY / P
    print(f'{lab}: P = {P} d, e = {e}, omega = {wd} deg, a = {a_rsun(P, M1 + M2):.1f} Rsun; primary at conjunction {prim}, interval {interval(e, w, P, prim) / P:.4f} P')
    print(f'   GR {gr:.2e} rad/cycle; tides {min(tid):.1e}-{max(tid):.1e}; total {yr(lo):.4f}-{yr(hi):.4f} deg/yr (U = {360 / yr(hi):.0f}-{360 / yr(lo):.0f} yr)')
    print(f'   expected P_sec - P_prim {dP_lo * 86400:+.3f} to {dP_hi * 86400:+.3f} s per cycle; interval change {dP_lo * ncyc * 1440:+.2f} to {dP_hi * ncyc * 1440:+.2f} min over {ncyc} cycles '
          f'({dP_lo * CPY / P * 1440:+.4f} to {dP_hi * CPY / P * 1440:+.4f} min/yr)')
    if lab == 'A48':
        dT = dtprim_dw(e, w, P, prim)
        print(f'   shift of one eclipse over {ncyc} cycles: {dT * lo * ncyc * 1440:+.1f} to {dT * hi * ncyc * 1440:+.1f} min')
    if lab == 'A113':
        m = 0
        for es in np.linspace(-0.5, 0.5, 201):
            ee = np.hypot(0.284, es); ww = np.arctan2(es, 0.284)
            for R1 in R1s:
                for R2 in R2s:
                    tot = dw_gr(P, M1, M2, ee) + dw_tide(P, M1, M2, R1, R2, ee, 0.006)
                    pr = min(('A', 'B'), key=lambda c: abs(interval(ee, ww, P, c) / P - 0.681))
                    m = max(m, abs(dinterval_dw(ee, ww, P, pr) * tot * ncyc * 1440))
        print(f'   largest interval change for any e sin omega in -0.5..0.5: {m:.2f} min over {ncyc} cycles')
    if unit == 'd':
        print(f'   hint: {what} = {val * 86400:+.2f}' + (f' +- {err * 86400:.2f}' if err else '') + ' s per cycle')
    else:
        print(f'   hint: {what} = {val:+g}' + (f' +- {err:g}' if err else '') + f' {unit}')
    print()
