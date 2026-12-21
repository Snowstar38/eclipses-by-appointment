"""A168 (HD 259137, TIC 234880209): do its eclipse times keep one period?

Sector means of the primary times in sectors 6, 33 (SPOC 2-min) and 87 (QLP), measured as in the ETV sweeps
(etv_sweep_band10.one, i.e. ruwe_all_sectors per target; the same numbers as etv-sweep-short-sectors.csv), and sector
111's camera-1 primaries timed on the single full-frame images (paper-text/s111-table-a1b.csv). Each sector mean sits at
its mean cycle. A line and a parabola in cycle number are fitted with the stated errors; the line through the first
three is carried to sector 111.

Run from the repository root (network; numpy, pandas, astropy, tess-point). Writes a168-timing-output.txt here."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
import etv_sweep_band10 as B
OUT = []
def P_(s=''): print(s, flush=True); OUT.append(str(s))
t = pd.read_csv('catalogue/systems-table.csv', dtype=object); r = t[t.row_id == 'A168'].iloc[0].astype(object)
for c in ('eclipse_period_d', 'primary_depth_ppt', 'tess_mag', 'ra_deg', 'dec_deg'): r[c] = float(r[c])
r['sectors'] = [6, 33, 87]
_, (small, eph, nev), _ = B.one(r); sm = small[small.kind == 'pri']
N = list((sm.btjd.values - eph['t0']) / eph['P']); T = list(eph['t0'] + np.array(N) * eph['P'] + sm.oc_min.values / 1440)
E = list(sm.err_min.values / 1440); lab = [f's{int(s)}' for s in sm.sector]
s = pd.read_csv('reviews/duet-findings/paper-text/s111-table-a1b.csv'); s = s[s.label == 'A168']
n1 = np.round((s.t_btjd.values - eph['t0']) / eph['P']); o1 = s.t_btjd.values - eph['t0'] - n1 * eph['P']; w1 = 1 / (s.err_min.values / 1440) ** 2
P_(f'sector 111 primaries: ' + ', '.join(f'cycle {int(n)} O - C {o * 1440:+.2f} +- {1440 / np.sqrt(w):.2f} min' for n, o, w in zip(n1, o1, w1)) +
   f'; chi2 about their mean {np.sum(w1 * (o1 - np.sum(w1 * o1) / np.sum(w1)) ** 2):.2f} for {len(o1) - 1}')
nb = np.sum(w1 * n1) / np.sum(w1); N.append(nb); T.append(eph['t0'] + nb * eph['P'] + np.sum(w1 * o1) / np.sum(w1))
E.append(1 / np.sqrt(np.sum(w1))); lab.append('s111')
N, T, E = map(np.array, (N, T, E)); W = 1 / E ** 2
P_(f'A168 primaries: ' + ', '.join(f'{l} BTJD {x:.5f} +- {e * 1440:.2f} min (cycle {n:.2f})' for l, x, e, n in zip(lab, T, E, N)))
for deg, name in ((1, 'line'), (2, 'parabola')):
    X = np.vander(N, deg + 1); C = np.linalg.inv(X.T @ (X * W[:, None])); c = C @ X.T @ (W * T); res = T - X @ c
    P_(f'{name}: chi2 {np.sum(res ** 2 * W):.2f} for {len(T) - deg - 1}; residuals {", ".join(f"{v * 1440:+.2f}" for v in res)} min' +
       (f'; quadratic term {c[0]:.3g} +- {np.sqrt(C[0, 0]):.2g} d per cycle^2, dP/dt {2 * c[0] / c[1] * 86400 * 365.25:+.2f} +- '
        f'{2 * np.sqrt(C[0, 0]) / c[1] * 86400 * 365.25:.2f} s per year' if deg == 2 else f'; P {c[0]:.7f}'))
X = np.vander(N[:3], 2); C = np.linalg.inv(X.T @ (X * W[:3, None])); c = C @ X.T @ (W[:3] * T[:3]); res = T[:3] - X @ c
chi = np.sum(res ** 2 * W[:3]); x = np.array([N[3], 1]); ep = np.sqrt(x @ C @ x) * max(1, np.sqrt(chi))
P_(f'line through s6, s33, s87 (chi2 {chi:.1f} for 1): P {c[0]:.7f}; s111 at {(T[3] - x @ c) * 1440:+.2f} min, error {np.hypot(ep, E[3]) * 1440:.2f} '
   f'(the line\'s error scaled by sqrt(chi2))')
open('reviews/duet-findings/timing/a168-timing-output.txt', 'w').write('\n'.join(OUT) + '\n')
