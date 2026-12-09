"""Eclipses that switch on or off: a catalogue-wide search of QLP light curves for sectors where an accepted
system's eclipse is absent at its own ephemeris while other sectors show it strongly.

A third body on an orbit tilted to the eclipsing pair's makes the pair's orbit precess, so the inclination can
carry the eclipses out of view and back (R755, R1003, R776). This searches every accepted row with a tabled
period, a primary of 5 ppt or more (or none tabled) and T < 13.5, in every QLP sector through 98 (MAST's public bucket).

Per row: QLP SAP flux (QLP's KSPSAP detrending flattens eclipses of half a day or more), quality 0, 30-min bins; a running median of width
max(4 T14, 0.75 d) as baseline. T14 = the tabled duration, else 3.1 h (P/1 d)^(1/3) tried at 0.5, 1 and 1.5x.
The period and epoch are refined on all sectors together (box statistic, phase drift over the baseline up to
+-1 T14, steps of T14/8). The eclipse is then masked and the baseline refitted, and in each sector the depth is
the mean of the out-of-eclipse ring (1-2.5 T14 from mid-eclipse) minus the mean inside the central half of
T14, maximised over shifts of mid-eclipse up to T14/2 (steps of T14/8), with an error from the sector's out-of-eclipse scatter and the in-box count. Only sectors with three or more
in-box 30-min bins count; coverage is the in-box count over that expected for every predicted eclipse inside the
sector's data.

A row is flagged as a switch candidate when its best sector gives depth/err >= 15, and some other covered
sector with 70% or more of the in-box window covered gives a depth below 0.25 of the median of its 'on' sectors (depth/err >= 5) with the difference
significant at 8 sigma or more.

Run from the repository root:  python3 reviews/duet-findings/triples/switch_search.py [run|summary]
Needs numpy, pandas, astropy, tess-point and network. Writes switch-search-sectors.csv and
switch-search-output.txt next to this script.
"""
import os, re, sys, urllib.request
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace
import numpy as np, pandas as pd
from astropy.io import fits
from tess_stars2px import tess_stars2px_function_entry as s2p

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get('QLP_CACHE', os.path.expanduser('~/qlpcache'))
B = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
SMAX = 98


def num(x):
    m = re.match(r'[\d.]+', str(x)); return float(m.group()) if m else np.nan


def rows():
    d = pd.read_csv('catalogue/systems-table.csv')
    d['P'] = d.eclipse_period_d.map(num); d['D'] = d.primary_depth_ppt.map(num); d['W'] = d.primary_duration_h.map(num)
    return d[(d.P > 0) & ((d.D >= 5) | d.D.isna()) & (d.tess_mag < 13.5)].reset_index(drop=True)


def fetch(tic, s):
    t = f'{int(tic):016d}'
    p = os.path.join(CACHE, f'{t}_s{s:04d}.fits')
    if os.path.exists(p): return p if os.path.getsize(p) > 0 else None
    u = f'{B}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits'
    try:
        urllib.request.urlretrieve(u, p + '.part'); os.replace(p + '.part', p); return p
    except Exception:
        open(p, 'w').close(); return None


def load(p, short):
    with fits.open(p, memmap=False) as h:
        d = h[1].data; t = np.array(d['TIME'], float)
        col = 'SAP_FLUX'
        f = np.array(d[col], float); q = np.array(d['QUALITY'])
    ok = np.isfinite(t) & np.isfinite(f) & (q == 0) & (f > 0)
    t, f = t[ok], f[ok]
    if len(t) < 100: return None
    b = np.floor((t - t[0]) / (30 / 1440)).astype(int); n = np.bincount(b); k = n > 0
    tb = np.bincount(b, t)[k] / n[k]; fb = np.bincount(b, f)[k] / n[k]
    return tb, fb / np.median(fb) - 1


