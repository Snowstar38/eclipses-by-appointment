"""TESS's own test of single_eclipses.py's periods: for every row with a period, the eclipses it puts inside TESS sectors other than the reference one (QLP to sector 98, image cubes after), and the row's second eclipses, each timed with a trapezoid.
The periods come from SPHEREx, NEOWISE and ZTF with one TESS eclipse, so any other TESS eclipse is unused light.  Writes tess-test.csv.
Run from the repository root:  python3 reviews/duet-findings/spherex/tess_test.py > reviews/duet-findings/spherex/tess-test-output.txt   (after single_eclipses.py solve; needs tess-point)
With the word uncounted: the same for uncounted.py's stars, uncounted-tess.csv"""
import os, sys; os.environ['OMP_NUM_THREADS'] = '1'; KIND = 'uncounted' if 'uncounted' in sys.argv else 'single-eclipses'; sys.argv = sys.argv[:1]
D = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [D + '/../' + q for q in ('host-table', 'long-orbits', 'timing', 'ffi-pixels', 'novelty', 'triples')]
import numpy as np, pandas as pd, gaia_only_periods as G, cube_light as C
from scipy.optimize import least_squares
from concurrent.futures import ProcessPoolExecutor
z = pd.read_csv(D + f'/{KIND}.csv'); z = z[z.clear | (z.gain > 50)].set_index('row_id'); H = pd.read_csv(D + '/../host-table/gaia-only-periods.csv').set_index('row_id'); T = pd.read_csv('catalogue/systems-table.csv', low_memory=False).set_index('row_id')
if KIND == 'uncounted': H = pd.read_csv(D + '/uncounted-stars.csv').set_index('row_id'); T = H.rename(columns=dict(ra='ra_deg', dec='dec_deg'))
CUBE = range(99, 112)


def sectors(r):
    from tess_stars2px import tess_stars2px_function_entry as X
    return sorted({int(v) for v in X(0, T.ra_deg[r], T.dec_deg[r])[3]})


def cube(j):
    try: return j[0], C.one(j)
    except Exception as e: return j[0], None


def qlp(r): return r, G.light(int(H.tic[r]), T.ra_deg[r], T.dec_deg[r])


def middle(t, y, c, Th):
    """Middle, its error and the depth of the dip near c: a trapezoid on a sloping line, begun at the dip's lowest point, so that an eclipse cut by a gap is timed from what is left of it."""
    k = np.abs(t - c) < 1.5 * Th; t, y = t[k], y[k] / np.median(y[k]); i = np.abs(t - c) < .5 * Th; j = np.flatnonzero(i)[np.argsort(y[i])[:5]]; c1 = np.median(t[j]); tr = lambda v: v[4] + v[5] * (t - c1) - v[1] * np.clip((v[2] / 2 - np.abs(t - v[0])) / (v[2] / 2 * v[3]), 0, 1)
    f = min((least_squares(lambda v: tr(v) - y, [c1, 1 - y[j].mean(), w * Th, g, 1, 0], bounds=([c1 - Th, 0, .3 * Th, .1, .5, -1], [c1 + Th, 1, 1.6 * Th, 1, 1.5, 1]), loss='soft_l1', f_scale=.004) for w in (.7, 1) for g in (.5, .95)), key=lambda q: q.cost)
    r = tr(f.x) - y; e = np.sqrt(np.linalg.pinv(f.jac.T @ f.jac)[0, 0]) * max(1.4826 * np.median(np.abs(r)), 5e-4); return f.x[0], np.hypot(e, 5e-4), f.x[1]


