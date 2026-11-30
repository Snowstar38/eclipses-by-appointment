"""A47 in TESS sector 106 (2026), a sealed test of its fast apsidal motion.

Both eclipses fall in sector 106 (one total, one annular), which has no light-curve product yet; they are timed on
SPOC full-frame images with timing/ffi_times.py's cutouts and barycentric handling, then fitted with the sector-69
eclipse model of masses/a47_light_curve.py (time shift, a quadratic baseline and extra light free, as for its SAP
and QLP times). Before the new times are used, the seven earlier times (masses/a47-eclipse-times.csv) forecast
the sector-106 total-to-annular interval two ways: the measured drift (a line through the three earlier
intervals) and general relativity plus tides at pseudo-synchronous rotation from the sector-69 interval. Then all
intervals are refitted.
Needs numpy, scipy, astropy, pandas, tess-point; network. Run from the repository root:
python3 reviews/duet-findings/masses/a47_s106.py   (print to masses/a47-s106-output.txt; writes masses/a47-s106-times.csv)"""
import os, sys
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
from scipy.optimize import least_squares
sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_times as F  # noqa: E402

src = open('reviews/duet-findings/masses/a47_light_curve.py').read()
src = src.split('# eclipse times with the sector-69 model as template')[0]
src = src.replace("print(", "(lambda *a, **k: None)(")                 # the shape fit, silent
exec(src)

tg = np.linspace(3185, 3205, 400001); fg = seg_model(p0, dict(s=69, t=tg), cad=1e-3)
ref = {}
for k, (lo, hi) in {'long': (3188, 3192), 'short': (3197, 3201)}.items():
    m = (tg > lo) & (tg < hi) & (fg < 1 - 1e-6); ref[k] = 0.5 * (tg[m].min() + tg[m].max())

ra, dec = F.acc.loc['A47', 'ra_deg'], F.acc.loc['A47', 'dec_deg']
tp = F.t2p(0, ra, dec); pos = {int(s): (int(c), int(k), cp, rp) for s, c, k, cp, rp in zip(tp[3], tp[4], tp[5], tp[6], tp[7])}
cam, ccd, cp, rp = pos[106]
PRED = [('short', 4235.518), ('long', 4250.357), ('short', 4259.623)]           # from masses/a47-eclipse-times.csv
d = F.cutout('A47', 106, cam, ccd, cp, rp, [(tc - 1.3, tc + 1.3) for _, tc in PRED])
def time_s106(Rap, poly, extra=True, show=False):
    t, bc, fl = F.photometry(d, R=Rap); tsc = t - bc; tb = tsc + F.bary(tsc, ra, dec)
    if show:
        steps = np.diff(tsc) * 86400; steps = steps[steps < 1.5 * np.median(steps)]
        print(f'A47 s106 cam {cam} ccd {ccd}: {len(t)} frames; spacecraft-time step {np.median(steps):.5f} s (spread {np.ptp(steps):.5f}); '
              f'target minus header barycentric correction {np.median((tb - t) * 86400):+.1f} s')
    out = []
    for k, tc in PRED:
        hw = 0.75 if k == 'short' else 0.95
        w = (np.abs(tb - tc) < hw) & np.isfinite(fl); tt, ff = tb[w], fl[w] / np.median(fl[w])
        if np.sum(tt < tc - 0.3) < 20 or np.sum(tt > tc + 0.3) < 20:
            if show: print(f'   {k:5s} eclipse near {tc:.2f}: not covered on both sides, skipped')
            continue
        oot = np.abs(tt - tc) > (0.45 if k == 'short' else 0.7)
        fe = np.full_like(ff, 1.4826 * np.median(np.abs(np.diff(ff))) / np.sqrt(2))
        n = np.round((tc - ref[k]) / P)
        def res(q):
            mo = seg_model(p0, dict(s=69, t=tt - q[0] * 1e-3 - n * P), cad=200 / 60); x = tt - tc
            A = np.vstack([mo * x ** j for j in range(poly + 1)] + ([np.ones_like(mo)] if extra else [])).T
            cf, *_ = np.linalg.lstsq(A / fe[:, None], ff / fe, rcond=None); return (ff - A @ cf) / fe
        g = np.arange(-60, 60.1, 0.5) + (tc - ref[k] - n * P) * 1e3; g0 = g[np.argmin([np.sum(res([x]) ** 2) for x in g])]
        r = least_squares(res, [g0], diff_step=1e-3); x0 = r.x[0]; h = 0.05
        c0_, cpl, cmi = (np.sum(res([x0 + dd]) ** 2) for dd in (0, h, -h)); curv = (cpl + cmi - 2 * c0_) / h ** 2
        chi = c0_ / (len(tt) - 5); er = 1e-3 * np.sqrt(2 / curv * max(chi, 1)); T = ref[k] + n * P + x0 * 1e-3
        if show:
            print(f'   {k:5s} eclipse: {len(tt)} frames ({int(np.sum(~oot))} in eclipse), depth {1 - ff.min():.3f}, '
                  f'time {T:.6f} +- {er * 86400:.1f} s (chi2/n {chi:.2f}; frame noise {fe[0] * 1e3:.2f} ppt)')
        out.append((k, T, er, chi))
    return out


