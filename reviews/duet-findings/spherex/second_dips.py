"""The other star's eclipse in the stars whose period single_eclipses.py and uncounted.py fix: SPHEREx, NEOWISE, ZTF and TESS (QLP) light folded together, and a dip of free depth sought at every phase away from the first eclipse.
Listed: 30 in chi2 or more with two separate orbits or two surveys each asking for it at 3 sigma.  Counted as found (`sure`): three separate orbits, 150 in chi2, none empty.  Control: the same light folded on periods 0.7, 1.1, 1.7 and 2.3% longer.
Run from the repository root:  python3 reviews/duet-findings/spherex/second_dips.py   (after uncounted.py; writes second-dips.csv)"""
import os, sys, glob; os.environ['OMP_NUM_THREADS'] = '1'; sys.argv = ['x']
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
import numpy as np, pandas as pd, single_eclipses as X, uncounted as U, tess_test as M
from concurrent.futures import ProcessPoolExecutor
C, O = X.C, X.O; rows = X.d.copy(); more = U.table()
a = pd.read_csv(D + '/single-eclipses.csv').set_index('row_id'); a = a[a.clear | a.index.isin(['R4686', 'R4727'])]; b = pd.read_csv(D + '/uncounted-judged.csv').set_index('row_id'); b = b[b.repeats]; Z = pd.concat([a, b])[['P', 'T0', 'T2', 'T_h', 'depth']]
tr = pd.read_csv(D + '/tess-test.csv'); FIX = dict(R4744=117.98406, R4729=85.10137, R4722=74.47392, R4699=40.56008, R3837=88.119, R4689=19.98147, T175971480=80.29714, T237769187=72.60411, T457199746=144.85908)
for k, v in FIX.items(): Z.loc[k, 'P'] = v
X.d = pd.concat([rows, more[~more.index.isin(rows.index)]]); X.R = pd.concat([X.R, pd.read_parquet(C + 'uncounted-ratio.parquet')]); X.W = pd.concat([pd.read_csv(p) for p in glob.glob(O + '*wise-*.csv')]).drop_duplicates()


def light(r):
    A = [(n, t, y, s) for n, t, y, s in X.survey(r) if len(t) > 5]; q = X.d.loc[r]; t_ = int(r[1:]) if r[0] == 'T' else int(M.H.tic[r])
    for s, t, f in M.G.light(t_, q.get('ra_deg', q.ra), q.get('dec_deg', q.dec)):
        m = pd.Series(f).rolling(145, center=True, min_periods=40).median().values; y = 1 - f / m; e = 1.4826 * np.median(np.abs(y)); k = np.isfinite(y) & (t - t[0] > .7) & (t[-1] - t > .4)
        if e < .02: A.append(('tess', t[k], y[k], np.full(k.sum(), max(e, .0015) * 3)))   # x3: neighbouring half-hours share their drifts
    return A


def fold(A, q, P):
    Th = q.T_h / 24; best = None; ph = np.arange(0, 1, Th / P / 6); ph = ph[np.abs((ph + .5) % 1 - .5) > 1.2 * Th / P]
    for w in (.6, 1., 1.6):
        N = np.zeros(len(ph)); V = N.copy()
        for nm, t, y, s in A:
            first = np.abs(((t - q['T0']) / P + .5) % 1 - .5) * P < .75 * Th; t, y, s = t[~first], y[~first], s[~first]; f = (t - q['T0']) / P % 1
            for i in range(0, len(ph), 200):
                x = np.abs((f[None] - ph[i:i + 200, None] + .5) % 1 - .5) * P / (Th * w); g = np.clip((.5 - x) / .35, 0, 1) / s ** 2; N[i:i + 200] += (g * np.clip(y, -4 * s, 1)).sum(1); V[i:i + 200] += (g * g * s * s).sum(1)
        dp = N / np.maximum(V, 1e-9); c = np.where((dp > .008) & (dp < 1.3 * q.depth), N ** 2 / np.maximum(V, 1e-9), 0)
        for j in np.argsort(-c)[:12]:
            if c[j] < 30: break
            H = []
            for nm, t, y, s in A:
                n = np.floor((t - q['T0']) / P - ph[j] + .5); x = np.abs((t - q['T0']) / P - ph[j] - n) * P / (Th * w); g = np.clip((.5 - x) / .35, 0, 1)
                for v in np.unique(n[g > .3]):
                    k = (n == v) & (g > .3); u = 1 / s[k] ** 2; o = (u * y[k]).sum() / u.sum(); e = u.sum() ** -.5; m = (u * g[k]).sum() / u.sum() * dp[j]; H.append((nm, int(v), o, e, m))
            yes = [h for h in H if h[2] > 3 * h[3] and .4 * h[4] < h[2] < 4 * dp[j]]; no = [h for h in H if h[2] < .3 * h[4] and h[4] > 4 * h[3]]
            if (len({h[1] for h in yes}) >= 2 or len({h[0] for h in yes}) >= 2) and len(yes) > 2 * len(no) and (best is None or c[j] > best[0]): best = (c[j], ph[j], dp[j], w, len(yes), len(no), len({h[1] for h in yes}), ' '.join(f'{h[0][0]}{h[1]}:{h[2]:.3f}' for h in yes[:8]))
    return best