def runmed(t, y, w, mask=None):
    out = np.empty_like(y); m = np.ones_like(y, bool) if mask is None else ~mask
    tt, yy = t[m], y[m]
    for i, x in enumerate(t):
        a, b_ = np.searchsorted(tt, [x - w / 2, x + w / 2]); out[i] = np.median(yy[a:b_]) if b_ - a >= 5 else np.nan
    return out


def one(r):
    tic, P = int(r.tic), r.P
    o = s2p(tic, r.ra_deg, r.dec_deg); secs = sorted({int(s) for s in o[3] if s <= SMAX})
    data = []
    W0 = r.W / 24 if np.isfinite(r.W) else 3.1 / 24 * P**(1 / 3)
    short = W0 < 0.6
    for s in secs:
        p = fetch(tic, s)
        if p is None: continue
        try: x = load(p, short)
        except Exception: x = None
        if x is not None: data.append((s,) + x)
    if not data: return None
    res = None
    for fac in ([1.0] if np.isfinite(r.W) else [0.5, 1.0, 1.5]):
        W = W0 * fac; wbase = max(4 * W, 0.75)
        S = [(s, t, y - runmed(t, y, wbase)) for s, t, y in data]
        T = np.concatenate([x[1] for x in S]); Y = np.concatenate([x[2] for x in S]); g = np.isfinite(Y)
        T, Y = T[g], Y[g]
        if len(T) < 200: continue
        span = T.max() - T.min(); sd = 1.4826 * np.median(np.abs(Y - np.median(Y)))
        ndrift = int(np.ceil(W / (W / 8))); best = (-np.inf,)
        for k in range(-ndrift, ndrift + 1):
            Pk = P * (1 + k * (W / 8) / span)
            ph = ((T - T.min()) / Pk) % 1
            nb = max(int(np.ceil(Pk / (W / 8))), 8)
            ib = np.floor(ph * nb).astype(int) % nb
            s1 = np.bincount(ib, Y, nb); c1 = np.bincount(ib, None, nb)
            win = max(int(round(0.5 * W / Pk * nb)), 1)
            cs = np.concatenate([s1, s1[:win]]); cc = np.concatenate([c1, c1[:win]])
            S1 = np.convolve(cs, np.ones(win), 'valid')[:nb]; C1 = np.convolve(cc, np.ones(win), 'valid')[:nb]
            z = -S1 / np.sqrt(np.maximum(C1, 1)) / sd
            j = int(np.argmax(z))
            if z[j] > best[0]: best = (z[j], Pk, T.min() + (j + win / 2) / nb * Pk)
        if res is None or best[0] > res[0]: res = best + (W,)
    if res is None: return None
    z0, Pk, T0, W = res
    out = []
    for s, t, y in data:
        dt0 = (((t - T0) / Pk + 0.5) % 1 - 0.5) * Pk
        msk = np.abs(dt0) < 0.75 * W
        yb = y - runmed(t, y, max(4 * W, 0.75), msk)
        g = np.isfinite(yb)
        oot = g & ~msk
        if oot.sum() < 50: continue
        sd = 1.4826 * np.median(np.abs(yb[oot] - np.median(yb[oot])))
        cyc = np.round((t - T0) / Pk)
        mids = T0 + Pk * np.arange(np.ceil((t[g].min() - T0) / Pk), np.floor((t[g].max() - T0) / Pk) + 1)
        best = None; d0 = np.nan
        for sh in np.arange(-0.5, 0.501, 0.125) * W:          # mid-eclipse allowed to move by up to T14/2
            dt = dt0 - sh
            inn = g & (np.abs(dt) < 0.25 * W); ring = g & (np.abs(dt) > W) & (np.abs(dt) < 2.5 * W)
            if inn.sum() < 3 or ring.sum() < 10: continue
            dep = (np.mean(yb[ring]) - np.mean(yb[inn])) * 1e3
            if sh == 0: d0 = dep
            if best is None or dep > best[0]: best = (dep, sh, inn.sum(), ring.sum(), len(np.unique(cyc[inn])))
        if best is None: continue
        dep, sh, nin, nring, nev = best
        nexp = len(mids) * 0.5 * W / (30 / 1440)
        err = sd * np.sqrt(1 / nin + 1 / nring) * 1e3
        rnd = []
        for ph0 in np.linspace(0.15, 0.85, 15):
            if abs(ph0 - 0.5) < 0.08: continue
            d2 = (((t - T0) / Pk - ph0 + 0.5) % 1 - 0.5) * Pk
            a = g & (np.abs(d2) < 0.25 * W); b_ = g & (np.abs(d2) > W) & (np.abs(d2) < 2.5 * W)
            if a.sum() >= 3 and b_.sum() >= 10: rnd.append((np.mean(yb[b_]) - np.mean(yb[a])) * 1e3)
        rsd = np.std(rnd) if len(rnd) >= 5 else np.nan
        out.append(dict(row_id=r.row_id, tic=tic, P_tab=P, P_fit=Pk, T0=T0, T14_h=W * 24, z_all=z0, sector=s,
                        n_events=nev, n_in=int(nin), coverage=nin / nexp if nexp else np.nan, shift_h=sh * 24,
                        depth_ppt=dep, depth0_ppt=d0,
                        err_ppt=max(err, rsd if np.isfinite(rsd) else 0), err_white=err, err_red=rsd, tab_depth=r.D))
    return out


