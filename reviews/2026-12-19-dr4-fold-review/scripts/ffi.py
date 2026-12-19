"""Aperture light curves from the TESS full-frame cubes for sectors QLP does not cover on the public mirror
(99 to 111): 11x11 cutout by byte range, per-frame background from the faintest third of its pixels, 3x3 aperture on
the star's catalogue position (cube WCS).  python3 -I ffi.py [tic ...]  -> /home/user/data/ffi/<tic>/sNNNN.npz"""
import sys, os, json, csv, math, time, threading, traceback
import concurrent.futures as cf
sys.path.insert(0, '/home/user/work'); sys.path.insert(0, '/home/user/repo/reviews/duet-findings/ffi-pixels'); sys.path.insert(0, '/home/user/repo/reviews/duet-findings/novelty')
import numpy as np
import pix as X, wcsmeta as WM, ffi_wcs as FW, eclib as E
WCS = {}; STARS = {}
D = '/home/user/data'; KIT = '/home/user/kit'; OUT = f'{D}/ffi'
SECTORS = range(99, 112)
_tl = threading.Lock(); _times = {}


def stars():
    TG = json.load(open(f'{KIT}/short-targets.json')); out = {}
    for t, v in TG.items():
        g = v['gaia']
        try: out[t] = (float(g['ra']), float(g['dec']), float(v.get('pmRA') or 0), float(v.get('pmDEC') or 0))
        except Exception: pass
    for r in csv.DictReader(open(f'{KIT}/03-ground.csv', encoding='utf-8-sig')):
        out.setdefault(r['tic'], (float(r['ra_deg']), float(r['dec_deg']), 0.0, 0.0))
    for lst in (f'{D}/prob/list.csv', f'{D}/conf/list.csv'):      # the catalogue's own rows (table coordinates, no proper motion)
        if os.path.exists(lst):
            for r in csv.DictReader(open(lst)):
                out.setdefault(r['tic'], (float(r['ra_deg']), float(r['dec_deg']), 0.0, 0.0))
    return out


def all_wcs():
    W = json.load(open(f'{D}/wcs.json'))
    todo = [(s, c, d) for s in SECTORS for c in (1, 2, 3, 4) for d in (1, 2, 3, 4) if 'CRVAL1' not in W.get(f'{s}-{c}-{d}', {})]
    with cf.ThreadPoolExecutor(16) as ex:
        for k, w in ex.map(WM.meta, todo): W[f'{k[0]}-{k[1]}-{k[2]}'] = w
    json.dump(W, open(f'{D}/wcs.json', 'w'))
    return W


def locate(W, s, ra, dec, pmra, pmde):
    for c in (1, 2, 3, 4):
        for d in (1, 2, 3, 4):
            w = W.get(f'{s}-{c}-{d}')
            if not w or 'CRVAL1' not in w: continue
            dt = (w['TSTART'] + 2457000 - 2457936.875) / 365.25           # Gaia DR4 epoch 2017.5
            de2 = dec + pmde * dt / 3.6e6; ra2 = ra + pmra * dt / 3.6e6 / max(math.cos(math.radians(dec)), 1e-6)
            cs = math.sin(math.radians(w['CRVAL2'])) * math.sin(math.radians(de2)) + math.cos(math.radians(w['CRVAL2'])) * math.cos(math.radians(de2)) * math.cos(math.radians(ra2 - w['CRVAL1']))
            if cs < math.cos(math.radians(11.0)): continue
            p = FW.sky2pix(w, ra2, de2)
            if p is None or not np.all(np.isfinite(p)): continue
            if 52 <= p[0] <= 2083 and 8 <= p[1] <= 2039: return c, d, float(p[0]), float(p[1])
    return None


def times(L):
    with _tl:
        if L['url'] in _times: return _times[L['url']]
    v = X.cube_times(L)
    with _tl: _times[L['url']] = v
    return v


def one(job):
    tic, s, cam, ccd, col, row = job
    out = f'{OUT}/{tic}/s{s:04d}.npz'
    try:
        L = X.layout(s, cam, ccd); N = L['n'][1]
        col0, row0 = int(round(col)) - X.H, int(round(row)) - X.H
        cube = X.cutout(L, row0, col0)
        t, q = times(L); t = np.asarray(t, float); q = np.asarray(q)
        w = WCS[f'{s}-{cam}-{ccd}']; ra, dec = STARS[tic][0], STARS[tic][1]
        # cube mid-times are barycentric at the CCD's reference pixel; move them to the star's direction
        t = t + (E.bary_delay(t, ra, dec) - E.bary_delay(t, w['CRVAL1'], w['CRVAL2']))
        ok = (q == 0) & np.isfinite(cube).all(axis=(0, 1)) & (cube.reshape(-1, N).max(axis=0) > 0) & np.isfinite(t)
        med = np.nanmedian(cube[:, :, ok], axis=2); faint = med <= np.percentile(med, 33)
        bkg = np.median(cube[faint], axis=0); cb = cube - bkg[None, None, :]
        ax, ay = int(round(col - col0)), int(round(row - row0))
        ap = cb[ay - 1:ay + 2, ax - 1:ax + 2].sum(axis=(0, 1)).astype(float)
        os.makedirs(f'{OUT}/{tic}', exist_ok=True)
        np.savez_compressed(out, t=t, ap=ap.astype(np.float32), bkg=bkg.astype(np.float32), ok=ok, cam=cam, ccd=ccd, col=col, row=row)
        return tic, s, 'ok'
    except Exception as ex:
        return tic, s, 'error ' + repr(ex)[:120]


if __name__ == '__main__':
    t0 = time.time(); W = all_wcs(); print('wcs', f'{time.time()-t0:.0f}s', flush=True)
    S = stars(); tics = sys.argv[1:] or list(S)
    if os.environ.get('FFI_LIST'): tics = [r['tic'] for r in csv.DictReader(open(os.environ['FFI_LIST']))]
    WCS.update(W); STARS.update(S)
    jobs = []
    for t in tics:
        for s in SECTORS:
            if os.path.exists(f'{D}/qlp/{t}/s{s:04d}.fits') or os.path.exists(f'{OUT}/{t}/s{s:04d}.npz'): continue
            loc = locate(W, s, *S[t])
            if loc: jobs.append((t, s) + loc)
    print(len(jobs), 'star-sectors for', len(set(j[0] for j in jobs)), 'stars', flush=True)
    import collections
    print(sorted(collections.Counter(j[1] for j in jobs).items()))
    if '--dry' in os.environ.get('FFI_MODE', ''): sys.exit()
    n = collections.Counter()
    with cf.ThreadPoolExecutor(10) as ex:
        for i, (tic, s, st) in enumerate(ex.map(one, jobs)):
            n[st[:5]] += 1
            if i % 50 == 0 or st != 'ok': print(i, tic, s, st, f'{time.time()-t0:.0f}s', flush=True)
    print('done', dict(n), f'{time.time()-t0:.0f}s')
