"""Depth of both eclipses, sector by sector, of the hidden pairs R6100 on (reviews/2026-12-28-more-hidden-pairs and 2026-12-29-fainter-pairs) that a third star could turn soon: P3 > 5 P1, P3^2/P1 under 250 yr, over 6 ppt deep.
Light: QLP to sector 98, or TGLC's deblended light (to sector 55) for stars QLP does not have.  Writes ../hidden-pairs/changes-more.csv (../hidden-pairs/changes.py more: the test of the leans) and prints the pairs that change most.
Run from the repository root:  python3 reviews/duet-findings/triples/turning/sweep.py    (2 min; needs tess-point, astropy)"""
import os, sys, io, time, numpy as np, pandas as pd
os.environ['OMP_NUM_THREADS'] = '1'
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
D = os.path.dirname(os.path.abspath(__file__)) + '/'; B = D + '../../../'; sys.path[:0] = [D + '../../spherex']; M = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/'


def table():
    h = pd.concat([pd.read_csv(B + x + '/host-stars.csv', low_memory=False) for x in ('2026-12-28-more-hidden-pairs', '2026-12-29-fainter-pairs')]); h['rate'] = h.dr4_period_days ** 2 / h.period_days / 365.25
    return h[(h.dr4_period_days > 5 * h.period_days) & (h.rate < 250) & (h.depth_ppt > 6) & h.tier.isin(['confirmed', 'probable'])].reset_index(drop=True)


def read(u, t, f, flags):
    import spherex as S; from astropy.io import fits
    r = S.pool().request('GET', M + u)
    if r.status != 200: return None
    try: d = fits.open(io.BytesIO(r.data))[1].data
    except Exception: return None
    x, y = d[t].astype(float), d[f].astype(float); k = np.isfinite(x) & np.isfinite(y) & (y > 0)
    for c, ok in flags: k &= (d[c] & ~ok) == 0
    return (x[k], (y[k] / np.median(y[k])).astype('f4')) if k.sum() > 50 else None


def qlp(tic, s):
    t = f'{tic:016d}'
    for v in ('v01', 'v02'):
        r = read(f'qlp/s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_{v}_llc.fits', 'TIME', 'SAP_FLUX', [('QUALITY', 4096)])
        if r: return r


def tglc(gaia, s, c, k):
    g = '00' + f'{gaia:019d}'; return read(f'tglc/s{s:04d}/cam{c}-ccd{k}/{g[:4]}/{g[4:8]}/{g[8:12]}/{g[12:16]}/hlsp_tglc_tess_ffi_gaiaid-{gaia}-s{s:04d}-cam{c}-ccd{k}_tess_v1_llc.fits', 'time', 'aperture_flux', [('TESS_flags', 0), ('TGLC_flags', 0)])


def star(a):
    """{sector: (time, light)} and which light"""
    tic, gaia, L = a
    with ThreadPoolExecutor(8) as p:
        R = {s: v for (s, c, k), v in zip(L, p.map(lambda x: qlp(tic, x[0]) if x[0] < 99 else None, L)) if v}; w = 'QLP'
        if not R: R = {s: v for (s, c, k), v in zip(L, p.map(lambda x: tglc(gaia, *x) if x[0] < 70 else None, L)) if v}; w = 'TGLC'
    return tic, w, R


def looks(h):
    from tess_stars2px import tess_stars2px_function_entry as tp
    r = tp(h.tic.values, h.ra_deg.values, h.dec_deg.values); J = {}
    for t, s, c, k in zip(r[0], r[3], r[4], r[5]):
        if 0 < s < 112: J.setdefault(int(t), []).append((int(s), int(c), int(k)))
    return J


def depth(a):
    r, w, R = a; P, T0, du = r.period_days, r.epoch_btjd, np.clip(r.duration_h if r.duration_h == r.duration_h else 4, 1.5, 14) / 24; O = []
    for s, (t, f) in sorted(R.items()):
        f = f.astype(float)
        for nm, ph in (('main', 0.), ('second', r.secondary_phase if r.secondary_phase == r.secondary_phase else .5)):
            Q, E = [], []
            for n in np.arange(np.ceil((t[0] - T0) / P - ph), (t[-1] - T0) / P - ph + 1):
                c = T0 + (n + ph) * P; k = abs(t - c) < 3 * du; x, y = t[k] - c, f[k]; b = []
                for q in np.linspace(-1, 1, 13) * max(.5 * du, min(.012 * P, .25)):
                    i = abs(x - q) < .2 * du; l = (x < q - .7 * du) & (x > q - 2 * du); u = (x > q + .7 * du) & (x < q + 2 * du)
                    if i.sum() < 2 or l.sum() < 3 or u.sum() < 3: continue
                    b.append((.5 * (np.median(y[l]) + np.median(y[u])) - y[i].mean()) / np.median(y[l | u]))
                if len(b) >= 9: Q.append(max(b)); E.append(1.48 * np.median(abs(np.diff(y))) / 1.41 / np.sqrt(max(2, (abs(x) < .2 * du).sum())))
            if Q: O.append((r.review_id, int(r.tic), nm, s, t.mean(), 1e3 * np.median(Q), 1e3 * np.hypot(np.median(E) / np.sqrt(len(Q)), 1.48 * np.median(abs(np.array(Q) - np.median(Q))) / np.sqrt(len(Q))), len(Q), w))
    return O


if __name__ == '__main__':
    h = table(); J = looks(h); t0 = time.time()
    with ProcessPoolExecutor(3) as p: R = {t: (w, v) for t, w, v in p.map(star, [(int(r.tic), int(r.gaia_dr3), J.get(int(r.tic), [])) for r in h.itertuples()], chunksize=8)}
    print(len(h), 'pairs; light of', sum(bool(v[1]) for v in R.values()), round(time.time() - t0), 's')
    with ProcessPoolExecutor(3) as p: A = [x for r in p.map(depth, [(r, *R[int(r.tic)]) for _, r in h.iterrows()], chunksize=8) for x in r]
    d = pd.DataFrame(A, columns='row_id tic eclipse sector btjd depth_ppt err_ppt cycles light'.split()); d.round(3).to_csv(D + '../hidden-pairs/changes-more.csv', index=False); L = []
    for (r, e), g in d[d.err_ppt < 6].groupby(['row_id', 'eclipse']):
        g = g.sort_values('btjd'); v = g.groupby(np.r_[0, np.cumsum(np.diff(g.btjd) > 150)]).agg(t=('btjd', 'mean'), d=('depth_ppt', 'median'), e=('err_ppt', 'median'))
        if len(v) > 1: a, b = v.d.idxmax(), v.d.idxmin(); L.append((r, e, (v.d[a] - v.d[b] - 2 * np.hypot(v.e[a], v.e[b])) / v.d[a], v.d[a], '  '.join('%.1f: %.1f%%' % (2014.94 + x.t / 365.25, x.d / 10) for x in v.itertuples())))
    for x in sorted(L, key=lambda x: -x[2]):
        if x[2] > .4 and x[3] > 12: print('%s %-6s changed by %2.0f%% at least   %s' % (x[0], x[1], 100 * x[2], x[4]))
