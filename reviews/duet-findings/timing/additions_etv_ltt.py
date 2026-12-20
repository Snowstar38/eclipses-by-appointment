"""Light-travel fits for the December 19 additions whose primary eclipse times leave a line (additions_etv_sweep.py,
p < 1e-6 and not one lone sector). Data: the sweep's sector means (additions-etv-sectors.csv), errors with a 0.3 min floor
already in place. Models: a line; a parabola; a circular light-travel orbit on a grid of outer periods from 150 d to
5 times the baseline (amplitude and phase linear at each period). Eccentric orbits are not fitted: with 4-15 sector
means they follow anything. For each system: chi2 of each model, the best circular period, the semi-amplitude A, and
the mass function f(m3) = (A c)^3 / P_out^2 in solar masses (a lower bound on the tertiary for a ~2 Msun pair is listed
as m3_min_2msun). Aliases: the second-best local minimum of the period grid is listed when within dchi2 < 9.
Where QLP times both eclipses in the same sectors, n_both sectors give chi2_pri_both (primary shifts about a line)
and chi2_sep_const (secondary minus primary about a constant, n_both - 1 dof): light travel raises the first only.
Prints additions-etv-ltt-output.txt and writes additions-etv-ltt.csv.
Run from the repository root: python3 reviews/duet-findings/timing/additions_etv_ltt.py (numpy, pandas, scipy)."""
import os, math, json
import numpy as np, pandas as pd
from scipy.optimize import brentq
HERE = os.path.dirname(os.path.abspath(__file__))
R = pd.read_csv(os.path.join(HERE, 'additions-etv-sweep.csv'), dtype={'tic': str})
S = pd.read_csv(os.path.join(HERE, 'additions-etv-sectors.csv'), dtype={'tic': str}); S = S[S.oc_min.notna()]
K = R[(R.p_line < 1e-6) & ~R.lone.astype(bool)]
AU_MIN = 499.004784 / 60
SEP = json.load(open(os.path.join(HERE, 'additions-separation-sectors.json')))


def both(tic):
    """QLP sectors with both eclipses shifted (additions_separation_sectors.py): chi2 of the primary shifts about a line and of
    secondary-minus-primary about a constant (0.3 min floor). Light travel moves the first and not the second."""
    if tic not in SEP: return 0, np.nan, np.nan
    d = pd.DataFrame([(r['tmid'], r['p'][0] * 1440, r['p'][1] * 1440, r['s'][0] * 1440, r['s'][1] * 1440) for r in SEP[tic]], columns=['t', 'p', 'ep', 's', 'es'])
    d = d[(d.ep < 15) & (d.es < 15)]
    if len(d) < 3: return len(d), np.nan, np.nan
    x = (d.t - 3000) / 1000; e = np.hypot(d.ep, 0.3); w = e ** -2
    cp = float(np.sum((d.p - np.polyval(np.polyfit(x, d.p, 1, w=1 / e), x)) ** 2 * w))
    dd = d.s - d.p; ed = np.sqrt(d.ep ** 2 + d.es ** 2 + 0.09); wd = ed ** -2; mu = np.sum(wd * dd) / wd.sum()
    return len(d), cp, float(np.sum((dd - mu) ** 2 * wd))


def lsq(y, e, X):
    c, *_ = np.linalg.lstsq(X / e[:, None], y / e, rcond=None); return float(np.sum(((y - X @ c) / e) ** 2)), c


def m3_min(f, m12):
    if f > 90: return float("inf")
    return brentq(lambda m: m ** 3 / (m12 + m) ** 2 - f, 1e-4, 1000)


