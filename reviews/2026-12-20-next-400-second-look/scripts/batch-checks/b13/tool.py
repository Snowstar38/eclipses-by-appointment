"""Hand checks for batches 13 and 14. NumPy only. Usage: python3 -I tool.py <cmd> <batch> <tic> [args]"""
import sys, json, math, csv
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

ROOT = '/home/user/eclipses-by-appointment/reviews/2026-12-20-next-400'


def load(batch, tic):
    z = np.load(f'{ROOT}/curves/{batch}.npz', allow_pickle=False)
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


def orbit(tic):
    with open(f'{ROOT}/orbits/orbit-inputs.csv', encoding='utf-8-sig') as fh:
        for r in csv.DictReader(fh):
            if r['tic'] == tic:
                return r


def conj(P, e, om, Tp, side):
    v = (np.pi / 2 if side == 'A' else 3 * np.pi / 2) - om
    E = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(v / 2), np.sqrt(1 + e) * np.cos(v / 2))
    return Tp + ((E - e * np.sin(E)) / (2 * np.pi) % 1) * P


def conj_phase(tic, P, T0, n_mc=4000, seed=1):
    """Phase offset of epoch T0 (period P) from Gaia conj A and B, propagated to the Gaia epoch with P. MC errors with covariance."""
    o = orbit(tic)
    q = np.array([float(o[k]) for k in ('period', 'eccentricity', 'arg_periastron', 't_periastron')])
    err = np.array([float(o[k + '_error']) for k in ('period', 'eccentricity', 'arg_periastron', 't_periastron')])
    q[2] = np.deg2rad(q[2]); err[2] = np.deg2rad(err[2]); q[3] += 936.875
    C = np.eye(4)
    for j in range(1, 4):
        for i in range(j):
            try:
                C[i, j] = C[j, i] = float(o[f'corr_{i}{j}'])
            except ValueError:
                pass
    cov = C * np.outer(err, err)
    n = round((q[3] - T0) / P); te = T0 + n * P
    out = {}
    rng = np.random.default_rng(seed)
    try:
        L = np.linalg.cholesky(cov + np.eye(4) * 1e-18)
    except np.linalg.LinAlgError:
        L = np.diag(err)
    for sd in 'AB':
        d0 = wrap((te - conj(*q, sd)) / q[0])
        ds = []
        for _ in range(n_mc):
            qq = q + L @ rng.standard_normal(4)
            qq[1] = min(max(qq[1], 0), 0.95)
            ds.append(wrap((te - conj(*qq, sd)) / qq[0] - d0))
        out[sd] = (float(d0), float(mad(np.array(ds))))
    return out, n, q, err


def fold_bins(x, y, lo, hi, nb):
    idx = np.floor((x - lo) / (hi - lo) * nb).astype(int)
    ok = (idx >= 0) & (idx < nb)
    s = np.bincount(idx[ok], y[ok], nb); c = np.bincount(idx[ok], minlength=nb)
    with np.errstate(all='ignore'):
        return np.where(c > 0, s / c, np.nan), c


def fmt(a, d=1):
    return ' '.join('-' if not np.isfinite(v) else f'{v:.{d}f}' for v in a)


def cmd_events(batch, tic, P, T0, half_h, det_d=None, nb=24, phase_off=0.0, only=None):
    """Print each event window (binned, ppt) around T0+n*P (+phase_off*P)."""
    t, f, s, g = load(batch, tic)
    seg = s * 100 + g
    P = float(P); T0 = float(T0) + float(phase_off) * P; half = float(half_h) / 24
    if det_d:
        ph = wrap((t - T0) / P) * P
        tr = runmed(t, f, seg, float(det_d), np.abs(ph) < half * 0.6)
        y = (f / tr - 1) * 1e3
    else:
        y = (f / np.nanmedian(f) - 1) * 1e3
    n0 = int(np.floor((t.min() - T0) / P)) - 1; n1 = int(np.ceil((t.max() - T0) / P)) + 1
    print(f'{tic} P={P} T0={T0:.4f} window +-{half_h} h, {nb} bins, ppt; scatter {mad(np.diff(y))/1.414:.2f}')
    for n in range(n0, n1 + 1):
        tn = T0 + n * P
        m = np.abs(t - tn) < half
        if m.sum() < 6:
            continue
        if only and str(s[m][0]) not in only.split(','):
            continue
        b, c = fold_bins((t[m] - tn) * 24, y[m], -float(half_h), float(half_h), int(nb))
        if not det_d:
            b = b - np.nanmedian(b)
        print(f'n={n:5d} s{s[m][0]:3d} t={tn:.3f} npt={m.sum():3d}: {fmt(b)}')


