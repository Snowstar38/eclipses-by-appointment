"""Small helpers for looking at the staged curves (read only)."""
import json, csv, math
from pathlib import Path
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

ROOT = Path('/home/user/eclipses-by-appointment/reviews/2026-12-20-next-400')
Q = {r['tic']: r for r in csv.DictReader(open(ROOT / 'queue.csv', encoding='utf-8-sig'))}
_cache = {}


def load(tic):
    b = Q[tic]['batch']
    if b not in _cache:
        _cache[b] = np.load(ROOT / 'curves' / f'{b}.npz', allow_pickle=False)
    z = _cache[b]
    t = z[tic + '_t'].astype(float); f = z[tic + '_f'].astype(float); s = z[tic + '_s'].astype(int); g = z[tic + '_g'].astype(int)
    ok = np.isfinite(t) & np.isfinite(f)
    t, f, s, g = t[ok], f[ok], s[ok], g[ok]
    o = np.argsort(t)
    return t[o], f[o], s[o], g[o]


def wrap(x):
    return (x + 0.5) % 1 - 0.5


def mad(x):
    x = x[np.isfinite(x)]
    return 1.4826 * np.median(np.abs(x - np.median(x)))


def runmed(t, f, seg, width_d, mask=None):
    """running median of given width (days) per segment; masked points ignored (interpolated)."""
    trend = np.full(len(f), np.nan)
    ff = f.copy()
    if mask is not None:
        ff[mask] = np.nan
    cad = np.median(np.diff(t))
    k = int(round(width_d / cad)) | 1
    for sid in np.unique(seg):
        i = np.where(seg == sid)[0]
        x = ff[i]
        if len(x) < 8:
            trend[i] = np.nanmedian(x) if np.isfinite(x).any() else 1.0
            continue
        kk = max(min(k, len(x) // 2 * 2 - 1), 3); h = kk // 2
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


def fold(t, y, P, T0, nb=100, lo=-0.5, hi=0.5):
    ph = wrap((t - T0) / P)
    idx = np.floor((ph - lo) / (hi - lo) * nb).astype(int)
    ok = (idx >= 0) & (idx < nb)
    s = np.bincount(idx[ok], y[ok], nb); c = np.bincount(idx[ok], minlength=nb)
    with np.errstate(all='ignore'):
        m = np.where(c > 0, s / c, np.nan)
    cen = lo + (np.arange(nb) + 0.5) * (hi - lo) / nb
    return cen, m, c


def show_fold(t, y, P, T0, nb=100, lo=-0.5, hi=0.5, scale=1e3, fmt='%.1f'):
    cen, m, c = fold(t, y, P, T0, nb, lo, hi)
    print(' '.join(('%.3f:' % a) + (fmt % (b * scale)) for a, b in zip(cen, m) if np.isfinite(b)))


def window(t, y, s, tc, half_d, step=1, scale=1e3):
    m = np.abs(t - tc) < half_d
    tt = t[m]; yy = y[m]
    if len(tt) == 0:
        print('  no data near', tc); return
    print('  s%d ' % np.bincount(s[m]).argmax() + ' '.join('%+.2f:%.1f' % ((a - tc) * 24, b * scale) for a, b in list(zip(tt, yy))[::step]))


def centroid_time(t, y, tc, half_d, base=0.0):
    """Flux-deficit weighted mean time (bisector-ish) in the window."""
    m = np.abs(t - tc) < half_d
    d = base - y[m]
    d[d < 0] = 0
    if d.sum() <= 0:
        return np.nan
    return float((t[m] * d).sum() / d.sum())


def fit_template(t, y, tc, tmpl_x, tmpl_y, half_d, dmax, step=0.5 / 1440):
    """Fit amplitude + line + shift of a template (x days, depth profile <=0) to one event."""
    m = np.abs(t - tc) < half_d
    if m.sum() < 8:
        return None
    x = t[m] - tc; yy = y[m]
    grid = np.arange(-dmax, dmax + 1e-9, step)
    chi = np.empty(len(grid)); amps = np.empty(len(grid))
    for i, dt in enumerate(grid):
        mod = np.interp(x - dt, tmpl_x, tmpl_y, left=0, right=0)
        M = np.vstack([np.ones_like(x), x, mod]).T
        cf, *_ = np.linalg.lstsq(M, yy, rcond=None)
        chi[i] = ((yy - M @ cf) ** 2).sum(); amps[i] = cf[2]
    j = int(np.argmin(chi))
    if j == 0 or j == len(grid) - 1:
        return dict(dt=grid[j], et=np.nan, amp=amps[j], edge=True, n=int(m.sum()))
    a, b, c = chi[j - 1], chi[j], chi[j + 1]
    dof = max(m.sum() - 4, 1); s2 = chi[j] / dof
    curv = (a - 2 * b + c) / step ** 2
    dt = grid[j] - 0.5 * (c - a) / (a - 2 * b + c) * step
    et = math.sqrt(2 * s2 / curv) if curv > 0 else np.nan
    return dict(dt=float(dt), et=float(et), amp=float(amps[j]), edge=False, n=int(m.sum()), rms=float(math.sqrt(s2)))


def make_template(t, y, P, T0, half_d, nb=60):
    """Binned mean profile around phase 0 (days from centre), baseline-subtracted using the outer 20%."""
    x = wrap((t - T0) / P) * P
    m = np.abs(x) < half_d
    idx = np.floor((x[m] + half_d) / (2 * half_d) * nb).astype(int).clip(0, nb - 1)
    s = np.bincount(idx, y[m], nb); c = np.bincount(idx, minlength=nb)
    prof = np.where(c > 0, s / np.maximum(c, 1), np.nan)
    cen = -half_d + (np.arange(nb) + 0.5) * 2 * half_d / nb
    good = np.isfinite(prof)
    prof = np.interp(cen, cen[good], prof[good])
    edge = np.r_[prof[:nb // 10], prof[-nb // 10:]]
    prof = prof - np.median(edge)
    return cen, prof


def astra(tic):
    return json.load(open(f'/home/user/work/fits/{tic}.json'))


def mine(tic):
    return json.load(open(f'/home/user/work/out/json/{tic}.json'))