out = []
for r in K.itertuples():
    q = S[S.tic == r.tic].sort_values('btjd'); t = q.btjd.values; y = q.oc_min.values; e = q.err_min.values
    x = (t - 3000) / 1000; one = np.ones_like(x); base = np.vstack([one, x]).T
    c1, _ = lsq(y, e, base); c2, cq = lsq(y, e, np.vstack([one, x, x ** 2]).T)
    span = t.max() - t.min(); grid = np.exp(np.linspace(math.log(150), math.log(5 * span), 4000))
    chis = []
    for P in grid:
        ph = 2 * np.pi * t / P
        chis.append(lsq(y, e, np.vstack([one, x, np.sin(ph), np.cos(ph)]).T)[0])
    chis = np.array(chis); i = int(np.argmin(chis)); P = grid[i]
    ph = 2 * np.pi * t / P; cc, cf = lsq(y, e, np.vstack([one, x, np.sin(ph), np.cos(ph)]).T)
    A = math.hypot(cf[2], cf[3])                              # min
    f = (A / AU_MIN) ** 3 / (P / 365.25) ** 2
    # second local minimum
    loc = [j for j in range(1, len(chis) - 1) if chis[j] < chis[j - 1] and chis[j] < chis[j + 1] and abs(math.log(grid[j] / P)) > 0.15]
    alt = sorted(loc, key=lambda j: chis[j])[:1]
    alias = f'{grid[alt[0]]:.0f} d (dchi2 {chis[alt[0]] - cc:.1f})' if alt and chis[alt[0]] - cc < 9 else ''
    n = len(q); dof_c = n - 4
    out.append(dict(review_id=r.review_id, tic=r.tic, P=r.P, depth_ppt=r.depth_ppt, n_sectors=n, span_yr=round(span / 365.25, 2),
                    chi2_line=round(c1, 1), dof_line=n - 2, chi2_quad=round(c2, 1), dof_quad=n - 3,
                    chi2_ltt=round(cc, 1), dof_ltt=dof_c, Pout_d=round(P), A_min=round(A, 2), f_m3=f, m3_min_2msun=m3_min(f, 2.0),
                    Pout_at_edge=bool(i >= len(grid) - 5 or i <= 4), alias=alias,
                    n_both=both(r.tic)[0], chi2_pri_both=both(r.tic)[1], chi2_sep_const=both(r.tic)[2]))
O = pd.DataFrame(out)
O.to_csv(os.path.join(HERE, 'additions-etv-ltt.csv'), index=False, float_format='%.4g')
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 100)
print(f'{len(O)} systems with timing beyond a line (p < 1e-6, not one lone sector)')
cols = ['review_id', 'tic', 'P', 'n_sectors', 'span_yr', 'chi2_line', 'dof_line', 'chi2_quad', 'chi2_ltt', 'dof_ltt', 'Pout_d', 'A_min', 'f_m3', 'm3_min_2msun', 'Pout_at_edge', 'alias', 'n_both', 'chi2_pri_both', 'chi2_sep_const']
print(O[cols].to_string(index=False, float_format=lambda v: f'{v:.3g}'))
good = O[(O.dof_ltt >= 2) & (O.chi2_ltt / O.dof_ltt.clip(lower=1) < 3) & ~O.Pout_at_edge]
print(f'\ncircular light-travel orbit within the baseline, chi2/dof < 3 with >= 2 dof: {len(good)}: ' + ', '.join(good.review_id))

# Forecasts: for the systems whose two eclipses move together or whose curve is smooth, the circular orbit's prediction at
# the middle of each coming TESS sector that tess-point lists (sector mid-times taken as BTJD 4358 + 27.3 (s - 110)),
# against the line alone; both relative to the line fitted with the orbit.
try:
    from tess_stars2px import tess_stars2px_function_entry as t2p
    H = pd.read_csv(os.path.join(HERE, '..', '..', '2026-12-19-dr4-adjudication', 'host-stars.csv'), encoding='utf-8-sig', dtype={'tic': str}).set_index('tic')
    print('\nForecasts (orbit minus line, min) for coming TESS sectors:')
    for r in O[O.review_id.isin(['R2087', 'R2041', 'R2461', 'R2586', 'R2466', 'R2856', 'R2734', 'R2909', 'R2549', 'R2234'])].itertuples():
        h = H.loc[r.tic]; o = t2p(int(r.tic), h.ra_deg, h.dec_deg); fut = sorted({int(s) for s in o[3] if s > 111})
        if not fut: print(f'  {r.review_id}: no TESS sector after 111 in tess-point'); continue
        q = S[S.tic == r.tic]; t = q.btjd.values; y = q.oc_min.values; e = q.err_min.values; x = (t - 3000) / 1000; one = np.ones_like(x)
        ph = 2 * np.pi * t / r.Pout_d; cc, cf = lsq(y, e, np.vstack([one, x, np.sin(ph), np.cos(ph)]).T)
        out_ = []
        for s in fut:
            tm = 4358 + 27.3 * (s - 110); p = 2 * np.pi * tm / r.Pout_d
            out_.append(f's{s} {cf[2] * np.sin(p) + cf[3] * np.cos(p):+.1f}')
        print(f'  {r.review_id} (orbit {r.Pout_d:.0f} d): ' + ', '.join(out_))
except ImportError:
    pass
