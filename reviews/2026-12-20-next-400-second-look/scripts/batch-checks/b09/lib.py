import csv, json, math
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
ROOT = '/home/user/eclipses-by-appointment/reviews/2026-12-20-next-400'
_Q = None


def queue():
    global _Q
    if _Q is None:
        with open(ROOT + '/queue.csv', encoding='utf-8-sig') as f:
            _Q = {r['tic']: r for r in csv.DictReader(f)}
    return _Q


def load(tic):
    q = queue()[tic]
    z = np.load(f"{ROOT}/curves/{q['batch']}.npz", allow_pickle=False)
    t = z[tic + '_t'].astype(float); f = z[tic + '_f'].astype(float); s = z[tic + '_s'].astype(int); g = z[tic + '_g'].astype(int)
    ok = np.isfinite(t) & np.isfinite(f)
    t, f, s, g = t[ok], f[ok], s[ok], g[ok]
    o = np.argsort(t)
    return t[o], f[o], s[o], g[o]


def mine(tic):
    return json.load(open(f'/home/user/work/out/json/{tic}.json'))


def astra(tic):
    return json.load(open(f'/home/user/work/fits/{tic}.json'))


def mad(x):
    x = x[np.isfinite(x)]
    return 1.4826 * np.median(np.abs(x - np.median(x)))


def runmed(t, f, seg, width_d, mask=None):
    """running median of width_d days within each segment, masked points ignored."""
    out = np.full(len(f), np.nan)
    ff = f.copy()
    if mask is not None:
        ff[mask] = np.nan
    cad = np.median(np.diff(t))
    for sid in np.unique(seg):
        i = np.where(seg == sid)[0]
        x = ff[i]
        k = int(round(width_d / cad)) | 1
        k = max(3, min(k, len(x) // 2 * 2 - 1))
        h = k // 2
        if len(x) < 8:
            out[i] = np.nanmedian(x); continue
        pad = np.concatenate([x[h:0:-1], x, x[-2:-h - 2:-1]])
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            m = np.nanmedian(sliding_window_view(pad, k), axis=1)
        bad = ~np.isfinite(m)
        if bad.all():
            m[:] = np.nanmedian(f[i])
        elif bad.any():
            m[bad] = np.interp(np.where(bad)[0], np.where(~bad)[0], m[~bad])
        out[i] = m
    return out


def wrap(x):
    return (x + 0.5) % 1 - 0.5


def show(t, y, t0, t1, step=None, scale=1e3, label=''):
    """print binned light curve between t0 and t1 (ppt)."""
    m = (t >= t0) & (t <= t1)
    tt, yy = t[m], y[m]
    if step:
        b = np.floor((tt - t0) / step).astype(int)
        for k in np.unique(b):
            mm = b == k
            print(f"{label}{t0 + (k + 0.5) * step:10.4f} {np.mean(yy[mm]) * scale:8.2f} n={mm.sum()}")
    else:
        for a, b_ in zip(tt, yy):
            print(f"{label}{a:10.4f} {b_ * scale:8.2f}")


def binned(t, y, t0, t1, step):
    m = (t >= t0) & (t <= t1)
    tt, yy = t[m], y[m]
    b = np.floor((tt - t0) / step).astype(int)
    ks = np.unique(b)
    return np.array([t0 + (k + 0.5) * step for k in ks]), np.array([np.mean(yy[b == k]) for k in ks]), np.array([(b == k).sum() for k in ks])


def spark(vals, lo=None, hi=None):
    chars = ' .:-=+*#%@'
    v = np.array(vals, float)
    if lo is None: lo = np.nanmin(v)
    if hi is None: hi = np.nanmax(v)
    out = ''
    for x in v:
        if not np.isfinite(x): out += '?'; continue
        k = int((x - lo) / max(hi - lo, 1e-12) * (len(chars) - 1) + 0.5)
        out += chars[min(max(k, 0), len(chars) - 1)]
    return out


def dip_time(t, y, tc, half, model_half=None):
    """centroid-free time: fit a parabola-ish by bisector: flux-weighted mean time of points below half depth."""
    m = np.abs(t - tc) < half
    tt, yy = t[m], y[m]
    if len(tt) < 5:
        return np.nan, np.nan, 0
    base = np.median(yy[(np.abs(tt - tc) > 0.7 * half)]) if (np.abs(tt - tc) > 0.7 * half).sum() > 2 else np.median(yy)
    d = base - yy
    dm = d.max()
    w = np.clip(d - 0.3 * dm, 0, None)
    if w.sum() <= 0:
        return np.nan, np.nan, 0
    return float((w * tt).sum() / w.sum()), float(dm), int((w > 0).sum())
