"""Helpers for looking at staged curves: loader, local-baseline event depths, tiny PNG plotter. NumPy + stdlib only."""
import json, zlib, struct, csv
from pathlib import Path
import numpy as np

ROOT = Path('/home/user/eclipses-by-appointment/reviews/2026-12-20-next-400')
_Q = None


def queue():
    global _Q
    if _Q is None:
        with open(ROOT / 'queue.csv', encoding='utf-8-sig') as f:
            _Q = {r['tic']: r for r in csv.DictReader(f)}
    return _Q


def load(tic):
    b = queue()[tic]['batch']
    z = np.load(ROOT / 'curves' / f'{b}.npz', allow_pickle=False)
    t = z[tic + '_t'].astype(float); f = z[tic + '_f'].astype(float); s = z[tic + '_s'].astype(int); g = z[tic + '_g'].astype(int)
    ok = np.isfinite(t) & np.isfinite(f)
    t, f, s, g = t[ok], f[ok], s[ok], g[ok]
    o = np.argsort(t)
    return t[o], f[o], s[o], g[o]


def wrap(x):
    return (x + 0.5) % 1 - 0.5


def mad(x):
    x = x[np.isfinite(x)]
    return 1.4826 * np.median(np.abs(x - np.median(x))) if len(x) else np.nan


def event_table(t, f, s, P, T0, half_h, base_h=(1.2, 3.0), core_frac=0.35, order=1, phase=0.0):
    """Depth of every covered event from a local polynomial baseline fitted to points between
    base_h[0]*half and base_h[1]*half from mid-event. half_h = half duration in hours."""
    half = half_h / 24
    T0 = T0 + phase * P
    n0 = int(np.floor((t.min() - T0) / P)) - 1; n1 = int(np.ceil((t.max() - T0) / P)) + 1
    rows = []
    for n in range(n0, n1 + 1):
        tc = T0 + n * P
        x = t - tc
        m = np.abs(x) < base_h[1] * half
        if m.sum() < 8:
            continue
        xb = x[m]; fb = f[m]
        base = np.abs(xb) > base_h[0] * half
        core = np.abs(xb) < core_frac * half
        if base.sum() < 6 or core.sum() < 2 or (xb[base] < 0).sum() < 3 or (xb[base] > 0).sum() < 3:
            continue
        c = np.polyfit(xb[base], fb[base], order)
        r = fb / np.polyval(c, xb) - 1
        sig = np.std(r[base])
        d = -np.mean(r[core]); ed = sig / np.sqrt(core.sum())
        # centroid time from the half-depth crossing midpoint (parabola-free): weighted mean of dip
        inn = np.abs(xb) < 1.05 * half
        w = np.clip(-r[inn], 0, None)
        cen = (w * xb[inn]).sum() / w.sum() if w.sum() > 0 else np.nan
        # width: equivalent width / depth
        ew = np.trapezoid(-r[inn], xb[inn]) if inn.sum() > 2 else np.nan
        rows.append(dict(n=n, tc=tc, sector=int(np.bincount(s[m]).argmax()), depth=d * 1e3, edepth=ed * 1e3, ncore=int(core.sum()),
                         cen_min=cen * 1440, ew_h=ew * 24 / max(d, 1e-9), sig=sig * 1e3, nin=int(inn.sum())))
    return rows


def fold_bins(t, y, P, T0, nb=50, lo=-0.5, hi=0.5):
    ph = wrap((t - T0) / P)
    idx = np.floor((ph - lo) / (hi - lo) * nb).astype(int)
    ok = (idx >= 0) & (idx < nb)
    sm = np.bincount(idx[ok], y[ok], nb); c = np.bincount(idx[ok], minlength=nb)
    with np.errstate(all='ignore'):
        return lo + (np.arange(nb) + 0.5) * (hi - lo) / nb, np.where(c > 0, sm / c, np.nan), c


# ---------- tiny PNG scatter plotter ----------
FONT = {
    '0': ['111', '101', '101', '101', '111'], '1': ['010', '110', '010', '010', '111'], '2': ['111', '001', '111', '100', '111'],
    '3': ['111', '001', '111', '001', '111'], '4': ['101', '101', '111', '001', '001'], '5': ['111', '100', '111', '001', '111'],
    '6': ['111', '100', '111', '101', '111'], '7': ['111', '001', '010', '010', '010'], '8': ['111', '101', '111', '101', '111'],
    '9': ['111', '101', '111', '001', '111'], '.': ['000', '000', '000', '000', '010'], '-': ['000', '000', '111', '000', '000'],
    '+': ['000', '010', '111', '010', '000'], ' ': ['000', '000', '000', '000', '000'], 'e': ['000', '111', '111', '100', '111'],
    's': ['011', '100', '010', '001', '110'], ':': ['000', '010', '000', '010', '000'],
}


