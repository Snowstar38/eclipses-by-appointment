"""TESS FFI 11x11 patches and stacked missing-light measurements.
Adapted from the December 19 fold review pixel script.
"""
import sys, os, json, math, time, threading
import concurrent.futures as cf
from shared import *
import numpy as np
from ranges import get
sys.path.insert(0,str(prev/"timing"))
import eclib as E
from qlp_clock import correct,FAULTY

from wcsmeta import B
SIZE=11
H=SIZE//2
_lay={}
_lock=threading.Lock()
INNER=cf.ThreadPoolExecutor(int(os.environ.get("PIX_THREADS",16)))
DATA=cache/"cubes"
DATA.mkdir(exist_ok=True,parents=True)
QLP=qlp

def layout(s, cam, ccd):
    key = (s, cam, ccd)
    with _lock:
        if key in _lay: return _lay[key]
    url = f'{B}tess-s{s:04d}-{cam}-{ccd}-cube.fits'
    d = get(url, 0, 23040)
    def hdr(off):
        h = {}
        while True:
            blk = d[off:off + 2880]; off += 2880; end = False
            for i in range(0, 2880, 80):
                c = blk[i:i + 80].decode('ascii', 'replace')
                if c[:8] == 'END     ': end = True
                if c[8:10] == '= ':
                    v = c[10:].split('/')[0].strip(); h[c[:8].strip()] = v.strip("'").strip() if v.startswith("'") else v
            if end: break
        return h, off
    h0, o = hdr(0); h1, d1 = hdr(o)
    n = [int(h1[f'NAXIS{i}']) for i in (1, 2, 3, 4)]
    L = dict(url=url, n=n, data=d1)
    with _lock: _lay[key] = L
    return L


def cutout(L, row0, col0):
    n1, N, ncol, nrow = L['n']
    if row0 < 0 or col0 < 0 or row0 + SIZE > nrow or col0 + SIZE > ncol: raise ValueError('off the image')
    def one(j):
        a = L['data'] + 4 * n1 * N * ((row0 + j) * ncol + col0)
        return np.frombuffer(get(L['url'], a, a + 4 * n1 * N * SIZE), '>f4').reshape(SIZE, N, n1)[..., 0]
    rows_ = list(INNER.map(one, range(SIZE)))
    return np.stack(rows_).astype(np.float32)        # (row, col, frame)


def times(url, L):
    """TSTART, TSTOP, BARYCORR (if present) and QUALITY per cadence from the cube's table."""
    h = L['h2']; nrow = int(h['NAXIS2']); rowlen = int(h['NAXIS1']); nf = int(h['TFIELDS'])
    raw = get(url, L['tab'], L['tab'] + nrow * rowlen)
    sizes = {'D': 8, 'E': 4, 'J': 4, 'K': 8, 'I': 2, 'L': 1, 'A': 1, 'B': 1}
    off, cols = 0, {}
    for i in range(1, nf + 1):
        f = h[f'TFORM{i}']; num = int(''.join(ch for ch in f if ch.isdigit()) or 1); t = f.strip('0123456789')[0]
        cols[h[f'TTYPE{i}']] = (off, t, num); off += sizes[t] * num
    arr = np.frombuffer(raw, np.uint8).reshape(nrow, rowlen)
    out = {}
    for k in ('TSTART', 'TSTOP', 'BARYCORR', 'DQUALITY', 'QUALITY', 'BTC_PIX1', 'BTC_PIX2'):
        if k in cols:
            o, t, num = cols[k]; dt = {'D': '>f8', 'E': '>f4', 'J': '>i4', 'K': '>i8', 'I': '>i2'}[t]
            out[k] = np.frombuffer(arr[:, o:o + sizes[t]].tobytes(), dt).astype(float)
    return out



def align_times(L,c):
    # When the frame counts differ, match each QLP timestamp back to a cube
    # midpoint. A reference-pixel barycentric correction can differ slightly.
    from wcsmeta import parse
    p=DATA/(L['url'].split('/')[-1]+'.npy')
    if not p.exists():
        off=L['data'] + -(-(4*math.prod(L['n']))//2880)*2880
        h,k=parse(get(L['url'],off,off+400000),0)
        z=times(L['url'],dict(h2=h,tab=off+k))
        t=(z['TSTART']+z['TSTOP'])/2
        import tempfile
        with tempfile.NamedTemporaryFile(dir=DATA,delete=False) as tmp:
            np.save(tmp,t)
        Path(tmp.name).replace(p)
    v=np.load(p)
    tt=c['TIME']
    ok=(c.get('QUALITY',np.zeros(len(tt)))==0)&np.isfinite(tt)
    from scipy.spatial import cKDTree
    j=np.flatnonzero(np.isfinite(v))
    d,ii=cKDTree(v[j,None]).query(tt[ok,None])
    ok2=d<np.nanmedian(np.diff(v))*.45
    i=j[ii[ok2]]
    assert len(i)>.95*ok.sum() and len(set(i))==len(i)
    q=np.ones(len(v))
    v[i]=tt[ok][ok2]
    q[i]=0
    return v,q


def gauss_fit(img, x0, y0, half=2):
    """2-D circular Gaussian + constant on a (2*half+1)^2 box centred on the pixel nearest (x0, y0). Returns x, y, amp, sigma."""
    ix, iy = int(round(x0)), int(round(y0))
    ix = min(max(ix, half), img.shape[1] - half - 1); iy = min(max(iy, half), img.shape[0] - half - 1)
    sub = img[iy - half:iy + half + 1, ix - half:ix + half + 1].astype(float)
    yy, xx = np.mgrid[iy - half:iy + half + 1, ix - half:ix + half + 1]
    amp0 = float(sub.max() - np.median(sub))
    if amp0 <= 0: return None
    def chi(p):
        x, y, a, s, b = p
        if not (0.4 < s < 2.0) or abs(x - ix) > half or abs(y - iy) > half: return 1e30
        m = b + a * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * s * s))
        return float(np.sum((sub - m) ** 2))
    p, v = E.nelder(chi, [x0, y0, amp0, 0.8, float(np.median(sub))], [0.3, 0.3, amp0 * 0.3, 0.2, amp0 * 0.1], it=200)
    return float(p[0]), float(p[1]), float(p[2]), float(p[3])


