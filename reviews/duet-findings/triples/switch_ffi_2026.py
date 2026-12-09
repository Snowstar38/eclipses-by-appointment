"""Eclipses that switch on or off, carried into 2025-26: every row of the QLP switch search with a sector at
depth/err >= 15 (switch-search-sectors.csv) is measured in TESS sectors 99-110, which exist only as FFI cubes.

Rows: those tess-point puts in sectors 99-110; each is also measured in its reference sector, its last QLP sector
with the eclipse at depth/err >= 5, so 2025-26 is compared with the same photometry before.
Light: 13 x 13 pixel cutouts of the FFI cubes on MAST's public bucket (novelty/tess_cube.py byte ranges) round the
star's position from the cube's own WCS (ffi-pixels/ffi_wcs.py), aperture radius 1.6 px, background the median of
pixels 5 px or more away, DQUALITY 0, 30-min bins. In sector 110 the frames at BTJD 4360.24-4360.31 are left
out: they carry DQUALITY 0 but every star on every camera drops there (median 15-70 ppt per camera in a 30-min bin).
Per sector the statistic is switch_search.py's: the row's refined ephemeris (P_fit, T0, T14 from the QLP search), a
running-median baseline of width max(4 T14, 0.75 d, 2 m + 1 d) with the eclipse masked to m = min(2.75 T14, max(0.75 T14, 0.35 P)), depth = mean of the ring 1-2.5 T14 from
mid-eclipse minus the mean of the central half of T14, maximised over shifts of mid-eclipse up to T14/2; error the
larger of the white error and the scatter of the same statistic at 13 off-eclipse phases. A second pass lets the
shift run to +-2 T14 (depth_wide, shift_wide_h), so an eclipse moved by timing is not read as missing.

Each 2025-26 depth is compared with the same row's FFI depth in its reference sector (the T14/2 shift in both). A row
is a switch-off candidate when a 2025-26 sector with 70% coverage gives a depth, the +-2 T14 one included, below 0.25
of the reference and 8 sigma below it; a depth-change candidate when the ratio to the reference differs from 1 by more
than 30% and 5 sigma. Candidates are then read sector by sector with switch_ffi_history.py, which also finds a moved
eclipse at any phase. Reference sectors whose FFI
depth is under half of QLP's in the same sector are listed apart (the light may not be the target's).

Run from the repository root:
  python3 reviews/duet-findings/triples/switch_ffi_2026.py run      # appends to switch-ffi-2026.csv
  python3 reviews/duet-findings/triples/switch_ffi_2026.py summary  # writes switch-ffi-2026-output.txt
Needs numpy, pandas, tess-point; network."""
import os, sys, threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
from tess_stars2px import tess_stars2px_function_entry as s2p
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'novelty')); sys.path.insert(0, os.path.join(HERE, '..', 'ffi-pixels'))
import tess_cube as TC, ffi_wcs as FW
CSV = os.path.join(HERE, 'switch-ffi-2026.csv')
S0, S1, N = 99, 110, 13
_L, _lock = {}, threading.Lock()
BAD = {110: [(4360.24, 4360.31)]}   # BTJD; frames flagged good that drop by 15-230 ppt on every camera at once


def cube(s, cam, ccd):
    k = (s, cam, ccd)
    with _lock:
        if k in _L: return _L[k]
    url = f'{TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits'
    L = TC.layout(url); T = TC.times(url, L)
    with _lock: _L[k] = (url, L, T)
    return _L[k]


def lc(s, cam, ccd, col, row):
    """aperture light curve at the 0-based WCS position (col, row) from ffi_wcs.locate"""
    url, L, T = cube(s, cam, ccd)
    r0, c0 = int(round(row)) - 6, int(round(col)) - 6
    f, _ = TC.cutout(url, L, r0, c0, N)
    yc, xc = 6 + (row - round(row)), 6 + (col - round(col))
    yy, xx = np.mgrid[:N, :N]; r = np.hypot(yy - yc, xx - xc)
    bkg = np.nanmedian(f[r >= 5], axis=0); fl = np.nansum(f[r <= 1.6] - bkg, axis=0)
    t = (T['TSTART'] + T['TSTOP']) / 2; q = T.get('DQUALITY', T.get('QUALITY'))
    ok = (q == 0) & np.isfinite(fl) & (fl > 0) & np.isfinite(t)
    for a, b in BAD.get(s, []): ok &= ~((t > a) & (t < b))
    if ok.sum() < 200: return None
    t, y = t[ok], fl[ok]
    b = np.floor((t - t[0]) / (30 / 1440)).astype(int); n = np.bincount(b); k = n > 0
    t, y = np.bincount(b, t)[k] / n[k], np.bincount(b, y)[k] / n[k]
    y = y / np.median(y) - 1
    m = np.abs(y - np.median(y)) < 0.9            # drop wild bins only; eclipses can be deep
    return t[m], y[m]