rows = []
for k, T, er, chi in time_s106(2.5, 2, show=True):
    rows.append(dict(sector=106, eclipse=('long (annular, conjunction B)' if k == 'long' else 'short (total, conjunction A)'),
                     product='SPOC FFI 2.5-pixel aperture', bjd_tdb_minus_2457000=round(T, 6), err_s=round(er * 86400, 1), chi2_per_point=round(chi, 2)))
base = {(r_[0], round(r_[1])): r_[1] for r_ in time_s106(2.5, 2)}
bs, bl = base[('short', 4236)], base[('long', 4250)]
print('   systematics (aperture radius in pixels, baseline order, extra light): interval and times minus the adopted ones (s)')
for Rap, poly, ex in ((1.5, 2, True), (3.5, 2, True), (2.5, 1, True), (2.5, 2, False), (2.5, 3, True)):
    v = {(r_[0], round(r_[1])): r_[1] for r_ in time_s106(Rap, poly, ex)}; vs, vl = v[('short', 4236)], v[('long', 4250)]
    print(f'      R {Rap}, order {poly}, extra light {"free" if ex else "none"}: first short {(vs - bs) * 86400:+.1f}, '
          f'long {(vl - bl) * 86400:+.1f}, interval {((vl - vs) - (bl - bs)) * 86400:+.1f}')
new = pd.DataFrame(rows); new.to_csv('reviews/duet-findings/masses/a47-s106-times.csv', index=False)

# does the eclipse length change? each s106 eclipse refitted with the template stretched in time about its middle
t, bc, fl = F.photometry(d, R=2.5); tsc = t - bc; tb = tsc + F.bary(tsc, ra, dec)
print('   eclipse length, s106 against the s69 model (stretch 1 = same length; a third body that tilts the orbit changes it):')
for k, tc in PRED:
    hw = 0.75 if k == 'short' else 0.95
    w = (np.abs(tb - tc) < hw) & np.isfinite(fl); tt, ff = tb[w], fl[w] / np.median(fl[w])
    if np.sum(tt < tc - 0.3) < 20 or np.sum(tt > tc + 0.3) < 20:
        continue
    fe = np.full_like(ff, 1.4826 * np.median(np.abs(np.diff(ff))) / np.sqrt(2)); n = np.round((tc - ref[k]) / P)
    def res2(q):
        Tm = ref[k] + n * P + q[0] * 1e-3
        mo = seg_model(p0, dict(s=69, t=ref[k] + (tt - Tm) / q[1]), cad=200 / 60 / q[1]); x = tt - tc
        A = np.vstack([mo, mo * x, mo * x ** 2, np.ones_like(mo)]).T
        cf, *_ = np.linalg.lstsq(A / fe[:, None], ff / fe, rcond=None); return (ff - A @ cf) / fe
    T0 = [r_[1] for r_ in time_s106(2.5, 2) if r_[0] == k and abs(r_[1] - tc) < 0.5][0]
    r = least_squares(res2, [(T0 - ref[k] - n * P) * 1e3, 1.0], diff_step=[1e-3, 1e-5])
    cov = np.linalg.pinv(r.jac.T @ r.jac) * max(1, np.sum(r.fun ** 2) / (len(tt) - 6))
    print(f'      {k:5s}: stretch {r.x[1]:.5f} +- {np.sqrt(cov[1, 1]):.5f} (a {abs(r.x[1] - 1) * 1e3 * (6.9 if k == "short" else 16.0) * 60 / 1e3:.1f}-min change in a {"6.9" if k == "short" else "16"}-h eclipse); time {(r.x[0] * 1e-3 + ref[k] + n * P - T0) * 86400:+.1f} s from the fixed-length fit')