def one(r):
    q = Z.loc[r]; A = light(r); o = []
    for k in (0, .007, .011, .017, .023):
        f = fold(A, q, q.P * (1 + k)); f and o.append(dict(row_id=r, stretch=k, P=q.P, depth=q.depth, known=(q.T2 - q['T0']) / q.P % 1, chi2=f[0], phase=f[1], dip=f[2], width=f[3], seen=f[4], empty=f[5], orbits=f[6], where=f[7]))
    return o



def show(o):
    """second-dips.png: the second eclipses found, folded"""
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; plt.rcParams.update({'font.size': 9.5, 'text.color': '#0b0b0b', 'axes.labelcolor': '#52514e', 'xtick.color': '#52514e', 'ytick.color': '#52514e'}); K = dict(tess=('#b9b7b0', '.', 'TESS'), ztf=('#2a78d6', 'o', 'ZTF'), neowise=('#eda100', 's', 'NEOWISE'), spherex=('#4a3aa7', '^', 'SPHEREx'))
    n = -(-len(o) // 5); fig, ax = plt.subplots(n, 5, figsize=(14, 2.6 * n), facecolor='#fcfcfb'); h = {}
    for a in ax.flat[len(o):]: a.axis('off')
    for a, v in zip(ax.flat, o.sort_values('chi2', ascending=False).itertuples()):
        q = Z.loc[v.row_id]; Th = q.T_h * v.width
        for nm, t, y, s in light(v.row_id): x = (((t - q['T0']) / q.P - v.phase + .5) % 1 - .5) * q.P * 24 / Th; k = (np.abs(x) < 1.6) & (s < .25 * v.dip + .02); l, = a.plot(x[k], 100 - 100 * y[k], K[nm][1], ms=4, color=K[nm][0], mec='#fcfcfb' if nm != 'tess' else K[nm][0], mew=.4); h[K[nm][2]] = l
        a.set_ylim(100 - 190 * v.dip, 100 + 60 * v.dip); a.set_title(f"{v.row_id.replace('T', 'TIC ', 1)}, phase {v.phase:.3f}", loc='left', fontsize=10); a.set_facecolor('#fcfcfb'); a.grid(axis='y', color='#e4e3df', lw=.7); a.set_axisbelow(True); [a.spines[w].set_visible(False) for w in ('top', 'right', 'left')]; a.tick_params(length=0)
    fig.supylabel('light (%)', fontsize=10, color='#52514e'); fig.supxlabel('time from the middle (eclipse lengths)', fontsize=10, color='#52514e'); fig.legend(h.values(), h.keys(), loc='upper center', ncol=4, frameon=False); fig.tight_layout(rect=(0, 0, 1, .96)); fig.savefig(D + '/second-dips.png', dpi=100)


if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: o = pd.DataFrame([v for u in ex.map(one, Z.index) for v in u])
    o['sure'] = (o.orbits >= 3) & (o.chi2 > 150) & (o.empty == 0); o.round(5).to_csv(D + '/second-dips.csv', index=False); pd.set_option('display.width', 250); r = o[o.stretch == 0]; print(len(Z), 'stars;', len(r), 'with a second dip; on four false periods each:', (o.stretch > 0).sum(), '; sure:', r.sure.sum(), 'and', (o.sure & (o.stretch > 0)).sum()); show(o[(o.stretch == 0) & (o.sure | o.known.notna())]); print(o.sort_values(['stretch', 'chi2'], ascending=[True, False]).round(3).to_string(index=False))