def safe(r):
    try: return one(r)
    except Exception as e: print('fail', r.row_id, e, flush=True); return None


def run():
    R = rows()
    sel = sys.argv[2:] if len(sys.argv) > 2 else None
    if sel: R = R[R.row_id.isin(sel)]
    done = set()
    fn = os.path.join(HERE, os.environ.get('SWITCH_OUT', 'switch-search-sectors.csv'))
    if os.path.exists(fn) and not sel: done = set(pd.read_csv(fn).row_id)
    todo = [SimpleNamespace(**r) for r in R.to_dict('records') if r['row_id'] not in done]
    print(len(R), 'rows,', len(todo), 'to do', flush=True)
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        for i, o in enumerate(ex.map(safe, todo)):
            if o:
                pd.DataFrame(o).to_csv(fn, mode='a', header=not os.path.exists(fn), index=False, float_format='%.6g')
            if i % 50 == 0: print(i, flush=True)


def summary():
    d = pd.read_csv(os.path.join(HERE, 'switch-search-sectors.csv'))
    d = d[d.n_in >= 3]
    L = []
    def P_(s): print(s); L.append(s)
    P_(f'rows with sector depths: {d.row_id.nunique()}; sectors measured: {len(d)}')
    d['snr'] = d.depth_ppt / d.err_ppt
    cand = []
    for rid, g in d.groupby('row_id'):
        if g.snr.max() < 15 or len(g) < 2: continue
        on = g[g.snr >= 5]
        if len(on) == 0: continue
        med = on.depth_ppt.median()
        off = g[(g.depth_ppt < 0.25 * med) & ((med - g.depth_ppt) / g.err_ppt >= 8) & (g.coverage >= 0.7)]
        if len(off):
            cand.append((rid, g))
    P_(f'rows with best-sector depth/err >= 15: {d.groupby("row_id").snr.max().ge(15).sum()}')
    P_(f'switch candidates: {len(cand)}')
    for rid, g in cand:
        g = g.sort_values('sector')
        P_(f'  {rid} TIC {g.tic.iloc[0]}: P {g.P_fit.iloc[0]:.6f} d (tab {g.P_tab.iloc[0]}), T14 {g.T14_h.iloc[0]:.2f} h, tab depth {g.tab_depth.iloc[0]}')
        P_('     ' + '; '.join(f's{int(x.sector)} {x.depth_ppt:.1f}±{x.err_ppt:.1f} ({int(x.n_events)} ev, cov {x.coverage:.0%}, {x.shift_h:+.1f} h)' for x in g.itertuples()))
    open(os.path.join(HERE, 'switch-search-output.txt'), 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    (summary if len(sys.argv) > 1 and sys.argv[1] == 'summary' else run)()