old = pd.read_csv('reviews/duet-findings/masses/a47-eclipse-times.csv')
def intervals(R):
    """one interval for each short eclipse with a long one in its sector: (long - short) mod P"""
    out = []
    for s in sorted(R.sector.unique()):
        g = R[R.sector == s]; L_ = g[g.eclipse.str.startswith('long')]
        if len(L_) == 0: continue
        tl = L_.iloc[0]
        for _, ts in g[g.eclipse.str.startswith('short')].iterrows():
            out.append((s, ts.bjd_tdb_minus_2457000, ((tl.bjd_tdb_minus_2457000 - ts.bjd_tdb_minus_2457000) % P) * 86400, np.hypot(ts.err_s, tl.err_s)))
    return out
iv = intervals(old); t0 = iv[0][1]
E = np.array([np.round((v[1] - t0) / P) for v in iv]); I = np.array([v[2] for v in iv]); eI = np.array([v[3] for v in iv])
X = np.vstack([np.ones_like(E), E]).T; W = 1 / eI ** 2; C = np.linalg.inv(X.T @ (X * W[:, None])); c = C @ X.T @ (W * I)
n106s = intervals(new)
E106 = np.mean([np.round((v[1] - t0) / P) for v in n106s])
Is = np.array([v[2] for v in n106s]) - c[1] * (np.array([np.round((v[1] - t0) / P) for v in n106s]) - E106)   # to the mean cycle at the measured rate
eL = float(new[new.eclipse.str.startswith('long')].err_s.iloc[0]); eS = new[new.eclipse.str.startswith('short')].err_s.values
n106 = (106, t0 + E106 * P, float(Is.mean()), float(np.sqrt(eL ** 2 + np.sum(eS ** 2) / len(eS) ** 2)))   # the intervals share the long eclipse
print('s106 intervals: ' + ', '.join(f'{v[2]:.0f} +- {v[3]:.0f} (short eclipse {v[1]:.3f})' for v in n106s) + f'; combined at their mean cycle {n106[2]:.0f} +- {n106[3]:.0f}')

f_lin = c[0] + c[1] * E106; ef_lin = np.sqrt(np.array([1, E106]) @ C @ np.array([1, E106]))
w = np.radians(68.1); dIdw = dinterval_dw(e, w, P, 'A') * 86400
R2, R1 = p0[2] * asini, p0[3] * asini
rates = [dIdw * (dw_gr(P, Mc1, Mc2, e) + dw_tide(P, Mc1, Mc2, R1, R2, e, k2)) for k2 in (0.002, 0.006)]
i69 = [v for v in iv if v[0] == 69][0]; E69 = np.round((i69[1] - t0) / P)
f_gr = [i69[2] + r * (E106 - E69) for r in rates]
print(f'\nshort-to-long interval (s): ' + ', '.join(f's{v[0]} {v[2]:.0f} +- {v[3]:.0f}' for v in iv) + f'; s106 measured {n106[2]:.0f} +- {n106[3]:.0f}')
print(f'forecast for s106 ({int(E106 - E69)} cycles after s69):')
print(f'   measured drift ({c[1]:+.2f} s per cycle, from s2, s29, s69): {f_lin:.0f} +- {ef_lin:.0f} s; measured minus forecast {n106[2] - f_lin:+.0f} +- {np.hypot(n106[3], ef_lin):.0f} s')
print(f'   GR plus tides ({rates[0]:+.2f} to {rates[1]:+.2f} s per cycle) from s69: {min(f_gr):.0f} to {max(f_gr):.0f} +- {i69[3]:.0f} s; measured minus forecast '
      f'{n106[2] - max(f_gr):+.0f} to {n106[2] - min(f_gr):+.0f} +- {np.hypot(n106[3], i69[3]):.0f} s')
