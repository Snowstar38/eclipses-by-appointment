"""Independent second look at one staged orbit fold. NumPy only.

For each star: detrend the staged QLP curve with a running median, search a box
within +-0.3 percent of the Gaia DR4 orbital period, fit a trapezoid to the fold,
time every covered primary (and secondary) on its own, and compare the epoch with
the two conjunctions of the Gaia orbit using the full orbit covariance.
Writes one JSON record and one plain-text dossier per star.

    python second_look.py <staged-folder> <out-folder> [tic ...]
"""
import csv, json, math, sys, os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

ROOT = Path(sys.argv[1]); OUT = Path(sys.argv[2])


def read(p):
    with open(p, encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def wrap(x):
    return (x + 0.5) % 1 - 0.5


def mad_sigma(x):
    x = x[np.isfinite(x)]
    if len(x) < 5:
        return np.nan
    return 1.4826 * np.median(np.abs(x - np.median(x)))


def running_median(f, seg, k, mask=None):
    """Running median over k samples within each segment; masked samples are ignored."""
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
        kk = min(k, len(x) // 2 * 2 - 1)
        kk = max(kk, 3)
        h = kk // 2
        pad = np.concatenate([x[h:0:-1], x, x[-2:-h - 2:-1]])
        with np.errstate(all='ignore'):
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


def trap(x, T14, fin):
    """Unit-depth trapezoid, x in days from centre. fin = flat fraction of T14."""
    half = T14 / 2; flat = half * fin
    a = np.abs(x)
    out = np.zeros_like(a)
    out[a <= flat] = 1.0
    ramp = (a > flat) & (a < half)
    out[ramp] = (half - a[ramp]) / max(half - flat, 1e-9)
    return out


def box_search(t, y, sig, periods, durs):
    best = (-1,)
    tot = y.sum(); n = len(y)
    for P in periods:
        nb = int(np.clip(round(P / (durs[0] / 4)), 40, 4000))
        idx = ((t / P) % 1 * nb).astype(int) % nb
        s = np.bincount(idx, y, nb); c = np.bincount(idx, minlength=nb).astype(float)
        cs = np.concatenate([[0], np.cumsum(np.tile(s, 2))]); cc = np.concatenate([[0], np.cumsum(np.tile(c, 2))])
        for d in durs:
            w = max(1, int(round(d / P * nb)))
            if w >= nb // 3:
                continue
            S = cs[w:w + nb] - cs[:nb]; C = cc[w:w + nb] - cc[:nb]
            ok = (C >= 3) & (n - C >= 3)
            if not ok.any():
                continue
            with np.errstate(all='ignore'):
                depth = (tot - S) / (n - C) - S / C
                snr = depth / (sig * np.sqrt(1 / C + 1 / (n - C)))
            snr[~ok] = -1
            j = int(np.argmax(snr))
            if snr[j] > best[0]:
                best = (float(snr[j]), float(P), float(((j + w / 2) / nb) % 1 * P), float(d), float(depth[j]))
    return best


def fit_trap(x, y, T14s, fins):
    """x days from centre (wrapped), least-squares depth for each (T14, fin, small shift)."""
    best = (np.inf,)
    for T14 in T14s:
        for fin in fins:
            for sh in np.linspace(-0.12, 0.12, 7) * T14:
                m = trap(x - sh, T14, fin)
                den = (m * m).sum()
                if den <= 0:
                    continue
                a = (m * y).sum() / den
                chi = ((y - a * m) ** 2).sum()
                if chi < best[0]:
                    best = (chi, -a, T14, fin, sh)
    return best


def time_events(t, y, sec, sig, P, T0, depth, T14, fin):
    """Fit amplitude, local line and time shift for every covered event."""
    ev = []
    n0 = int(np.floor((t.min() - T0) / P)) - 1; n1 = int(np.ceil((t.max() - T0) / P)) + 1
    win = max(1.5 * T14, 0.12)
    dmax = max(0.4 * T14, 45 / 1440)
    grid = np.arange(-dmax, dmax + 1e-9, 1 / 1440)
    for n in range(n0, n1 + 1):
        tn = T0 + n * P
        m = np.abs(t - tn) < win
        if m.sum() < 8:
            continue
        x = t[m] - tn; yy = y[m]
        inn = np.abs(x) < T14 / 2
        cad = np.median(np.diff(np.sort(x))) if m.sum() > 2 else 10 / 1440
        cov = inn.sum() * cad / T14
        left = ((x > -0.75 * T14) & (x < 0)).sum() * cad / (0.75 * T14)
        right = ((x < 0.75 * T14) & (x > 0)).sum() * cad / (0.75 * T14)
        if cov < 0.5 or (~inn).sum() < 4:
            continue
        chis = np.empty(len(grid)); amps = np.empty(len(grid))
        A0 = np.ones_like(x); A1 = x
        for i, dt in enumerate(grid):
            M = np.vstack([A0, A1, -depth * trap(x - dt, T14, fin)]).T
            coef, *_ = np.linalg.lstsq(M, yy, rcond=None)
            chis[i] = ((yy - M @ coef) ** 2).sum(); amps[i] = coef[2]
        j = int(np.argmin(chis))
        edge = j == 0 or j == len(grid) - 1
        dof = max(len(x) - 4, 1)
        s2 = max(chis[j] / dof, 1e-12)
        if not edge:
            a, b, c = chis[j - 1], chis[j], chis[j + 1]
            curv = (a - 2 * b + c) / (grid[1] - grid[0]) ** 2
            dt = grid[j] - 0.5 * (c - a) / (a - 2 * b + c) * (grid[1] - grid[0]) if (a - 2 * b + c) > 0 else grid[j]
            et = math.sqrt(2 * s2 / curv) if curv > 0 else np.nan
        else:
            dt = grid[j]; et = np.nan
        M = np.vstack([A0, A1, -depth * trap(x - dt, T14, fin)]).T
        cov_m = np.linalg.pinv(M.T @ M) * s2
        amp = amps[j]; eamp = math.sqrt(max(cov_m[2, 2], 0))
        good = (not edge) and np.isfinite(et) and amp > 0.4 and amp / max(eamp, 1e-9) > 4 and min(left, right) > 0.3 and et < 0.25 * T14
        ev.append(dict(n=n, tc=tn + dt, et=et, amp=float(amp), eamp=float(eamp), cov=float(min(cov, 1.5)), sector=int(np.bincount(sec[m]).argmax()), good=bool(good), edge=bool(edge)))
    return ev


def linfit(ev):
    g = [e for e in ev if e['good']]
    if len(g) < 2:
        return None
    n = np.array([e['n'] for e in g], float); tc = np.array([e['tc'] for e in g]); et = np.array([e['et'] for e in g])
    et = np.hypot(et, 20 / 86400)
    if np.ptp(n) == 0:
        return None
    w = 1 / et ** 2
    piv = (w * n).sum() / w.sum()
    A = np.vstack([np.ones_like(n), n - piv]).T
    cov = np.linalg.inv(A.T @ (A * w[:, None]))
    coef = cov @ (A.T @ (w * tc))
    res = tc - A @ coef
    chi2 = float((w * res ** 2).sum()); dof = len(g) - 2
    scale = max(chi2 / dof, 1) if dof > 0 else 1
    return dict(P=float(coef[1]), eP=float(math.sqrt(cov[1, 1] * scale)), T0=float(coef[0] - coef[1] * piv), Tpiv=float(coef[0]), npiv=float(piv),
                eT=float(math.sqrt(cov[0, 0] * scale)), rms_min=float(np.sqrt(np.mean(res ** 2)) * 1440), chi2=chi2, dof=dof,
                res_min=[float(r * 1440) for r in res], n=[int(v) for v in n], et_min=[float(e * 1440) for e in et], sectors=[e['sector'] for e in g], nsec=len({e['sector'] for e in g}))


def conj(q, side):
    P, e, om, Tp = q
    v = (np.pi / 2 if side == 'A' else 3 * np.pi / 2) - om
    E = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(v / 2), np.sqrt(1 + e) * np.cos(v / 2))
    return Tp + ((E - e * np.sin(E)) / (2 * np.pi) % 1) * P


def orbit_check(orow, P, T0, eT, eP=0.0, Tpiv=None):
    """Phase of the measured epoch against the Gaia conjunctions, with the full covariance."""
    q = np.array([float(orow[k]) for k in ('period', 'eccentricity', 'arg_periastron', 't_periastron')])
    err = np.array([float(orow[k + '_error']) for k in ('period', 'eccentricity', 'arg_periastron', 't_periastron')])
    q[2] = np.deg2rad(q[2]); err[2] = np.deg2rad(err[2]); q[3] += 936.875
    C = np.eye(4)
    for j in range(1, 4):
        for i in range(j):
            try:
                C[i, j] = C[j, i] = float(orow[f'corr_{i}{j}'])
            except ValueError:
                pass
    cov = C * np.outer(err, err)
    n = round((q[3] - T0) / P); te = T0 + n * P
    out = {}
    for s in 'AB':
        d = wrap((te - conj(q, s)) / q[0])
        J = np.zeros(4)
        for k in range(4):
            h = max(err[k] * 1e-3, 1e-9); qq = q.copy(); qq[k] += h
            J[k] = wrap((te - conj(qq, s)) / qq[0] - d) / h
        out[s] = (float(d), float(math.sqrt(max(J @ cov @ J, 0))))
    s = min(out, key=lambda k: abs(out[k][0])); o = 'B' if s == 'A' else 'A'
    sep = (conj(q, o) - conj(q, s)) / q[0] % 1
    J = np.zeros(4)
    for k in range(4):
        h = max(err[k] * 1e-3, 1e-9); qq = q.copy(); qq[k] += h
        J[k] = wrap((conj(qq, o) - conj(qq, s)) / qq[0] % 1 - sep) / h
    carried = 0.0 if Tpiv is None else (te - Tpiv) / P
    sig = math.hypot(out[s][1], math.hypot(eT, carried * eP) / P)
    return dict(conj=s, dphi=out[s][0], sig_phase=sig, z_phase=out[s][0] / sig if sig > 0 else None, other_dphi=out[o][0],
                pred_sec=float(sep), sig_sec=float(math.sqrt(max(J @ cov @ J, 0))), e=float(q[1]), ee=float(err[1]), omega_deg=float(np.rad2deg(q[2])), eomega_deg=float(np.rad2deg(err[2])),
                Pg=float(q[0]), ePg=float(err[0]), cycles_from_gaia_epoch=int(n))


def binfold(x, y, lo, hi, nb):
    idx = np.floor((x - lo) / (hi - lo) * nb).astype(int)
    ok = (idx >= 0) & (idx < nb)
    s = np.bincount(idx[ok], y[ok], nb); c = np.bincount(idx[ok], minlength=nb)
    with np.errstate(all='ignore'):
        return np.where(c > 0, s / c, np.nan), c


def analyse(tic, batch, q, orow):
    z = np.load(ROOT / 'curves' / f'{batch}.npz', allow_pickle=False)
    t = z[tic + '_t'].astype(float); f = z[tic + '_f'].astype(float); s = z[tic + '_s'].astype(int); g = z[tic + '_g'].astype(int)
    ok = np.isfinite(t) & np.isfinite(f)
    t, f, s, g = t[ok], f[ok], s[ok], g[ok]
    o = np.argsort(t); t, f, s, g = t[o], f[o], s[o], g[o]
    seg = s * 100 + g
    Pg = float(orow['period']); ePg = float(orow['period_error'])
    dur0 = float(q['dur_h']) / 24 if q.get('dur_h') else 0.15
    dur0 = float(np.clip(dur0, 0.04, 0.6))
    cad = np.median(np.diff(t)); k = int(round(np.clip(3.5 * dur0, 1.0, 3.0) / cad)) | 1
    R = dict(tic=tic, n_points=int(len(t)), sectors=sorted({int(v) for v in s}), Pg=Pg, ePg=ePg, tag=q['tag'])
    y = f / running_median(f, seg, k) - 1
    sig = mad_sigma(y)
    # period search around the Gaia orbit
    base = np.ptp(t)
    durs = [d / 24 for d in (1.5, 2.5, 4, 6, 9, 13) if d / 24 < 0.2 * Pg]
    dP = min(durs[0]) if False else durs[0] * Pg / (3 * base)
    half = max(0.003 * Pg, 6 * ePg)
    half = min(half, 0.01 * Pg)
    periods = Pg + np.arange(-half, half + dP, dP)
    snr, P, tph, dur, dep = box_search(t, y, sig, periods, durs)
    ctrl = [box_search(t, y, sig, np.array([Pg * fac]), durs)[0] for fac in (0.7391, 0.8173, 0.9127, 1.0931, 1.1873, 1.3147)]
    R['scan'] = dict(snr=snr, P=P, dur_h=dur * 24, depth_ppt=dep * 1e3, n_trials=len(periods), ctrl_max=float(max(ctrl)), ctrl_median=float(np.median(ctrl)),
                     snr_half=box_search(t, y, sig, Pg / 2 + np.arange(-half, half + dP, dP) / 2, durs)[0],
                     snr_double=box_search(t, y, sig, np.array([2 * P]), durs)[0])
    T0 = tph + math.floor((np.median(t) - tph) / P) * P
    # refine: mask the dip, re-detrend, remove the orbital wave, fit trapezoids
    dur_box = dur
    T14cap = 0.25 * P

    def harmonics(yy, T0_, halfw, sec_phase=0.5, sec_halfw=None):
        ph_ = wrap((t - T0_) / P)
        msk = (np.abs(ph_) * P < halfw) | (np.abs(wrap(ph_ - sec_phase)) * P < (halfw if sec_halfw is None else sec_halfw))
        cols = [np.ones_like(ph_)]
        for kk in (1, 2, 3):
            cols += [np.cos(2 * np.pi * kk * ph_), np.sin(2 * np.pi * kk * ph_)]
        A_ = np.vstack(cols).T
        if (~msk).sum() < 30:
            return np.zeros_like(yy), np.zeros(7), msk
        cf, *_ = np.linalg.lstsq(A_[~msk], yy[~msk], rcond=None)
        return A_ @ cf, cf, msk

    for it in range(2):
        ph = wrap((t - T0) / P) * P
        mask = np.abs(ph) < 0.75 * dur
        y = f / running_median(f, seg, k, mask) - 1
        sig = mad_sigma(y[~mask])
        wave, coef, hm = harmonics(y, T0, 0.75 * dur)
        m = np.abs(ph) < 2.0 * dur
        T14s = np.unique(np.minimum(dur_box * np.array([0.5, 0.65, 0.8, 0.9, 1.0, 1.15, 1.3, 1.6]), T14cap))
        fins = [0.05, 0.25, 0.45, 0.65, 0.85]
        chi, depth, T14, fin, sh = fit_trap(ph[m], y[m] - np.median(y[~mask]), T14s, fins)
        chiw, depth_w, T14w, finw, shw = fit_trap(ph[m], (y - wave)[m], T14s, fins)
        half_range = float(np.ptp(wave) / 2)
        use_wave = half_range > max(0.25 * max(depth_w, 0), 0.003)
        if use_wave:
            T0 += shw; dur = T14w
        else:
            T0 += sh; dur = T14
    R.update(sigma_ppt=sig * 1e3, depth_plain_ppt=depth * 1e3, T14_plain_h=T14 * 24)
    if use_wave:
        depth, T14, fin = depth_w, T14w, finw
    R.update(depth_ppt=depth * 1e3, T14_h=T14 * 24, fin=fin)
    y_plain = y
    if use_wave:
        y = y - wave
    depth = max(depth, 1e-5)
    # secondary: deepest other box away from the primary
    ph = wrap((t - T0) / P)
    away = np.abs(ph) * P > 1.2 * T14
    nb = int(np.clip(round(P / (T14 / 6)), 60, 3000))
    prof, cnt = binfold(ph[away] % 1, y[away], 0, 1, nb)
    w = max(1, int(round(T14 / P * nb)))
    filled = np.where(np.isfinite(prof), prof, 0.0); have = np.isfinite(prof).astype(float)
    cs = np.concatenate([[0], np.cumsum(np.tile(filled * cnt, 2))]); cc = np.concatenate([[0], np.cumsum(np.tile(cnt.astype(float), 2))])
    S = cs[w:w + nb] - cs[:nb]; Cn = cc[w:w + nb] - cc[:nb]
    with np.errstate(all='ignore'):
        mean = np.where(Cn > 5, S / Cn, np.nan)
    base_lvl = np.nanmedian(prof)
    zsec = (base_lvl - mean) / (sig / np.sqrt(np.maximum(Cn, 1)))
    cen = ((np.arange(nb) + w / 2) / nb) % 1
    valid = np.isfinite(zsec) & (np.abs(wrap(cen)) * P > 1.7 * T14)
    sec = None
    if valid.any():
        j = int(np.nanargmax(np.where(valid, zsec, -np.inf)))
        sph = cen[j]
        xs = wrap(ph - sph) * P
        m = np.abs(xs) < 2 * T14
        if m.sum() > 20:
            chi, d2, T2, fin2, sh2 = fit_trap(xs[m], y[m] - base_lvl, T14 * np.array([0.5, 0.7, 0.85, 1.0, 1.2, 1.5, 2.0]), [0.05, 0.35, 0.65, 0.85])
            sph = (sph + sh2 / P) % 1
            inn = np.abs(wrap(ph - sph) * P) < T2 / 2
            esec = sig / math.sqrt(max(inn.sum(), 1)) * 1.5
            sec = dict(phase=float(sph), depth_ppt=float(d2 * 1e3), T14_h=float(T2 * 24), fin=fin2, snr=float(d2 / esec), box_z=float(zsec[j]))
            # robustness: scatter of box z over all phases
            R['sec_noise_z'] = float(mad_sigma(zsec[valid]))
    R['secondary'] = sec
    has_sec = bool(sec and sec['snr'] > 8 and sec['box_z'] > 6 * max(R.get('sec_noise_z', 1), 1) and sec['depth_ppt'] > 0)
    R['secondary_detected'] = has_sec
    # harmonics out of eclipse, with the secondary masked where it was found
    ph = wrap((t - T0) / P)
    wave2, coef, mask = harmonics(y_plain, T0, 0.65 * T14, sec['phase'] if has_sec else 0.5, 0.65 * sec['T14_h'] / 24 if has_sec else None)
    R['harmonics_ppt'] = dict(cos1=coef[1] * 1e3, sin1=coef[2] * 1e3, cos2=coef[3] * 1e3, sin2=coef[4] * 1e3, cos3=coef[5] * 1e3, sin3=coef[6] * 1e3,
                              half_range=float(np.ptp(wave2) / 2 * 1e3), scatter_after=float(mad_sigma((y_plain - wave2)[~mask]) * 1e3))
    R['depth_wave_removed_ppt'] = depth_w * 1e3
    R['measured_on'] = 'wave-removed' if use_wave else 'plain'
    use = y
    yw = y
    wave = wave if use_wave else np.zeros_like(y)
    y = y_plain
    # brightening beside the dip, on the plain curve
    xs = wrap((t - T0) / P) * P
    far = np.abs(xs) > 3 * T14
    R['brightening_ratio'] = None
    if far.sum() > 10:
        lvl = np.median(y[far]); best_b = None
        for lo_, hi_ in ((-2.0 * T14, -0.6 * T14), (0.6 * T14, 2.0 * T14)):
            mm = (xs > lo_) & (xs < hi_)
            if mm.sum() > 8:
                b_ = float(np.mean(y[mm]) - lvl); z_ = b_ / (sig / math.sqrt(mm.sum()))
                if best_b is None or b_ > best_b[0]:
                    best_b = (b_, z_)
        if best_b:
            R['brightening_ratio'] = best_b[0] / depth; R['brightening_z'] = best_b[1]
    R['frac_duration'] = T14 / P
    # events
    ev = time_events(t, use, s, sig, P, T0, depth, T14, fin)
    lf = linfit(ev)
    R['n_covered'] = len(ev); R['n_good'] = sum(e['good'] for e in ev)
    if lf:
        # one pass of outlier flagging
        P2, T02 = lf['P'], lf['T0']
        if abs(P2 - P) < 3 * dP + 5 * lf['eP']:
            P, T0 = P2, T02 + round((np.median(t) - T02) / P2) * P2
        R['line'] = {k: lf[k] for k in ('P', 'eP', 'T0', 'eT', 'rms_min', 'chi2', 'dof', 'nsec', 'npiv', 'Tpiv')}
        bysec = {}
        for n_, r_, e_, s_ in zip(lf['n'], lf['res_min'], lf['et_min'], lf['sectors']):
            bysec.setdefault(s_, []).append((r_, e_))
        R['oc_by_sector_min'] = {str(k_): [float(np.average([a for a, b in v], weights=[1 / b ** 2 for a, b in v])), float(1 / math.sqrt(sum(1 / b ** 2 for a, b in v))), len(v)] for k_, v in sorted(bysec.items())}
    else:
        R['line'] = None
    R['P'] = P; R['T0'] = T0
    gd = [e for e in ev if e['good']]
    if gd:
        amps = np.array([e['amp'] for e in gd]); ea = np.array([e['eamp'] for e in gd]); par = np.array([e['n'] % 2 for e in gd])
        R['amp_scatter'] = float(np.std(amps)); R['amp_chi2_red'] = float(np.sum(((amps - np.average(amps, weights=1 / ea ** 2)) / ea) ** 2) / max(len(amps) - 1, 1))
        oe = {}
        for p_ in (0, 1):
            if (par == p_).sum():
                wv = 1 / ea[par == p_] ** 2
                oe[p_] = (float(np.sum(wv * amps[par == p_]) / wv.sum() * depth * 1e3), float(depth * 1e3 / math.sqrt(wv.sum())), int((par == p_).sum()))
        R['odd_even'] = dict(even=oe.get(0), odd=oe.get(1), sigma=float((oe[0][0] - oe[1][0]) / math.hypot(oe[0][1], oe[1][1])) if len(oe) == 2 else None)
        bs = {}
        for e in gd:
            bs.setdefault(e['sector'], []).append(e)
        R['depth_by_sector_ppt'] = {str(k_): [float(np.average([e['amp'] for e in v], weights=[1 / e['eamp'] ** 2 for e in v]) * depth * 1e3), float(depth * 1e3 / math.sqrt(sum(1 / e['eamp'] ** 2 for e in v))), len(v)] for k_, v in sorted(bs.items())}
    R['events'] = [dict(n=int(round((e['tc'] - T0) / P)), tc=round(e['tc'], 5), et_min=None if not np.isfinite(e['et']) else round(e['et'] * 1440, 2), amp=round(e['amp'], 3), eamp=round(e['eamp'], 3), sector=e['sector'], good=e['good']) for e in ev]
    # secondary times
    if has_sec:
        ev2 = time_events(t, use, s, sig, P, T0 + sec['phase'] * P, sec['depth_ppt'] / 1e3, sec['T14_h'] / 24, sec['fin'])
        g2 = [e for e in ev2 if e['good']]
        bs = {}
        for e in g2:
            bs.setdefault(e['sector'], []).append(e)
        R['sec_phase_by_sector'] = {str(k_): [float(sec['phase'] + np.average([(e['tc'] - (T0 + sec['phase'] * P + e['n'] * P)) / P for e in v], weights=[1 / max(e['et'], 1e-4) ** 2 for e in v])),
                                              float(1 / math.sqrt(sum(1 / max(e['et'], 1e-4) ** 2 for e in v)) / P), len(v)] for k_, v in sorted(bs.items())}
        R['n_good_secondary'] = len(g2)
    # orbit
    if lf:
        R['orbit'] = orbit_check(orow, P, T0, lf['eT'], lf['eP'], lf['Tpiv'])
        R['dP_sigma'] = (P - Pg) / math.hypot(ePg, lf['eP'])
    else:
        R['orbit'] = orbit_check(orow, P, T0, 0.1 * T14)
        R['dP_sigma'] = None
    R['orbit']['solution'] = orow['solution']
    # residual dips away from the eclipses
    model = wave.copy()
    ph = wrap((t - T0) / P)
    model -= depth * trap(ph * P, T14, fin)
    emask = np.abs(ph) * P < 0.8 * T14
    if has_sec:
        xs2 = wrap(ph - sec['phase']) * P
        model -= sec['depth_ppt'] / 1e3 * trap(xs2, sec['T14_h'] / 24, sec['fin'])
        emask |= np.abs(xs2) < 0.8 * sec['T14_h'] / 24
    r = y - model
    sr = mad_sigma(r[~emask])
    low = (r < -3.0 * sr) & ~emask
    dips = []
    i = 0; N = len(t)
    while i < N:
        if low[i]:
            j = i
            while j + 1 < N and seg[j + 1] == seg[i] and (low[j + 1] or (j + 2 < N and low[j + 2] and seg[j + 2] == seg[i] and not emask[j + 1])) and t[j + 1] - t[j] < 0.05:
                j += 1
            n_ = j - i + 1
            z_ = -r[i:j + 1].sum() / (sr * math.sqrt(n_))
            si = np.where(seg == seg[i])[0]
            edge_d = min(t[i] - t[si[0]], t[si[-1]] - t[j])
            if n_ >= 4 and z_ >= 9 and edge_d > 0.4:
                dips.append(dict(t=round(float(t[i:j + 1].mean()), 4), phase=round(float(((t[i:j + 1].mean() - T0) / P) % 1), 4), depth_ppt=round(float(-r[i:j + 1].min() * 1e3), 2), dur_h=round(float((t[j] - t[i] + cad) * 24), 2), z=round(float(z_), 1), sector=int(s[i])))
            i = j + 1
        else:
            i += 1
    R['residual_sigma_ppt'] = sr * 1e3
    R['extra_dips'] = sorted(dips, key=lambda d: -d['z'])[:12]; R['n_extra_dips'] = len(dips)
    # folds for the dossier
    xs = ph * P * 24
    pf, pc = binfold(xs, use, -2.0 * T14 * 24, 2.0 * T14 * 24, 32)
    R['fold_primary'] = dict(hours=[round(-2.0 * T14 * 24 + (i + 0.5) * 4 * T14 * 24 / 32, 2) for i in range(32)], ppt=[None if not np.isfinite(v) else round(v * 1e3, 2) for v in pf], n=[int(v) for v in pc])
    ff_, fc_ = binfold(ph % 1, y, 0, 1, 50)
    R['fold_full_50'] = [None if not np.isfinite(v) else round(v * 1e3, 2) for v in ff_]
    if sec:
        xs2 = wrap(ph - sec['phase']) * P * 24
        w2 = max(sec['T14_h'], T14 * 24)
        sf, sc = binfold(xs2, use, -2.0 * w2, 2.0 * w2, 24)
        R['fold_secondary'] = dict(hours=[round(-2.0 * w2 + (i + 0.5) * 4 * w2 / 24, 2) for i in range(24)], ppt=[None if not np.isfinite(v) else round(v * 1e3, 2) for v in sf])
    # fold on twice the period: the two parities side by side
    for par_ in (0, 1):
        xp = wrap((t - T0 - par_ * P) / (2 * P)) * 2 * P * 24
        pf2, _ = binfold(xp, use, -1.0 * T14 * 24, 1.0 * T14 * 24, 12)
        R[f'fold_parity{par_}'] = [None if not np.isfinite(v) else round(v * 1e3, 2) for v in pf2]
    return R


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def run(args):
    tic, batch, q, orow = args
    try:
        R = analyse(tic, batch, q, orow)
    except Exception as ex:
        import traceback
        R = dict(tic=tic, error=repr(ex), trace=traceback.format_exc()[-800:])
    (OUT / 'json').mkdir(parents=True, exist_ok=True)
    (OUT / 'json' / f'{tic}.json').write_text(json.dumps(clean(R), separators=(',', ':')) + '\n')
    return tic, 'error' in R


if __name__ == '__main__':
    Q = read(ROOT / 'queue.csv'); O = {r['tic']: r for r in read(ROOT / 'orbits' / 'orbit-inputs.csv')}
    want = set(sys.argv[3:])
    jobs = [(q['tic'], q['batch'], q, O[q['tic']]) for q in Q if not want or q['tic'] in want]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for i, (tic, bad) in enumerate(pool.map(run, jobs, chunksize=2)):
            if bad:
                print('ERROR', tic, flush=True)
            if (i + 1) % 40 == 0:
                print(i + 1, 'done', flush=True)
