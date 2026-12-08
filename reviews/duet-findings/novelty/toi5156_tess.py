"""TOI-5156.01 (TIC 468889418) in its TESS light curves: are the 1.3 ppt dips the steady, grazing occultation of
Gaia's M-dwarf companion at conjunction B, with nothing at conjunction A?
Every SPOC / TESS-SPOC / QLP light curve on MAST's public bucket through sector 110 (one per sector, helpers in
novelty/dr4_eb_period_check.py and yield/tess_gaia_fold.py). Each event at the TOI ephemeris (BTJD 3221.0385 +
22.8524131 E) gets a depth from a 2.0-h box against the surrounding 0.5 d; the stacked event is fitted with a
symmetric trapezoid (total duration T14, flat-bottom fraction); the depth limit at Gaia's conjunction A is taken
over its 68% range from Gaia's SB1 elements. Needs numpy, pandas, astropy, scipy. Run from the repository root;
prints to reviews/duet-findings/novelty/toi5156-tess-output.txt."""
import importlib.util
import numpy as np
from scipy.optimize import least_squares

def mod(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
chk = mod('chk', 'reviews/duet-findings/novelty/dr4_eb_period_check.py'); tgf = chk.tgf

TIC, T0, P = 468889418, 3221.038488, 22.8524131
# Gaia DR3 SB1 (main-search Gaia rows): P, e, omega, T_p (days from 2016.0 = BTJD -389)
GP, GE, GW, GTP = 22.85312048859727, 0.2817640068918199, 241.74409384818983, -2.818088086283395
GPe, GEe, GWe, GTPe = 0.01705994, 0.045829352, 6.291051, 0.40616912

t, y, used = chk.lightcurve(TIC)
print(f'TIC {TIC}: sectors {used} ({len(t)} points), rms {1e3 * 1.4826 * np.median(np.abs(y - np.median(y))):.2f} ppt')

def box(tc, half=1.0 / 24, ref=0.5):
    i = np.abs(t - tc) < half; o = (np.abs(t - tc) > 1.5 * half) & (np.abs(t - tc) < ref)
    if i.sum() < 5 or o.sum() < 10:
        return None
    d = np.median(y[o]) - np.mean(y[i]); s = 1.4826 * np.median(np.abs(y[o] - np.median(y[o]))) / np.sqrt(i.sum())
    return d, s, i.sum()

print('\nEvents at the TOI ephemeris (2.0-h box):')
ev = []
for n in range(int(np.floor((t.min() - T0) / P)), int(np.ceil((t.max() - T0) / P)) + 1):
    tc = T0 + n * P; r = box(tc)
    if r:
        ev.append((n, tc) + r); print(f'  E {n:4d}  BTJD {tc:9.3f}  depth {1e3 * r[0]:5.2f} +- {1e3 * r[1]:4.2f} ppt  ({r[2]} pts)')
ev = np.array(ev); d, s = ev[:, 2], ev[:, 3]
w = 1 / s ** 2; mean = np.sum(w * d) / w.sum(); chi2 = np.sum(((d - mean) / s) ** 2)
print(f'  weighted mean {1e3 * mean:.2f} +- {1e3 / np.sqrt(w.sum()):.2f} ppt; chi2 {chi2:.1f} for {len(d) - 1} dof (steady depth?)')
odd, even = ev[ev[:, 0] % 2 == 1], ev[ev[:, 0] % 2 == 0]
for lab, e_ in (('odd', odd), ('even', even)):
    if len(e_):
        ww = 1 / e_[:, 3] ** 2; print(f'  {lab:4s}: {1e3 * np.sum(ww * e_[:, 2]) / ww.sum():.2f} +- {1e3 / np.sqrt(ww.sum()):.2f} ppt ({len(e_)} events)')

# stacked shape: symmetric trapezoid
ph = ((t - T0) / P + 0.5) % 1 - 0.5; x = ph * P * 24  # hours from mid-event
k = np.abs(x) < 6
def trap(p, xx):
    dep, T14, f, c = p; T23 = f * T14; a = np.abs(xx - c)
    m = np.where(a <= T23 / 2, 1.0, np.where(a >= T14 / 2, 0.0, (T14 / 2 - a) / max((T14 - T23) / 2, 1e-6)))
    return -dep * m
base = np.median(y[k & (np.abs(x) > 3)]); yy = y[k] - base; sig = 1.4826 * np.median(np.abs(yy - np.median(yy)))
best = None
for f0 in (0.0, 0.3, 0.6, 0.9):
    r = least_squares(lambda p: (yy - trap(p, x[k])) / sig, [1.3e-3, 2.0, f0, 0.0],
                      bounds=([0, 0.3, 0, -1], [0.01, 8, 0.99, 1]))
    if best is None or r.cost < best.cost:
        best = r
J = best.jac; cov = np.linalg.inv(J.T @ J) * (2 * best.cost / (k.sum() - 4)); err = np.sqrt(np.diag(cov))
dep, T14, f, c = best.x
print(f'\nStacked trapezoid ({k.sum()} points within 6 h): depth {1e3 * dep:.2f} +- {1e3 * err[0]:.2f} ppt, T14 {T14:.2f} +- {err[1]:.2f} h,'
      f' flat-bottom fraction {f:.2f} +- {err[2]:.2f}, centre {60 * c:+.1f} +- {60 * err[3]:.1f} min')
for f_fix in (0.0, 0.7):
    r = least_squares(lambda p: (yy - trap([p[0], p[1], f_fix, p[2]], x[k])) / sig, [1.3e-3, 2.0, 0.0], bounds=([0, 0.3, -1], [0.01, 8, 1]))
    print(f'  flat-bottom fraction fixed at {f_fix:.1f}: chi2 - best = {2 * (r.cost - best.cost):.1f}')

# conjunction A, from Gaia's elements with their errors
rng = np.random.default_rng(3); n = 4000
Pp = GP + GPe * rng.standard_normal(n); ee = np.clip(GE + GEe * rng.standard_normal(n), 0, 0.9)
ww_ = np.radians(GW + GWe * rng.standard_normal(n)); tp = GTP + 389 + GTPe * rng.standard_normal(n)
cA, cB = tgf.conj(Pp, ee, ww_, tp, 'A'), tgf.conj(Pp, ee, ww_, tp, 'B')
dAB = ((cA - cB) % GP)
lo, md, hi = np.percentile(dAB, [16, 50, 84])
print(f'\nGaia: conjunction A falls {md:.2f} d (68%: {lo:.2f}-{hi:.2f}) after B; B at the TOI epoch is'
      f' {(((T0 - np.median(cB)) / GP + 0.5) % 1 - 0.5) * GP:+.2f} d from Gaia\'s nominal B')
grid = np.arange(lo - 0.3, hi + 0.3, 0.02); deps = []
for off in grid:
    vals = [box(T0 + nn * P + off) for nn in range(-40, 60)]
    vals = [v for v in vals if v]
    if len(vals) >= 2:
        dd = np.array([v[0] for v in vals]); ss = np.array([v[1] for v in vals]); wv = 1 / ss ** 2
        deps.append((off, np.sum(wv * dd) / wv.sum(), 1 / np.sqrt(wv.sum()), len(vals)))
deps = np.array(deps)
j = np.argmax(deps[:, 1] / deps[:, 2])
print(f'  2.0-h boxes stepped over B + {lo - 0.3:.2f} to {hi + 0.3:.2f} d ({len(deps)} offsets, each stacking 2+ events):'
      f' deepest {1e3 * deps[j, 1]:.2f} +- {1e3 * deps[j, 2]:.2f} ppt at B + {deps[j, 0]:.2f} d; median error {1e3 * np.median(deps[:, 2]):.2f} ppt;'
      f' {np.sum(deps[:, 1] / deps[:, 2] > 3)} offsets above 3 sigma')
