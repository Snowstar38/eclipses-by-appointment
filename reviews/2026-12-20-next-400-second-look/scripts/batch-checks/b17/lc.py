"""Helpers for looking at staged curves by hand. NumPy only."""
import sys, json, math
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

ROOT = '/home/user/eclipses-by-appointment/reviews/2026-12-20-next-400'
BATCH = {}


def batch_of(tic):
    if not BATCH:
        import csv
        with open(ROOT + '/queue.csv', encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                BATCH[r['tic']] = r['batch']
    return BATCH[tic]


def load(tic):
    z = np.load(f'{ROOT}/curves/{batch_of(tic)}.npz', allow_pickle=False)
    t = z[tic + '_t'].astype(float); f = z[tic + '_f'].astype(float); s = z[tic + '_s'].astype(int); g = z[tic + '_g'].astype(int)
    ok = np.isfinite(t) & np.isfinite(f)
    t, f, s, g = t[ok], f[ok], s[ok], g[ok]
    o = np.argsort(t)
    return t[o], f[o], s[o], g[o]


def wrap(x):
    return (x + 0.5) % 1 - 0.5


def mad(x):
    x = x[np.isfinite(x)]
    return 1.4826 * np.median(np.abs(x - np.median(x))) if len(x) > 4 else np.nan


def runmed(t, f, seg, width_d, mask=None):
    cad = np.median(np.diff(t))
    k = int(round(width_d / cad)) | 1
    trend = np.full(len(f), np.nan)
    ff = f.copy()
    if mask is not None:
        ff[mask] = np.nan
    import warnings
    for sid in np.unique(seg):
        i = np.where(seg == sid)[0]
        x = ff[i]
        if len(x) < 8:
            trend[i] = np.nanmedian(x) if np.isfinite(x).any() else 1.0
            continue
        kk = max(min(k, len(x) // 2 * 2 - 1), 3)
        h = kk // 2
        pad = np.concatenate([x[h:0:-1], x, x[-2:-h - 2:-1]])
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
    ok = (idx >= 0) & (idx < nb)
    s = np.bincount(idx[ok], y[ok], nb); c = np.bincount(idx[ok], minlength=nb)
    with np.errstate(all='ignore'):
        return np.where(c > 0, s / c, np.nan), c


def harm(t, y, P, T0, nh=3, mask=None):
    ph = (t - T0) / P
    cols = [np.ones_like(ph)]
    for k in range(1, nh + 1):
        cols += [np.cos(2 * np.pi * k * ph), np.sin(2 * np.pi * k * ph)]
    A = np.vstack(cols).T
    m = np.ones(len(t), bool) if mask is None else ~mask
    cf, *_ = np.linalg.lstsq(A[m], y[m], rcond=None)
    return A @ cf, cf


def fmt(a, d=1):
    return ' '.join('-' if not np.isfinite(v) else f'{v:.{d}f}' for v in a)


def show_window(t, f, s, t0, half_d, binmin=30, label=''):
    m = np.abs(t - t0) < half_d
    if m.sum() < 3:
        print(label, 'no data'); return
    nb = int(round(2 * half_d * 1440 / binmin))
    b, c = binned(t[m], f[m], t0 - half_d, t0 + half_d, nb)
    med = np.nanmedian(b)
    print(f'{label} t0={t0:.4f} sector {np.bincount(s[m]).argmax()} bins of {binmin} min from {-half_d*24:.1f} h; median {med:.5f}; ppt:')
    print('  ' + fmt((b - med) * 1e3))