def _text(img, x, y, txt, col=(0, 0, 0), sc=2):
    for ch in txt:
        g = FONT.get(ch, FONT[' '])
        for j, row in enumerate(g):
            for i, b in enumerate(row):
                if b == '1':
                    img[y + j * sc:y + (j + 1) * sc, x + i * sc:x + (i + 1) * sc] = col
        x += 4 * sc


def _png(img, path):
    h, w, _ = img.shape
    raw = b''.join(b'\x00' + img[i].tobytes() for i in range(h))

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    with open(path, 'wb') as fh:
        fh.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))


COLS = [(31, 119, 180), (214, 39, 40), (44, 160, 44), (255, 127, 14), (148, 103, 189), (140, 86, 75), (227, 119, 194), (0, 0, 0), (23, 190, 207), (188, 189, 34)]


def panels(path, plist, ncol=3, pw=420, ph=260):
    """plist: list of dicts with x, y arrays (or lists of (x,y,colour index)), title (digits etc), optional ylim/xlim, vlines."""
    n = len(plist); nrow = (n + ncol - 1) // ncol
    img = np.full((nrow * ph, ncol * pw, 3), 255, np.uint8)
    for k, p in enumerate(plist):
        r, c = divmod(k, ncol)
        x0, y0 = c * pw + 50, r * ph + 18
        w, h = pw - 60, ph - 40
        series = p['series'] if 'series' in p else [(p['x'], p['y'], 0)]
        allx = np.concatenate([np.asarray(sx, float) for sx, sy, ci in series]); ally = np.concatenate([np.asarray(sy, float) for sx, sy, ci in series])
        fin = np.isfinite(allx) & np.isfinite(ally)
        if not fin.any():
            continue
        xl = p.get('xlim') or (allx[fin].min(), allx[fin].max())
        if p.get('ylim'):
            yl = p['ylim']
        else:
            lo, hi = np.percentile(ally[fin], [0.5, 99.5]); pad = 0.08 * (hi - lo + 1e-12); yl = (lo - pad, hi + pad)
        if xl[1] == xl[0]:
            xl = (xl[0] - 1, xl[1] + 1)
        img[y0, x0:x0 + w] = 0; img[y0 + h, x0:x0 + w + 1] = 0; img[y0:y0 + h, x0] = 0; img[y0:y0 + h, x0 + w] = 0
        for v in p.get('vlines', []):
            px = int(x0 + (v - xl[0]) / (xl[1] - xl[0]) * w)
            if x0 < px < x0 + w:
                img[y0:y0 + h:3, px] = (160, 160, 160)
        for hv in p.get('hlines', []):
            py = int(y0 + h - (hv - yl[0]) / (yl[1] - yl[0]) * h)
            if y0 < py < y0 + h:
                img[py, x0:x0 + w:3] = (160, 160, 160)
        for sx, sy, ci in series:
            sx = np.asarray(sx, float); sy = np.asarray(sy, float)
            px = (x0 + (sx - xl[0]) / (xl[1] - xl[0]) * w); py = (y0 + h - (sy - yl[0]) / (yl[1] - yl[0]) * h)
            ok = np.isfinite(px) & np.isfinite(py) & (px > x0 + 1) & (px < x0 + w - 1) & (py > y0 + 1) & (py < y0 + h - 1)
            px = px[ok].astype(int); py = py[ok].astype(int)
            col = COLS[ci % len(COLS)]
            sz = p.get('size', 1)
            for dx in range(-sz + 1, sz + 1):
                for dy in range(-sz + 1, sz + 1):
                    img[py + dy, px + dx] = col
        _text(img, x0 + 4, r * ph + 3, p.get('title', ''), sc=2)
        _text(img, 2, y0, ('%.4g' % yl[1])[:11], sc=1); _text(img, 2, y0 + h - 6, ('%.4g' % yl[0])[:11], sc=1)
        _text(img, x0, y0 + h + 5, ('%.6g' % xl[0])[:12], sc=1); _text(img, x0 + w - 44, y0 + h + 5, ('%.6g' % xl[1])[:12], sc=1)
    _png(img, path)