def runmed(t, y, w, mask):
    out = np.full_like(y, np.nan); tt, yy = t[~mask], y[~mask]
    for i, x in enumerate(t):
        a, b = np.searchsorted(tt, [x - w / 2, x + w / 2])
        if b - a >= 5: out[i] = np.median(yy[a:b])
    return out


def measure(t, y, P, T0, W):
    dt0 = (((t - T0) / P + 0.5) % 1 - 0.5) * P
    hm = min(2.75 * W, max(0.75 * W, 0.35 * P))     # wide mask so a shifted eclipse stays out of the baseline
    msk = np.abs(dt0) < hm
    yb = y - runmed(t, y, max(4 * W, 0.75, 2 * hm + 1.0), msk); g = np.isfinite(yb); oot = g & ~msk
    if oot.sum() < 50: return None
    sd = 1.4826 * np.median(np.abs(yb[oot] - np.median(yb[oot])))
    mids = np.arange(np.ceil((t[g].min() - T0) / P), np.floor((t[g].max() - T0) / P) + 1)
    res = {}
    for tag, lim in (('', 0.5), ('_wide', 2.0)):
        best = None
        for sh in np.arange(-lim, lim + 1e-9, 0.125) * W:
            dt = dt0 - sh
            inn = g & (np.abs(dt) < 0.25 * W); ring = g & (np.abs(dt) > W) & (np.abs(dt) < 2.5 * W)
            if inn.sum() < 3 or ring.sum() < 10: continue
            dep = (np.mean(yb[ring]) - np.mean(yb[inn])) * 1e3
            if best is None or dep > best[0]: best = (dep, sh, int(inn.sum()), int(ring.sum()))
        if best is None: return None
        res['depth' + tag], res['shift' + tag + '_h'] = best[0], best[1] * 24
        if tag == '':
            res['n_in'], nring = best[2], best[3]
            res['err_white'] = sd * np.sqrt(1 / best[2] + 1 / nring) * 1e3
    rnd = []
    for ph0 in np.linspace(0.15, 0.85, 15):
        if abs(ph0 - 0.5) < 0.08: continue
        d2 = (((t - T0) / P - ph0 + 0.5) % 1 - 0.5) * P
        a = g & (np.abs(d2) < 0.25 * W); b = g & (np.abs(d2) > W) & (np.abs(d2) < 2.5 * W)
        if a.sum() >= 3 and b.sum() >= 10: rnd.append((np.mean(yb[b]) - np.mean(yb[a])) * 1e3)
    res['err_red'] = np.std(rnd) if len(rnd) >= 5 else np.nan
    res['err'] = max(res['err_white'], res['err_red'] if np.isfinite(res['err_red']) else 0)
    res['n_mid'] = len(mids); res['coverage'] = res['n_in'] / (len(mids) * 0.5 * W / (30 / 1440)) if len(mids) else np.nan
    return res


def rows():
    d = pd.read_csv(os.path.join(HERE, 'switch-search-sectors.csv'))
    d['snr'] = d.depth_ppt / d.err_ppt
    keep = d.groupby('row_id').snr.max().pipe(lambda s: s[s >= 15].index)
    d = d[d.row_id.isin(keep)]
    on = d[d.snr >= 5]
    ref = on.sort_values('sector').groupby('row_id').tail(1).set_index('row_id')[['sector', 'depth_ppt']]
    ref.columns = ['ref_sector', 'ref_qlp']
    g = d.groupby('row_id').agg(tic=('tic', 'first'), P=('P_fit', 'first'), T0=('T0', 'first'),
                                W=('T14_h', 'first')).join(on.groupby('row_id').depth_ppt.median().rename('qlp_on')).join(ref)
    c = pd.read_csv('catalogue/systems-table.csv').set_index('row_id')[['ra_deg', 'dec_deg', 'tess_mag']]
    return g.reset_index().join(c, on='row_id')


def jobs():
    """each row seen in sectors 99-110 (tess-point), at its WCS positions there and in its reference sector (its last
    QLP sector with the eclipse at depth/err >= 5)"""
    g = rows(); o = s2p(np.arange(len(g)), g.ra_deg.values, g.dec_deg.values)
    new = {}
    for i, s in zip(o[0], o[3]):
        if S0 <= s <= S1: new.setdefault(int(i), []).append(int(s))
    J = []
    for i, secs in new.items():
        r = g.iloc[i]
        for s in sorted(set(secs + [int(r.ref_sector)])):
            J.append((r, s))
    return J


def one(j):
    r, s = j
    try:
        loc = FW.locate(s, r.ra_deg, r.dec_deg)
        if not loc: return None
        cam, ccd, col, row = loc[0]
        if not (6 <= row <= 2071 and 6 <= col <= 2129): return None
        x = lc(s, cam, ccd, col, row)
        if x is None: return None
        m = measure(*x, r.P, r.T0, r.W / 24)
        if m is None: return None
        return dict(row_id=r.row_id, tic=int(r.tic), sector=s, kind='ref' if s == r.ref_sector else 'new', P=r.P, T0=r.T0,
                    T14_h=r.W, tess_mag=r.tess_mag, qlp_on=r.qlp_on, ref_qlp=r.ref_qlp, col0=col, row0=row, **m)
    except Exception as e:
        print('fail', r.row_id, s, e, flush=True); return None


