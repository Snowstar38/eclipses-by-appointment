"""Helpers for the batch 01/02 second-pair-of-eyes checks. NumPy only."""
import csv, json, math
from pathlib import Path
import numpy as np

ROOT = Path('/home/user/eclipses-by-appointment/reviews/2026-12-20-next-400')
WORK = Path('/home/user/work')
_Q = None


def queue():
    global _Q
    if _Q is None:
        with open(ROOT / 'queue.csv', encoding='utf-8-sig') as f:
            _Q = {r['tic']: r for r in csv.DictReader(f)}
    return _Q


def load(tic):
    q = queue()[tic]
    z = np.load(ROOT / 'curves' / f"{q['batch']}.npz", allow_pickle=False)
    t = z[tic + '_t'].astype(float); f = z[tic + '_f'].astype(float)
    s = z[tic + '_s'].astype(int); g = z[tic + '_g'].astype(int)
    ok = np.isfinite(t) & np.isfinite(f)
    t, f, s, g = t[ok], f[ok], s[ok], g[ok]
    o = np.argsort(t)
    return t[o], f[o], s[o], g[o]


def mine(tic):
    return json.load(open(WORK / 'out' / 'json' / f'{tic}.json'))


def astra(tic):
    return json.load(open(WORK / 'fits' / f'{tic}.json'))


def wrap(x):
    return (x + 0.5) % 1 - 0.5


def mad(x):
    x = x[np.isfinite(x)]
    return 1.4826 * np.median(np.abs(x - np.median(x))) if len(x) > 4 else np.nan


def segs(t, s, g):
    """Print segment boundaries."""
    key = s * 100 + g
    for k in np.unique(key):
        i = np.where(key == k)[0]
        print(f"  s{k // 100} g{k % 100}: {t[i[0]]:.3f} .. {t[i[-1]]:.3f}  n={len(i)}")


def show(t, f, t0, half, binmin=30, label='', ref=None, s=None):
    """Text plot of f around t0 +- half days, median-binned to binmin minutes, ppt relative to the window's
    out-of-centre median (or ref)."""
    m = np.abs(t - t0) < half
    if m.sum() < 3:
        print(label, 'no data'); return
    x = t[m] - t0; y = f[m]
    base = np.median(y) if ref is None else ref
    nb = int(round(2 * half * 1440 / binmin))
    idx = np.floor((x + half) / (2 * half) * nb).astype(int)
    out = []
    for b in range(nb):
        k = idx == b
        if k.any():
            out.append(f"{(-half + (b + 0.5) * 2 * half / nb) * 24:+.1f}:{(np.median(y[k]) / base - 1) * 1e3:.1f}")
        else:
            out.append(f"{(-half + (b + 0.5) * 2 * half / nb) * 24:+.1f}:-")
    sec = '' if s is None else f" s{int(np.bincount(s[m]).argmax())}"
    print(f"{label}{sec} t0={t0:.4f} (h:ppt) " + ' '.join(out))


def local_detrend(t, f, t0, half, inner, order=1):
    """Fit a polynomial to points with inner < |t-t0| < half; return x(days), y (relative, baseline removed)."""
    m = np.abs(t - t0) < half
    x = t[m] - t0; y = f[m]
    o = np.abs(x) > inner
    if o.sum() < order + 3:
        return x, y / np.median(y) - 1, False
    c = np.polyfit(x[o], y[o], order)
    return x, y / np.polyval(c, x) - 1, True


def template_time(x, y, tx, ty, dmax, step=1 / 1440):
    """Slide a template (tx days, ty relative flux dip) over data x,y; fit scale+offset; return dt, err, amp."""
    grid = np.arange(-dmax, dmax + 1e-9, step)
    chi = np.empty(len(grid)); amp = np.empty(len(grid))
    for i, d in enumerate(grid):
        m = np.interp(x - d, tx, ty, left=0, right=0)
        A = np.vstack([np.ones_like(x), x, m]).T
        c, *_ = np.linalg.lstsq(A, y, rcond=None)
        chi[i] = ((y - A @ c) ** 2).sum(); amp[i] = c[2]
    j = int(np.argmin(chi))
    if j == 0 or j == len(grid) - 1:
        return grid[j], np.nan, amp[j], chi[j]
    a, b, c_ = chi[j - 1], chi[j], chi[j + 1]
    s2 = b / max(len(x) - 4, 1)
    curv = (a - 2 * b + c_) / step ** 2
    dt = grid[j] - 0.5 * (c_ - a) / (a - 2 * b + c_) * step
    return dt, math.sqrt(2 * s2 / curv) if curv > 0 else np.nan, amp[j], b