def main():
    J = [(r, int(H.tic[r]), T.ra_deg[r], T.dec_deg[r], s) for r in z.index for s in sectors(r) if s in CUBE]; O = []
    with ProcessPoolExecutor(8) as ex: L = dict(ex.map(qlp, z.index)); [L[r].append(v) for r, v in ex.map(cube, J) if v]
    for r in z.index:
        q = z.loc[r]; Th = q.T_h / 24; K = [('primary', q['T0'])]; K += [('second', q.T2)] if q.T2 == q.T2 else []
        for s, t, y in sorted(L[r], key=lambda v: v[0]):
            for kind, c0 in K:
                for n in range(int(np.floor((t[0] - c0) / q.P)), int(np.ceil((t[-1] - c0) / q.P)) + 1):
                    c = c0 + n * q.P; d, cov = G.dip(t, y, c, Th)
                    if not cov or not t[0] < c < t[-1]: continue
                    m = middle(t, y, c, Th) if d > .02 else (np.nan, np.nan, d); O.append(dict(row_id=r, P=q.P, clear=q.clear, kind=kind, sector=s, cycle=n, foretold=c, foretold_err_d=abs(n) * q.P_err, dip=d, middle=m[0], middle_err=m[1], depth=m[2], early_or_late_min=(m[0] - c) * 1440))
    o = pd.DataFrame(O); o.round(5).to_csv(D + ('/tess-test.csv' if KIND != 'uncounted' else '/uncounted-tess.csv'), index=False); pd.set_option('display.width', 250); x = o[o.cycle != 0]; print(x.round(4).to_string(index=False)); print()
    for r, g in o.groupby('row_id'):
        g = g[np.isfinite(g.middle)]
        if (g.cycle != 0).any():
            A = np.column_stack([g.cycle] + [(g.kind == k).astype(float) for k in g.kind.unique()]); w = 1 / np.hypot(g.middle_err, .001).values; b = np.linalg.lstsq(A * w[:, None], g.middle.values * w, rcond=None)[0]; cv = np.linalg.inv((A * w[:, None]).T @ (A * w[:, None])); rs = (g.middle.values - A @ b) * 1440
            print(f"{r}: period from TESS alone {b[0]:.5f} +- {cv[0, 0] ** .5:.5f} d (single_eclipses.py: {z.P[r]:.5f} +- {z.P_err[r]:.5f}), {len(g)} eclipses, middles", dict(zip(g.kind.unique(), b[1:].round(4))), 'residuals min', rs.round(1))

    if KIND == 'single-eclipses': figure(L, o)


def figure(L, o):
    """tess-test.png: three of the eclipses TESS had not been asked about, on the time foretold"""
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from datetime import datetime, timedelta
    plt.rcParams.update({'font.size': 11, 'text.color': '#0b0b0b', 'axes.labelcolor': '#52514e', 'xtick.color': '#52514e', 'ytick.color': '#52514e'}); fig, ax = plt.subplots(1, 3, figsize=(12, 4.2), sharey=True, facecolor='#fcfcfb')
    for a, (r, s) in zip(ax, (('R4744', 109), ('R4729', 108), ('R4699', 40))):
        q = o[(o.row_id == r) & (o.sector == s)].iloc[0]; c = q.foretold; t, y = [v[1:] for v in L[r] if v[0] == s][0]; k = np.abs(t - c) < 1.25; base = np.median(y[k]); y = y / base; k &= y > .5; a.axvspan(-max(q.foretold_err_d, .012), max(q.foretold_err_d, .012), color='#eda100', alpha=.35, lw=0); a.plot(t[k] - c, 100 * y[k], 'o', ms=4.5, color='#2a78d6', mec='#fcfcfb', mew=.6)
        day = datetime(2000, 1, 1, 12) + timedelta(days=c + 2457000 - 2451545); off = abs(q.cycle * (z.gaia[r] - z.P[r])); a.set_title(f"{r}, {day.day} {day:%B %Y}", loc='left', fontsize=12); a.text(.02, .05, f'the table is\n{off:.1f} days off', transform=a.transAxes, color='#52514e'); a.set_facecolor('#fcfcfb'); a.grid(axis='y', color='#e4e3df', lw=.7); a.set_axisbelow(True); [a.spines[w].set_visible(False) for w in ('top', 'right', 'left')]; a.tick_params(length=0); a.set_xlabel('days from the time foretold')
    ax[0].set_ylabel("star's light (%)"); ax[0].text(.06, 104, 'foretold', color='#8a5d00'); ax[0].set_ylim(55, 108); fig.tight_layout(); fig.savefig(D + '/tess-test.png', dpi=110)


if __name__ == '__main__': main()
