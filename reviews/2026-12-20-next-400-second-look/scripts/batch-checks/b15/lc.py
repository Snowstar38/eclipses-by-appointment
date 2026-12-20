"""Helpers for the batch 15/16 second look. NumPy only."""
import json, csv
from pathlib import Path
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

ROOT = Path('/home/user/eclipses-by-appointment/reviews/2026-12-20-next-400')
JS = Path('/home/user/work/out/json')
FITS = Path('/home/user/work/fits')
_cache = {}


def batch_of(tic):
    if 'q' not in _cache:
        with open(ROOT / 'queue.csv', encoding='utf-8-sig') as f:
            _cache['q'] = {r['tic']: r for r in csv.DictReader(f)}
    return _cache['q'][tic]['batch']


def load(tic):
    b = batch_of(tic)
    if b not in _cache:
        _cache[b] = np.load(ROOT / 'curves' / f'{b}.npz', allow_pickle=False)
    z = _cache[b]
    t = z[tic + '_t'].astype(float); f = z[tic + '_f'].astype(float)
    s = z[tic + '_s'].astype(int); g = z[tic + '_g'].astype(int)
    ok = np.isfinite(t) & np.isfinite(f)
    t, f, s, g = t[ok], f[ok], s[ok], g[ok]
    o = np.argsort(t)
    return t[o], f[o], s[o], g[o]


def rec(tic):
    return json.load(open(JS / f'{tic}.json'))


def astra(tic):
    return json.load(open(FITS / f'{tic}.json'))


def wrap(x):
    return (x + 0.5) % 1 - 0.5


def mad(x):
    x = x[np.isfinite(x)]
    return 1.4826 * np.median(np.abs(x - np.median(x)))


def runmed(t, f, seg, width_d, mask=None):
    """running median of width_d days within each segment; masked points ignored (interpolated)"""
    cad = np.median(np.diff(t))
    k = int(round(width_d / cad)) | 1
    trend = np.full(len(f), np.nan)
    ff = f.copy()
    if mask is not None:
        ff[mask] = np.nan
    for sid in np.unique(seg):
        i = np.where(seg == sid)[0]
        x = ff[i]
        if len(x) < 8:
            trend[i] = np.nanmedian(x) if np.isfinite(x).any() else 1.0
            continue
        kk = max(min(k, len(x) // 2 * 2 - 1), 3)
        h = kk // 2
        pad = np.concatenate([x[h:0:-1], x, x[-2:-h - 2:-1]])
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            m = np.nanmedian(sliding_window_view(pad, kk), axis=1)
        bad = ~np.isfinite(m)
        if bad.all():
            m[:] = np.nanmedian(f[i])
        elif bad.any():
            m[bad] = np.interp(np.where(bad)[0], np.where(~bad)[0], m[~bad])
        trend[i] = m
    return trend


def binned(x, y, lo, hi, nb):
    idx = np.floor((x - lo) / (hi - lo) * nb).astype(int)
    ok = (idx >= 0) & (idx < nb) & np.isfinite(y)
    s = np.bincount(idx[ok], y[ok], nb); c = np.bincount(idx[ok], minlength=nb)
    with np.errstate(all='ignore'):
        return np.where(c > 0, s / c, np.nan), c


def fmt(a, nd=1):
    return ' '.join('-' if not np.isfinite(v) else f'{v:.{nd}f}' for v in a)


def show(t, f, t0, half_d, step_d, scale=1e3, ref=None):
    """print binned flux around t0"""
    m = np.abs(t - t0) < half_d
    if m.sum() == 0:
        return 'no data'
    nb = int(round(2 * half_d / step_d))
    b, c = binned(t[m] - t0, f[m], -half_d, half_d, nb)
    r = np.nanmedian(f[m]) if ref is None else ref
    cen = (np.arange(nb) + 0.5) * step_d - half_d
    return ' '.join(f'{cen[i]*24:+.1f}:' + ('-' if not np.isfinite(b[i]) else f'{(b[i]-r)*scale:.1f}') for i in range(nb))