def run():
    J = jobs(); done = set()
    if os.path.exists(CSV):
        d = pd.read_csv(CSV); done = set(zip(d.row_id, d.sector))
    J = [j for j in J if (j[0].row_id, j[1]) not in done]
    J.sort(key=lambda j: j[1])
    print(len(J), 'star-sectors to read', flush=True)
    with ThreadPoolExecutor(10) as ex:
        for i, o in enumerate(ex.map(one, J)):
            if o: pd.DataFrame([o]).to_csv(CSV, mode='a', header=not os.path.exists(CSV), index=False, float_format='%.6g')
            if i % 25 == 0: print(i, flush=True)


def summary():
    d = pd.read_csv(CSV); L = []
    def P_(s): print(s); L.append(s)
    d = d[d.n_in >= 3].copy(); d.loc[d.coverage > 5, 'coverage'] = np.nan
    d['dw'] = d[['depth', 'depth_wide']].max(axis=1)        # the wide shift, used only to test that a missing eclipse has not moved
    ref = d[d.kind == 'ref'].set_index('row_id'); new = d[d.kind == 'new'].copy()
    P_(f'rows with a 2025-26 sector measured: {new.row_id.nunique()} ({len(new)} star-sectors, sectors {S0}-{S1}); '
       f'with their reference sector too: {new.row_id.isin(ref.index).sum() and new[new.row_id.isin(ref.index)].row_id.nunique()}')
    rq = ref.depth / ref.ref_qlp
    P_(f'reference sectors, FFI depth over QLP depth in the same sector: median {rq.median():.3f}, 10-90% {rq.quantile(.1):.2f}-{rq.quantile(.9):.2f}')
    bad = ref[(rq < 0.5) & (ref.ref_qlp / ref.err >= 10)]
    P_(f'reference sectors with the FFI depth under half of QLP\'s (listed apart): {len(bad)}')
    for x in bad.itertuples():
        P_(f'  {x.Index} TIC {x.tic} s{x.sector}: FFI {x.depth:.1f} +- {x.err:.1f} ppt, QLP {x.ref_qlp:.1f}; T {x.tess_mag:.1f}')
    new = new[new.row_id.isin(ref.index) & ~new.row_id.isin(bad.index)]
    new['rdep'] = new.row_id.map(ref.depth); new['rerr0'] = new.row_id.map(ref.err); new['rsec'] = new.row_id.map(ref.sector)
    new['ratio'] = new.depth / new.rdep
    new['sig'] = (new.rdep - new.depth) / np.hypot(new.err, new.rerr0)
    good = new[(new.coverage >= 0.7) & (new.rdep / new.rerr0 >= 10)]
    P_(f'2025-26 over reference, {len(good)} well-covered star-sectors of {good.row_id.nunique()} rows: median {good.ratio.median():.3f}, '
       f'10-90% {good.ratio.quantile(.1):.2f}-{good.ratio.quantile(.9):.2f}')
    off = new[(new.coverage >= 0.7) & (new.dw < 0.25 * new.rdep) & ((new.rdep - new.dw) / np.hypot(new.err, new.rerr0) >= 8)]
    P_(f'switch-off candidates (2025-26 depth below 0.25 of the reference, 8 sigma): {off.row_id.nunique()}')
    for x in off.sort_values(['row_id', 'sector']).itertuples():
        P_(f'  {x.row_id} TIC {x.tic} s{x.sector}: {x.depth:.1f} (wide {x.depth_wide:.1f} at {x.shift_wide_h:+.1f} h) +- {x.err:.1f} ppt '
           f'against s{x.rsec} {x.rdep:.1f} +- {x.rerr0:.1f}; cov {x.coverage:.0%}, P {x.P:.4f} d, T {x.tess_mag:.1f}')
    ch = new[(new.coverage >= 0.5) & ~new.row_id.isin(off.row_id) & (np.abs(new.ratio - 1) > 0.3) & (np.abs(new.sig) >= 5)]
    P_(f'depth-change candidates (more than 30% and 5 sigma from the reference): {ch.row_id.nunique()}')
    for x in ch.sort_values(['row_id', 'sector']).itertuples():
        P_(f'  {x.row_id} TIC {x.tic} s{x.sector}: {x.depth:.1f} +- {x.err:.1f} ppt (shift {x.shift_h:+.1f} h) against s{x.rsec} '
           f'{x.rdep:.1f} +- {x.rerr0:.1f}; ratio {x.ratio:.2f}; cov {x.coverage:.0%}')
    open(os.path.join(HERE, 'switch-ffi-2026-output.txt'), 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    {'run': run, 'summary': summary}[sys.argv[1]]()