def cmd_fold(batch, tic, P, T0, nb=100, det_d=None, sectors=None, mask_h=None):
    t, f, s, g = load(batch, tic)
    seg = s * 100 + g
    P = float(P); T0 = float(T0)
    if det_d:
        msk = None
        if mask_h:
            msk = np.abs(wrap((t - T0) / P) * P) < float(mask_h) / 24
        y = (f / runmed(t, f, seg, float(det_d), msk) - 1) * 1e3
    else:
        y = np.empty_like(f)
        for sid in np.unique(seg):
            i = seg == sid
            y[i] = (f[i] / np.nanmedian(f[i]) - 1) * 1e3
    allsec = [int(v) for v in sorted(set(s))]
    if sectors == 'each':
        groups = [[v] for v in allsec] + [allsec]
    elif sectors:
        groups = [[int(v) for v in sectors.split(',')]]
    else:
        groups = [allsec]
    ph = ((t - T0) / P) % 1
    for grp in groups:
        m = np.isin(s, grp)
        b, c = fold_bins(ph[m], y[m], 0, 1, int(nb))
        print(f'sectors {grp} npt {m.sum()} : {fmt(b)}')


def cmd_harm(batch, tic, P, T0):
    """Per-sector 3-harmonic fit of the plain (segment-normalised) curve; prints amplitude and phase of minimum."""
    t, f, s, g = load(batch, tic)
    P = float(P); T0 = float(T0)
    seg = s * 100 + g
    y = np.empty_like(f)
    for sid in np.unique(seg):
        i = seg == sid
        y[i] = (f[i] / np.nanmedian(f[i]) - 1) * 1e3
    ph = (t - T0) / P
    print(f'{tic} P={P} T0={T0}')
    for grp in [[v] for v in sorted(set(s))] + [sorted(set(s))]:
        m = np.isin(s, grp)
        if m.sum() < 200:
            continue
        cols = [np.ones(m.sum())]
        for k in (1, 2, 3):
            cols += [np.cos(2 * np.pi * k * ph[m]), np.sin(2 * np.pi * k * ph[m])]
        # per segment linear trend terms to absorb slow drifts
        for sid in np.unique(seg[m]):
            i = seg[m] == sid
            tt = np.where(i, t[m] - t[m][i].mean(), 0.0)
            cols += [tt]
        A = np.vstack(cols).T
        cf, *_ = np.linalg.lstsq(A, y[m], rcond=None)
        res = y[m] - A @ cf
        grid = np.linspace(0, 1, 2000, endpoint=False)
        w = sum(cf[2 * k - 1] * np.cos(2 * np.pi * k * grid) + cf[2 * k] * np.sin(2 * np.pi * k * grid) for k in (1, 2, 3))
        imin = np.argmin(w); imax = np.argmax(w)
        a1 = math.hypot(cf[1], cf[2]); a2 = math.hypot(cf[3], cf[4])
        # phases of minimum of each harmonic
        p1 = (math.atan2(-cf[2], -cf[1]) / (2 * np.pi)) % 1
        p2 = (math.atan2(-cf[4], -cf[3]) / (2 * np.pi) / 2) % 0.5
        # second minimum
        far = np.abs(wrap(grid - grid[imin])) > 0.25
        i2 = np.where(far)[0][np.argmin(w[far])]
        print(f'  s{grp if len(grp) > 1 else grp[0]}: n={m.sum()} A1={a1:.2f} (min at {p1:.3f}) A2={a2:.2f} (min at {p2:.3f}) | wave min {w[imin]:.1f} at {grid[imin]:.3f}, 2nd min {w[i2]:.1f} at {grid[i2]:.3f}, max {w[imax]:.1f} at {grid[imax]:.3f}, resid rms {mad(res):.2f}')


