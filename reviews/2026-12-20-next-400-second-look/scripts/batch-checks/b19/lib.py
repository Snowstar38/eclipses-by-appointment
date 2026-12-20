"""Small helpers for looking at staged curves by hand. NumPy only."""
import json, sys
import numpy as np

ROOT = '/home/user/eclipses-by-appointment/reviews/2026-12-20-next-400'
_cache = {}


def load(tic, batch):
    if batch not in _cache:
        _cache[batch] = np.load(f'{ROOT}/curves/{batch}.npz', allow_pickle=False)
    z = _cache[batch]
    t = z[tic + '_t'].astype(float); f = z[tic + '_f'].astype(float)
    s = z[tic + '_s'].astype(int); g = z[tic + '_g'].astype(int)
    ok = np.isfinite(t) & np.isfinite(f)
    t, f, s, g = t[ok], f[ok], s[ok], g[ok]
    o = np.argsort(t)
    return t[o], f[o], s[o], g[o]


def wrap(x):
    return (x + 0.5) % 1 - 0.5


def runmed(t, f, seg, width_d, mask=None):
    """Running median in time windows of width_d (days) per segment, ignoring masked points."""
    out = np.full(len(f), np.nan)
    for sid in np.unique(seg):
        i = np.where(seg == sid)[0]
        tt = t[i]; ff = f[i].copy()
        if mask is not None:
            ff[mask[i]] = np.nan
        lo = np.searchsorted(tt, tt - width_d / 2); hi = np.searchsorted(tt, tt + width_d / 2)
        res = np.empty(len(i))
        for k in range(len(i)):
            w = ff[lo[k]:hi[k]]
            w = w[np.isfinite(w)]
            res[k] = np.median(w) if len(w) >= 3 else np.nan
        bad = ~np.isfinite(res)
        if bad.all():
            res[:] = np.nanmedian(f[i])
        elif bad.any():
            res[bad] = np.interp(tt[bad], tt[~bad], res[~bad])
        out[i] = res
    return out


def fold(ph, y, nb, lo=0.0, hi=1.0):
    idx = np.floor((ph - lo) / (hi - lo) * nb).astype(int)
    ok = (idx >= 0) & (idx < nb) & np.isfinite(y)
    s = np.bincount(idx[ok], y[ok], nb); c = np.bincount(idx[ok], minlength=nb)
    s2 = np.bincount(idx[ok], y[ok] ** 2, nb)
    with np.errstate(all='ignore'):
        m = np.where(c > 0, s / c, np.nan)
        e = np.sqrt(np.maximum(s2 / c - m ** 2, 0) / np.maximum(c - 1, 1))
    return m, e, c


def show(m, scale=1e3, fmt='%.1f'):
    return ' '.join('-' if not np.isfinite(v) else fmt % (v * scale) for v in m)


def window(t, f, s, tc, half_d, nb=None, bin_min=30, label=''):
    """Print binned flux (ppt relative to window median outside centre) around tc."""
    m = np.abs(t - tc) < half_d
    if m.sum() < 5:
        print(label, 'no data'); return
    x = (t[m] - tc) * 24; y = f[m]
    base = np.median(y)
    nb = int(2 * half_d * 1440 / bin_min)
    mm, e, c = fold(x, y / base - 1, nb, -half_d * 24, half_d * 24)
    cen = (np.arange(nb) + 0.5) / nb * 2 * half_d * 24 - half_d * 24
    print(label, 'sector', np.unique(s[m]), 'n', m.sum())
    print('  ' + ' '.join('%+.1f:%s' % (cc, '-' if not np.isfinite(v) else '%.1f' % (v * 1e3)) for cc, v in zip(cen, mm)))


def gaia_orbit(tic):
    import csv
    for r in csv.DictReader(open(f'{ROOT}/orbits/orbit-inputs.csv', encoding='utf-8-sig')):
        if r.get('tic') == tic:
            return r
    return None
