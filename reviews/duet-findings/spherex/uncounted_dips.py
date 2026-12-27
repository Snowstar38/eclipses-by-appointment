"""The stars of the December 23 and December 26 reviews left uncounted for one eclipse only: time, depth and length of that eclipse, for uncounted.py.
December 26's are in its excluded.csv.  December 23's list gives a sector and a length in words, so the deepest dip of that sector is found again in QLP's light and fitted with a trapezoid (kept at 20 ppt or more).
The period's error is the 90th percentile of those Gaia gives the same review's counted stars at that length of period.
Run from the repository root:  python3 reviews/duet-findings/spherex/uncounted_dips.py   (writes uncounted-more.csv)"""
import os, sys, re; os.environ['OMP_NUM_THREADS'] = '1'; sys.argv = ['x']
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
import numpy as np, pandas as pd, healpy as hp, tess_test as M
from concurrent.futures import ProcessPoolExecutor
B1, B2 = '2026-12-23-long-appointments', '2026-12-26-wide-appointments'; dip = M.G.dip


def errors(b, P):
    e = pd.read_csv(f'reviews/{b}/host-stars.csv').period_status.astype(str).str.extract(r'at ([\d.]+) \+- ([\d.]+) d').astype(float).dropna(); return [np.quantile((e[1] / e[0] ** 2)[np.abs(np.log(e[0] / min(p, 400))) < .4], .9) * p * p for p in P]


def one(q):
    m = re.search(r'(\d+(?:\.\d+)?)[- ]h\b', q.note); O = []
    try: L = M.G.light(int(q.tic), q.ra_deg, q.dec_deg)
    except Exception: return None
    have = {s: (t, y) for s, t, y in L}; s = next((int(v) for v in re.findall(r'\bs(\d+)', q.note) if int(v) in have), None if len(have) != 1 else next(iter(have)))
    if s is None: return None
    t, y = have[s]; Th = float(m.group(1)) / 24 if m and 1 < float(m.group(1)) < 80 else None
    for T in ([Th] if Th else (.15, .25, .4, .7, 1.1)):
        u = np.arange(t[0] + .2, t[-1] - .2, T / 8); d = np.array([dip(t, y, c, T) for c in u]); k = d[:, 1] == 2
        if k.sum() < 20: continue
        d = np.where(k & (d[:, 0] < .6), d[:, 0], np.nan); n = 1.4826 * np.nanmedian(np.abs(d - np.nanmedian(d))) + 5e-4; i = int(np.nanargmax(d / n)); O.append((d[i] / n, u[i], T, d[i]))
    if not O: return None
    v, c, T, d = max(O)
    try: f = M.middle(t, y, c, Th or 1.4 * T)
    except ValueError: return None
    return dict(row_id=f'T{q.tic}', epoch=f[0], depth_ppt=1e3 * f[2], duration_h=24 * (Th or 1.4 * T), sector=s, snr=v)


if __name__ == '__main__':
    old = set(pd.read_csv(D + '/../host-table/single-eclipse-periods.csv').tic); x, w = [pd.read_csv(f'reviews/{b}/excluded.csv') for b in (B1, B2)]; x, w = [v[v.outcome.str.startswith('plaus') & ~v.tic.isin(old)].copy() for v in (x, w)]
    x['ra_deg'], x['dec_deg'] = hp.pix2ang(4096, x.gaia_dr4.astype('int64').values >> 35, nest=True, lonlat=True)
    with ProcessPoolExecutor(8) as ex: a = pd.DataFrame([v for v in ex.map(one, [r for _, r in x.iterrows()]) if v])
    a = a[(a.depth_ppt >= 20) & (a.depth_ppt < 400) & ~a.row_id.isin(['T366369082'])]   # sectors 29, 50, 51 and 54: bad frames in place of the eclipse
    a = a.merge(x.assign(row_id='T' + x.tic.astype(str))[['row_id', 'tic', 'gaia_dr4', 'period_days']].rename(columns=dict(period_days='gaia')), on='row_id'); a['gaia_err'] = errors(B1, a.gaia); a['review'] = 'Dec 23'
    w['row_id'] = 'T' + w.tic.astype(str); w = w.rename(columns=dict(epoch_btjd='epoch', gaia_period_days='gaia'))[['row_id', 'epoch', 'depth_ppt', 'duration_h', 'tic', 'gaia_dr4', 'gaia']]; w['gaia_err'] = errors(B2, w.gaia); w['review'] = 'Dec 26'
    o = pd.concat([a, w[w.depth_ppt >= 20]]); o.round(5).to_csv(D + '/uncounted-more.csv', index=False); print(len(a), len(w), len(o))
    print(o[['row_id', 'epoch', 'depth_ppt', 'duration_h', 'sector', 'snr', 'gaia', 'gaia_err']].round(2).to_string(index=False))