def cmd_ls(batch, tic, fmin, fmax, nf=4000, det_d=None, sectors=None):
    """Simple sinusoid periodogram (power = amplitude) between frequencies, c/d."""
    t, f, s, g = load(batch, tic)
    seg = s * 100 + g
    if det_d:
        y = (f / runmed(t, f, seg, float(det_d)) - 1) * 1e3
    else:
        y = np.empty_like(f)
        for sid in np.unique(seg):
            i = seg == sid
            y[i] = (f[i] / np.nanmedian(f[i]) - 1) * 1e3
    if sectors:
        m = np.isin(s, [int(v) for v in sectors.split(',')])
        t, y = t[m], y[m]
    y = y - np.mean(y)
    fr = np.linspace(float(fmin), float(fmax), int(nf))
    amp = np.empty(len(fr))
    for i, v in enumerate(fr):
        c = np.cos(2 * np.pi * v * t); sn = np.sin(2 * np.pi * v * t)
        a = 2 * (y * c).mean(); b = 2 * (y * sn).mean()
        amp[i] = math.hypot(a, b)
    o = np.argsort(amp)[::-1]
    print(f'{tic} span {t.min():.1f}-{t.max():.1f}, n={len(t)}')
    seen = []
    for i in o:
        if all(abs(fr[i] - v) > (float(fmax) - float(fmin)) / 200 for v in seen):
            seen.append(fr[i]); print(f'  f={fr[i]:.6f} c/d  P={1/fr[i]:.6f} d  amp={amp[i]:.3f} ppt')
        if len(seen) >= 8:
            break


def cmd_raw(batch, tic, t0, t1, step=1):
    t, f, s, g = load(batch, tic)
    m = (t >= float(t0)) & (t <= float(t1))
    med = np.nanmedian(f[m]) if m.any() else 1
    for a, b, c, d in list(zip(t[m], f[m], s[m], g[m]))[::int(step)]:
        print(f'{a:.4f} {(b/med-1)*1e3:8.2f} s{c} g{d}')


def cmd_info(batch, tic):
    t, f, s, g = load(batch, tic)
    for sec in sorted(set(s)):
        m = s == sec
        for gg in sorted(set(g[m])):
            mm = m & (g == gg)
            print(f's{sec} g{gg}: {t[mm].min():.3f}-{t[mm].max():.3f} n={mm.sum()} cad={np.median(np.diff(t[mm]))*1440:.1f} min, med {np.median(f[mm]):.4f}, mad {mad(f[mm])*1e3:.2f} ppt')


def cmd_conj(batch, tic, P, T0):
    out, n, q, err = conj_phase(tic, float(P), float(T0))
    print(f'{tic} P={P} T0={T0}: cycles to Gaia epoch {n}; from A {out["A"][0]:+.4f} +- {out["A"][1]:.4f}; from B {out["B"][0]:+.4f} +- {out["B"][1]:.4f}; Gaia P={q[0]:.6f}+-{err[0]:.6f} e={q[1]:.3f} om={np.rad2deg(q[2]):.0f}')


if __name__ == '__main__':
    cmd = sys.argv[1]
    kw = {}
    pos = []
    for a in sys.argv[2:]:
        if '=' in a and not a.startswith('-'):
            k, v = a.split('=', 1); kw[k] = v
        else:
            pos.append(a)
    globals()['cmd_' + cmd](*pos, **kw)