iv2 = iv + [n106]
E2 = np.array([np.round((v[1] - t0) / P) for v in iv2]); I2 = np.array([v[2] for v in iv2]); e2 = np.array([v[3] for v in iv2])
X2 = np.vstack([np.ones_like(E2), E2]).T; W2 = 1 / e2 ** 2; C2 = np.linalg.inv(X2.T @ (X2 * W2[:, None])); c2 = C2 @ X2.T @ (W2 * I2)
chi2 = np.sum(((I2 - X2 @ c2) / e2) ** 2); gr0 = dIdw * dw_gr(P, Mc1, Mc2, e)
print(f'all four intervals: {c2[1]:+.2f} +- {np.sqrt(C2[1, 1]):.2f} s per cycle over {int(E2[-1])} cycles (chi2 {chi2:.1f} for 2); '
      f'{c2[1] / gr0:.2f} times GR alone ({gr0:+.2f}); excess over GR plus tides {(abs(c2[1]) - abs(rates[1])) / np.sqrt(C2[1, 1]):.1f} to {(abs(c2[1]) - abs(rates[0])) / np.sqrt(C2[1, 1]):.1f} sigma')
L = pd.concat([old, new]); L = L[L.eclipse.str.startswith('long')]
Tl = L.bjd_tdb_minus_2457000.values; sl = L.err_s.values / 86400; El = np.round((Tl - Tl[0]) / P)
Xl = np.vstack([np.ones_like(El), El]).T; Wl = 1 / sl ** 2; cl_ = np.linalg.inv(Xl.T @ (Xl * Wl[:, None])) @ Xl.T @ (Wl * Tl)
Xq = np.vstack([np.ones_like(E2), E2, E2 ** 2]).T; Cq = np.linalg.inv(Xq.T @ (Xq * W2[:, None])); cq = Cq @ Xq.T @ (W2 * I2)
print('rate between neighbouring intervals (s per cycle): ' + ', '.join(f's{iv2[j][0]}-s{iv2[j + 1][0]} {(I2[j + 1] - I2[j]) / (E2[j + 1] - E2[j]):+.2f} +- {np.hypot(e2[j], e2[j + 1]) / (E2[j + 1] - E2[j]):.2f}' for j in range(len(iv2) - 1)))
print(f'quadratic in cycle: curvature {cq[2]:+.5f} +- {np.sqrt(Cq[2, 2]):.5f} s per cycle^2 (chi2 {np.sum(((I2 - Xq @ cq) / e2) ** 2):.2f} for 1); the rate goes from {cq[1]:+.2f} at s2 to {cq[1] + 2 * cq[2] * E2[-1]:+.2f} at s106')
k3 = [1, 2, 3]; X3 = X2[k3]; C3 = np.linalg.inv(X3.T @ (X3 * W2[k3][:, None])); c3 = C3 @ X3.T @ (W2[k3] * I2[k3])
print(f'one rate through s29, s69 and s106 only: chi2 {np.sum(((I2[k3] - X3 @ c3) / e2[k3]) ** 2):.1f} for 1')
print('annular eclipses 2018-2026 on one period: ' + f'{cl_[1]:.6f} d; residuals ' + ', '.join(f'{v:+.0f}' for v in (Tl - Xl @ cl_) * 86400) + ' s')