def do_sector(tic, r, s):
    m = r['meta'][str(s)]
    P, T0, T14, fin, depth = r['P'], r['T0'], r['T14_h'] / 24, r['fin'], r['depth_ppt'] / 1e3
    xq, yq = m['x'] - 0.5, m['y'] - 0.5            # QLP aperture position -> 0-based FFI column, row
    col0, row0 = int(round(xq)) - H, int(round(yq)) - H
    p=DATA/f"{tic}_{s}_{m['cam']}_{m['ccd']}_{row0}_{col0}.npy"
    if not p.exists():
        L = layout(s,m['cam'],m['ccd'])
        cube = cutout(L,row0,col0)
        with open(p.with_suffix('.part'),'wb') as h: np.save(h,cube)
        p.with_suffix('.part').replace(p)
    else:
        cube=np.load(p)
    N=cube.shape[2]
    c = E.read_table(f'{QLP}/{tic}/s{s:04d}.fits')[2] if os.path.exists(f'{QLP}/{tic}/s{s:04d}.fits') else {'TIME': np.zeros(0)}
    c['TIME']=correct(tic,s,c['TIME'],m['ra'],m['dec'])
    if len(c['TIME']) == N:
        t = c['TIME'].copy(); q = c.get('QUALITY', np.zeros(N)); tsrc = 'qlp'
        bad = ~np.isfinite(t)
        if bad.any():
            i = np.arange(N); t[bad] = np.interp(i[bad], i[~bad], t[~bad]); q = np.where(bad, 1, q)
    else:
        t,q=align_times(layout(s,m['cam'],m['ccd']),c); tsrc='qlp_matched'

    ok = (q == 0) & np.isfinite(cube).all(axis=(0, 1)) & (cube.reshape(-1, N).max(axis=0) > 0)
    # per-frame background: median of the cutout's faintest third of pixels (by time-median brightness)
    med = np.nanmedian(cube[:, :, ok], axis=2)
    faint = med <= np.percentile(med, 33)
    bkg = np.median(cube[faint], axis=0)
    cb = cube - bkg[None, None, :]
    tx, ty = xq - col0, yq - row0                  # expected target position in the cutout
    out = dict(clock_corrected=(s in FAULTY or s>=100),sector=s, cam=m['cam'], ccd=m['ccd'], col0=col0, row0=row0, time_source=tsrc, n_frames=int(N), expected_xy=[tx, ty])
    # independent aperture light curve (3x3 on the target pixel)
    ax, ay = int(round(tx)), int(round(ty))
    ap = cb[ay - 1:ay + 2, ax - 1:ax + 2].sum(axis=(0, 1)).astype(float)
    good = ok & np.isfinite(ap) & (ap > 0)
    tt, ff = t[good], ap[good] / np.median(ap[good])
    ph = E.phase(tt, P, T0); mask = np.abs(ph) * P < 0.75 * T14 + 0.01
    brk = np.r_[0, np.cumsum(np.diff(tt) > 0.5)]
    y, sig = E.detrend(tt, ff, brk, mask, max(0.75, 3.5 * T14)); w = 1 / sig ** 2
    x = ph * P; near = np.abs(x) < 2.5 * T14
    if near.sum() > 10 and (np.abs(x[near]) < T14 / 2).sum() >= 3:
        mm = E.trap(x[near], T14, fin)
        S = np.sum(w[near]); Sm = np.sum(w[near] * mm); Smm = np.sum(w[near] * mm * mm); Sy = np.sum(w[near] * y[near]); Smy = np.sum(w[near] * mm * y[near])
        det = S * Smm - Sm * Sm
        if det > 0:
            A = (Sm * Sy - S * Smy) / det; bb = (Sy + A * Sm) / S
            rr = y[near] - (bb - A * mm); red = max(1.0, float(np.sum(w[near] * rr * rr)) / max(1, near.sum() - 2))
            out['ap_depth_ppt'] = float(A * 1e3); out['ap_edepth_ppt'] = float(math.sqrt(S / det) * math.sqrt(red) * 1e3)
            out['ap_n_in'] = int((np.abs(x[near]) < T14 / 2).sum())
    # difference images, event by event
    tin = max(0.25 * T14, 0.012)
    evs = [e for e in r['events'] if e['sector'] == s and e['good']]
    cycles=[]
    diffs = []; direct = np.zeros((SIZE, SIZE)); nd = 0; var = np.zeros((SIZE, SIZE))
    for e in evs:
        tc = T0 + e['n'] * P
        i_in = ok & (np.abs(t - tc) < tin)
        i_out = ok & (np.abs(t - tc) > 0.6 * T14) & (np.abs(t - tc) < 0.6 * T14 + max(T14, 0.12))
        nb, na = (i_out & (t < tc)).sum(), (i_out & (t > tc)).sum()
        if i_in.sum() < 2 or nb < 3 or na < 3: continue
        o_img = (cb[:, :, i_out & (t < tc)].mean(axis=2) + cb[:, :, i_out & (t > tc)].mean(axis=2)) / 2
        d_img = o_img - cb[:, :, i_in].mean(axis=2)
        v = cb[:, :, i_out].var(axis=2) * (1.0 / i_out.sum() + 1.0 / i_in.sum())
        cycles.append(int(e['n']))
        diffs.append(d_img); direct += o_img; nd += 1; var += v
    out['n_events_imaged'] = nd
    out['event_cycles']=cycles
    if nd == 0: return out
    D = np.mean(diffs, axis=0); direct /= nd; noise = np.sqrt(var) / nd
    out['noise'] = np.round(noise,4).tolist()
    out['diff'] = np.round(D, 3).tolist(); out['direct'] = np.round(direct, 2).tolist()
    gd = gauss_fit(direct, tx, ty)
    # the missing light: start the fit at the brightest difference pixel within 3 px of the target
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]; nearpix = (xx - tx) ** 2 + (yy - ty) ** 2 <= 3.2 ** 2
    j = np.argmax(np.where(nearpix, D, -1e30)); py, px = divmod(int(j), SIZE)
    gf = gauss_fit(D, px, py)
    out['direct_fit'] = gd; out['diff_fit'] = gf; out['diff_peak_xy'] = [px, py]
    pk_all = np.unravel_index(int(np.argmax(D)), D.shape); out['diff_peak_all_xy'] = [int(pk_all[1]), int(pk_all[0])]
    out['diff_peak_snr'] = float(D[py, px] / (noise[py, px] + 1e-9))
    if gd and gf:
        rng = np.random.default_rng(1 + s + int(tic) % 100000)
        mc = []
        for _ in range(25):
            g2 = gauss_fit(D + rng.normal(0, 1, D.shape) * noise, px, py)
            if g2: mc.append(g2[:2])
        mc = np.array(mc) if mc else np.zeros((0, 2))
        ex = float(np.hypot(mc[:, 0].std(), mc[:, 1].std())) if len(mc) > 5 else None
        off = math.hypot(gf[0] - gd[0], gf[1] - gd[1])
        out['offset_px'] = off; out['offset_arcsec'] = off * 21.0; out['offset_err_arcsec'] = None if ex is None else ex * 21.0
        out['offset_expected_arcsec'] = math.hypot(gf[0] - tx, gf[1] - ty) * 21.0
        out['diff_flux_frac'] = float(gf[2] * 2 * math.pi * gf[3] ** 2 / max(gd[2] * 2 * math.pi * gd[3] ** 2, 1e-9))
        if len(diffs) >= 3:
            pe = [gauss_fit(d_, px, py) for d_ in diffs]; pe = np.array([p_[:2] for p_ in pe if p_])
            if len(pe) >= 3: out['offset_event_scatter_arcsec'] = float(np.hypot(pe[:, 0].std(), pe[:, 1].std()) * 21.0)
    return out


def pick_sectors(r, nmax=3):
    cnt = {}
    for e in r['events']:
        m=r['meta'][str(e['sector'])]
        # Require a full patch around the aperture.
        if not (5<=round(m['x']-.5)<2131 and 5<=round(m['y']-.5)<2073):continue
        if e['good']: cnt[e['sector']] = cnt.get(e['sector'], 0) + 1
    def era(s): return 0 if s <= 26 else (1 if s <= 55 else 2)
    order = sorted(cnt, key=lambda s: (-cnt[s], s))
    pick = []
    for s in order:                                 # first one per cadence era, most events first
        if len(pick) < nmax and era(s) not in [era(p) for p in pick]: pick.append(s)
    for s in order:                                 # then fill, preferring sectors far in time from those picked
        if len(pick) >= nmax: break
        if s not in pick and all(abs(s - p) >= 3 for p in pick): pick.append(s)
    for s in order:
        if len(pick) >= nmax: break
        if s not in pick: pick.append(s)
    # Additional check on the change of depth.
    if str(r["tic"])=="198181362":
        pick.extend(s for s in (59,83) if s in cnt and s not in pick)
    return pick