def fold_template(t, f, P, T0, half, inner, nb=60, order=1, exclude=None):
    """Build a binned template from all events (locally detrended)."""
    xs = []; ys = []
    n0 = int(np.floor((t.min() - T0) / P)) - 1; n1 = int(np.ceil((t.max() - T0) / P)) + 1
    for n in range(n0, n1 + 1):
        if exclude and n in exclude:
            continue
        tn = T0 + n * P
        x, y, ok = local_detrend(t, f, tn, half, inner, order)
        if ok and (np.abs(x) < inner).sum() > 3:
            xs.append(x); ys.append(y)
    x = np.concatenate(xs); y = np.concatenate(ys)
    edges = np.linspace(-half, half, nb + 1)
    idx = np.digitize(x, edges) - 1
    cx = []; cy = []
    for b in range(nb):
        k = idx == b
        if k.sum() >= 2:
            cx.append(0.5 * (edges[b] + edges[b + 1])); cy.append(np.median(y[k]))
    return np.array(cx), np.array(cy)


def time_all(t, f, s, P, T0, half, inner, dmax, order=1, nb=60, verbose=True, mincov=0.6):
    tx, ty = fold_template(t, f, P, T0, half, inner, nb, order)
    ty = np.where(np.abs(tx) > inner, 0.0, ty)
    res = []
    n0 = int(np.floor((t.min() - T0) / P)) - 1; n1 = int(np.ceil((t.max() - T0) / P)) + 1
    cad = np.median(np.diff(t))
    for n in range(n0, n1 + 1):
        tn = T0 + n * P
        x, y, ok = local_detrend(t, f, tn, half, inner, order)
        if not ok:
            continue
        inn = np.abs(x) < inner
        cad = np.median(np.diff(np.sort(x))) if len(x) > 3 else cad
        cov = inn.sum() * cad / (2 * inner)
        lcov = ((x < 0) & inn).sum() * cad / inner; rcov = ((x > 0) & inn).sum() * cad / inner
        if cov < mincov or min(lcov, rcov) < 0.4:
            continue
        dt, et, amp, chi = template_time(x, y, tx, ty, dmax)
        sec = int(np.bincount(s[np.abs(t - tn) < half]).argmax())
        res.append(dict(n=n, tc=tn + dt, oc_min=dt * 1440, et_min=et * 1440, amp=amp, sector=sec, cov=cov))
        if verbose:
            print(f"  n={n:5d} s{sec:3d} tc={tn + dt:.5f} O-C={dt * 1440:+7.2f} +- {et * 1440:5.2f} min  amp={amp:.3f} cov={cov:.2f}")
    return res, (tx, ty)


def linfit(res, floor_min=0.3):
    n = np.array([r['n'] for r in res], float); tc = np.array([r['tc'] for r in res]); e = np.hypot(np.array([r['et_min'] for r in res]), floor_min) / 1440
    ok = np.isfinite(e)
    n, tc, e = n[ok], tc[ok], e[ok]
    w = 1 / e ** 2; piv = (w * n).sum() / w.sum()
    A = np.vstack([np.ones_like(n), n - piv]).T
    cov = np.linalg.inv(A.T @ (A * w[:, None])); c = cov @ (A.T @ (w * tc))
    r = tc - A @ c
    return dict(P=c[1], eP=math.sqrt(cov[1, 1]), T0=c[0] - c[1] * piv, Tpiv=c[0], eT=math.sqrt(cov[0, 0]), chi2=float((w * r ** 2).sum()), dof=len(n) - 2, res_min=r * 1440, n=n, e_min=e * 1440)
