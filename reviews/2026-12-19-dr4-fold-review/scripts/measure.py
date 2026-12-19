"""Measure the eclipses of each lead on its QLP light curves and compare with the Gaia DR4 orbit.
python3 -I measure.py [tic ...]   -> /home/user/data/res/<tic>.json"""
import sys, os, json, csv, math, time, traceback
sys.path.insert(0, '/home/user/work')
import numpy as np
import eclib as E

KIT = '/home/user/kit'; RES = '/home/user/data/res'
os.makedirs(RES, exist_ok=True)
TG = None


def rows():
    out = {}
    for f, q in (('01-eye-read.csv', '01'), ('02-needs-eye-review.csv', '02')):
        for r in csv.DictReader(open(f'{KIT}/{f}', encoding='utf-8-sig')):
            if r['tic'] not in out: r['queue'] = q; out[r['tic']] = r
    return out


def binned(x, y, lo, hi, nb):
    b = np.floor((x - lo) / (hi - lo) * nb).astype(int); ok = (b >= 0) & (b < nb)
    cnt = np.bincount(b[ok], minlength=nb); sm = np.bincount(b[ok], y[ok], nb)
    with np.errstate(invalid='ignore', divide='ignore'): m = np.where(cnt > 0, sm / cnt, np.nan)
    return [None if not np.isfinite(v) else round(float(v), 6) for v in m], cnt


def amp_fit(x, y, w, T14, fin, c=0.0):
    """Weighted LSQ amplitude of a unit trapezoid centred at c on baseline-1 data: returns depth, error."""
    m = E.trap(x - c, T14, fin)
    S = np.sum(w); Sm = np.sum(w * m); Smm = np.sum(w * m * m); Sy = np.sum(w * y); Smy = np.sum(w * m * y)
    det = S * Smm - Sm * Sm
    if det <= 0: return 0.0, 1e9, 1.0
    A = (Sm * Sy - S * Smy) / det; b = (Sy + A * Sm) / S
    r = y - (b - A * m); red = max(1.0, float(np.sum(w * r * r)) / max(1, len(y) - 2))
    return float(A), float(math.sqrt(S / det) * math.sqrt(red)), float(b)


def harm_remove(t, f, s, gseg, P, T0, ecl=None, sec_phase=0.5, order=3):
    """Divide out, sector by sector, a harmonic series of the orbital phase (orders 1..order, one level per
    segment). First pass (ecl None): both conjunction windows (+-0.04 P) are left out of the fit. Later passes:
    ecl = (depth1, T14_1, fin1, depth2, T14_2, fin2) is added back before fitting, and every point is used."""
    out = f.copy(); amp = {}
    ph = ((t - T0) / P) % 1.0
    x1 = ((ph + 0.5) % 1 - 0.5) * P; x2 = ((ph - sec_phase + 0.5) % 1 - 0.5) * P
    if ecl is None:
        use = (np.abs(x1) > 0.04 * P) & (np.abs(x2) > 0.04 * P); fc = f
    else:
        d1, T1, f1, d2, T2, f2 = ecl
        fc = f + d1 * E.trap(x1, T1, f1) + (d2 * E.trap(x2, T2, f2) if d2 > 0 else 0); use = np.ones(len(t), bool)
    for sec in np.unique(s):
        i = np.where(s == sec)[0]
        if t[i].max() - t[i].min() < 1.5 * P or use[i].sum() < 60: continue
        a = 2 * np.pi * ph[i]
        segs = np.unique(gseg[i])
        cols = [(gseg[i] == k).astype(float) for k in segs]
        for k in range(1, order + 1): cols += [np.cos(k * a), np.sin(k * a)]
        M = np.array(cols).T
        w = use[i].copy()
        for _ in range(3):
            co, *_ = np.linalg.lstsq(M[w], fc[i][w], rcond=None)
            r = fc[i] - M @ co; sd = 1.4826 * np.median(np.abs(r[w] - np.median(r[w]))) + 1e-9
            w = use[i] & (np.abs(r) < 4 * sd)
            if w.sum() < 40: break
        model = M @ co
        base = M[:, :len(segs)] @ co[:len(segs)]
        out[i] = f[i] / np.maximum(model / base, 0.2)
        h = co[len(segs):]; amp[int(sec)] = [float(np.hypot(h[2 * k], h[2 * k + 1])) for k in range(order)]
    return out, amp


def measure(tic, row, g, prewhiten=False, T0force=None):
    L = E.load_star(tic)
    if L is None: return dict(tic=tic, status='no_data')
    t, f, s, gseg = L['t'], L['f'], L['s'], L['g']
    o = np.argsort(t); t, f, s, gseg = t[o], f[o], s[o], gseg[o]
    P0 = float(row['fold_period_d']); dur0 = max(float(row['dur_h']) / 24, 0.03)
    if row['tag'] == 'P2': P0 *= 2   # the list's fold is at half the Gaia period: measure on the orbital period, the other eclipse is then the secondary
    dur0 = min(dur0, 0.12 * P0)
    res = dict(tic=tic, queue=row['queue'], P_list=P0, P_gaia_list=float(row['gaia_period_d']), n_points=int(len(t)), sectors_data=sorted(set(int(x) for x in s)),
               meta={str(k): v for k, v in L['meta'].items()})
    base = t.max() - t.min()
    # 1. unmasked detrend, period scan around the listed fold period
    W = max(1.0, 4 * dur0)
    y, sig = E.detrend(t, f, gseg, np.zeros(len(t), bool), W)
    w = 1 / sig ** 2
    step = 0.2 * dur0 * P0 / max(base, 20.0)
    half = max(6e-4 * P0, 3 * step)
    nper = int(min(2001, max(41, 2 * half / step + 1)))
    periods = np.linspace(P0 - half, P0 + half, nper)
    snr, dep, t0s = E.box_scan(t, y, w, periods, dur0)
    k = int(np.argmax(snr)); P1 = float(periods[k]); T0 = float(t0s[k])
    res['scan'] = dict(P=P1, snr=float(snr[k]), depth=float(dep[k]), snr_median=float(np.median(snr)), n_trials=nper, half_range=half)
    # control periods: the same box search at 60 unrelated periods gives the noise level of the statistic
    rng = np.random.default_rng(int(tic) % (2 ** 31))
    ctrl = P0 * rng.uniform(0.61, 1.63, 60); ctrl = ctrl[(np.abs(ctrl / P0 - 1) > 0.02) & (np.abs(ctrl / P0 - 0.5) > 0.01) & (np.abs(ctrl / P0 - 1.5) > 0.01) & (np.abs(ctrl / P0 - 2 / 3.) > 0.01) & (np.abs(ctrl / P0 - 4 / 3.) > 0.01)]
    cs, _, _ = E.box_scan(t, y, w, ctrl, dur0)
    res['scan']['ctrl_median'] = float(np.median(cs)); res['scan']['ctrl_max'] = float(np.max(cs))
    res['scan']['ctrl_mad'] = float(1.4826 * np.median(np.abs(cs - np.median(cs))))
    T14, fin, depth = dur0, 0.5, max(float(dep[k]), 1e-4)
    P = P1; lf = None; ev = []
    f_orig = f
    if T0force is not None: T0 = T0force; res['T0_forced'] = True
    if prewhiten:
        f, hamp = harm_remove(t, f_orig, s, gseg, P, T0)
        res['prewhitened'] = True
    for it in range(3):
        ph = E.phase(t, P, T0)
        mask = np.abs(ph) * P < 0.75 * T14 + 0.01
        W = max(0.75, 3.5 * T14)
        y, sig = E.detrend(t, f, gseg, mask, W); w = 1 / sig ** 2
        x = ph * P; near = np.abs(x) < 2.5 * T14
        if near.sum() < 20: break
        p, chi = E.fit_trap(x[near], y[near], w[near], depth, T14)
        depth, T14n, fin, c, b = [float(v) for v in p]
        if not (0.01 < T14n < (0.16 if prewhiten else 0.35) * P) or depth <= 0: break
        T14 = T14n; T0 += c
        ev = E.event_times(t, y, sig, P, T0, depth, T14, fin)
        for e in ev:
            j = np.searchsorted(t, e['tc']); e['sector'] = int(s[min(j, len(s) - 1)])
        good = [e for e in ev if not e['edge'] and e['et'] < 0.25 * T14 and e['amp'] / e['eamp'] > 3 and 0.3 < e['amp'] < 3]
        if len(good) >= 2 and (max(e['n'] for e in good) > min(e['n'] for e in good)):
            for _ in range(2):
                lf = E.linfit([e['n'] for e in good], [e['tc'] for e in good], [max(e['et'], 2e-4) for e in good])
                r = lf['resid']; sd = 1.4826 * np.median(np.abs(r - np.median(r))) + 1e-5
                keep = np.abs(r) < max(5 * sd, 3.0 / 1440)
                if keep.all() or keep.sum() < 3: break
                good = [e for e, kq in zip(good, keep) if kq]
            P = lf['P']; nr = round(lf['nref']); T0 = lf['Tm'] + P * (nr - lf['nref'])
            # shift epochs so that n counts from the new T0
            for e in ev: e['n'] -= nr
            for e in good: pass
        else:
            lf = None; break
    res['good_events'] = len(good) if ev else 0
    if lf is None or not ev:
        res['status'] = 'no_ephemeris'; res['trap'] = dict(depth=depth, T14=T14, fin=fin); res['P'] = P; res['T0'] = T0
        res['fold_raw'], _ = binned(E.phase(t, P, T0), f, -0.5, 0.5, 100)
        res['fold_full'], _ = binned(E.phase(t, P, T0), y, -0.5, 0.5, 200)
        res['events'] = [dict(n=e['n'], tc=round(e['tc'], 5), snr=round(e['amp'] / e['eamp'], 1), sector=e['sector']) for e in ev][:200]
        return res
    if prewhiten:
        # second harmonic pass with the eclipses added back, so every point constrains the wave
        ph = E.phase(t, P, T0); dx2 = ((ph - 0.5 + 0.5) % 1 - 0.5) * P; n2 = np.abs(dx2) < 2.0 * T14
        d2 = 0.0
        if n2.sum() > 12:
            a2, ea2, _ = amp_fit(dx2[n2], y[n2], w[n2], T14, max(fin, 0.3))
            if a2 > 3 * ea2: d2 = a2
        f, hamp = harm_remove(t, f_orig, s, gseg, P, T0, ecl=(depth, T14, fin, d2, T14, max(fin, 0.3)))
        if hamp:
            res['harm_amp_ppt'] = [round(float(np.median([v[k] for v in hamp.values()])) * 1e3, 3) for k in range(3)]
    # final pass with the refined ephemeris
    ph = E.phase(t, P, T0); mask = np.abs(ph) * P < 0.75 * T14 + 0.01
    y, sig = E.detrend(t, f, gseg, mask, max(0.75, 3.5 * T14)); w = 1 / sig ** 2
    x = ph * P; near = np.abs(x) < 2.5 * T14
    p, chi = E.fit_trap(x[near], y[near], w[near], depth, T14)
    depth, T14, fin, c, b = [float(v) for v in p]
    A, eA, bb = amp_fit(x[near], y[near], w[near], T14, fin, c)
    ev = E.event_times(t, y, sig, P, T0 + c, depth, T14, fin)
    for e in ev:
        j = np.searchsorted(t, e['tc']); e['sector'] = int(s[min(j, len(s) - 1)])
    good = [e for e in ev if not e['edge'] and e['et'] < 0.25 * T14 and e['amp'] / e['eamp'] > 3 and 0.3 < e['amp'] < 3]
    if len(good) >= 2 and max(e['n'] for e in good) > min(e['n'] for e in good):
        for _ in range(2):
            lf = E.linfit([e['n'] for e in good], [e['tc'] for e in good], [max(e['et'], 2e-4) for e in good])
            r = lf['resid']; sd = 1.4826 * np.median(np.abs(r - np.median(r))) + 1e-5
            keep = np.abs(r) < max(5 * sd, 3.0 / 1440)
            if keep.all() or keep.sum() < 3: break
            good = [e for e, kq in zip(good, keep) if kq]
        P = lf['P']; nr = round(lf['nref']); T0 = lf['Tm'] + P * (nr - lf['nref'])
        for e in ev: e['n'] -= nr
    if not good:
        res['status'] = 'no_ephemeris'; res['trap'] = dict(depth=depth, T14=T14, fin=fin); res['events'] = []
        res['fold_raw'], _ = binned(E.phase(t, P, T0), f, -0.5, 0.5, 100)
        return res
    ePer = lf['eP']
    res.update(status='ok', P=P, eP=ePer, T0=T0, eT0=lf['eT'], timing_rms_min=lf['rms_min'], timing_chi2=lf['chi2'], timing_dof=lf['dof'],
               depth_ppt=depth * 1e3, edepth_ppt=eA * 1e3, depth_snr=A / eA if eA > 0 else 0, T14_h=T14 * 24, fin=fin, baseline_d=float(base),
               good_events=len(good), covered_events=len(ev), sectors_with_eclipse=sorted(set(e['sector'] for e in good)),
               n_span=int(max(e['n'] for e in good) - min(e['n'] for e in good)))
    # odd / even
    od = [e for e in good if e['n'] % 2]; evn = [e for e in good if not e['n'] % 2]
    def wm(L):
        if not L: return None, None
        ww = np.array([1 / e['eamp'] ** 2 for e in L]); a = np.array([e['amp'] for e in L])
        m = float(np.sum(ww * a) / np.sum(ww)); sc = math.sqrt(max(1.0, float(np.sum(ww * (a - m) ** 2)) / max(1, len(L) - 1)))
        return m, float(sc / math.sqrt(np.sum(ww)))
    mo, eo = wm(od); me, ee = wm(evn)
    res['odd_even'] = dict(n_odd=len(od), n_even=len(evn), odd_ppt=None if mo is None else mo * depth * 1e3, even_ppt=None if me is None else me * depth * 1e3,
                           sigma=None if (mo is None or me is None) else (mo - me) / math.hypot(eo, ee))
    amps = np.array([e['amp'] for e in good]); res['event_amp_scatter'] = float(np.std(amps)) if len(amps) > 1 else None
    # per-sector depth
    ps = {}
    for sec in sorted(set(e['sector'] for e in good)):
        m_, e_ = wm([e for e in good if e['sector'] == sec]); ps[str(sec)] = [round(m_ * depth * 1e3, 2), round(e_ * depth * 1e3, 2), sum(1 for e in good if e['sector'] == sec)]
    res['sector_depth_ppt'] = ps
    # secondary search on the primary-masked detrend
    ph = E.phase(t, P, T0); x = ph * P
    best = None; curve = []
    for wf in (0.6, 1.0, 1.6):
        Tw = T14 * wf
        phs = np.arange(0.08, 0.92, max(Tw / (4 * P), 0.002))
        sn = []
        for p0 in phs:
            dx = ((ph - p0 + 0.5) % 1 - 0.5) * P
            nr_ = np.abs(dx) < 2.0 * Tw
            if nr_.sum() < 12: sn.append((p0, 0, 1e9)); continue
            a_, ea_, _ = amp_fit(dx[nr_], y[nr_], w[nr_], Tw, max(fin, 0.3))
            sn.append((p0, a_, ea_))
        sn = np.array(sn); z = sn[:, 1] / sn[:, 2]
        med = np.median(z); mad = 1.4826 * np.median(np.abs(z - med)) + 1e-9
        j = int(np.argmax(z))
        cand = dict(phase=float(sn[j, 0]), depth_ppt=float(sn[j, 1] * 1e3), snr=float(z[j]), snr_rob=float((z[j] - med) / mad), width_factor=wf)
        if best is None or cand['snr'] > best['snr']: best = cand
    res['secondary'] = best
    sec_ok = best['snr'] > 6 and best['snr_rob'] > 5 and best['depth_ppt'] > 0
    if sec_ok:
        # re-detrend with both eclipses masked and refit the secondary's phase and depth
        Tw = T14 * best['width_factor']
        dxs = ((ph - best['phase'] + 0.5) % 1 - 0.5) * P
        mask2 = (np.abs(x) < 0.75 * T14 + 0.01) | (np.abs(dxs) < 0.75 * Tw + 0.01)
        y2, sig2 = E.detrend(t, f, gseg, mask2, max(0.75, 3.5 * max(T14, Tw))); w2 = 1 / sig2 ** 2
        nr_ = np.abs(dxs) < 2.5 * Tw
        if nr_.sum() > 20:
            p2, _ = E.fit_trap(dxs[nr_], y2[nr_], w2[nr_], max(best['depth_ppt'] / 1e3, 1e-4), Tw)
            d2, T2, f2, c2, b2 = [float(v) for v in p2]
            a2, ea2, _ = amp_fit(dxs[nr_], y2[nr_], w2[nr_], T2, f2, c2)
            res['secondary_fit'] = dict(phase=float((best['phase'] + c2 / P) % 1), depth_ppt=d2 * 1e3, edepth_ppt=ea2 * 1e3, T14_h=T2 * 24, snr=a2 / ea2 if ea2 > 0 else 0)
            y, sig, w = y2, sig2, w2
            # primary depth again on the two-mask detrend
            near = np.abs(x) < 2.5 * T14
            A, eA, bb = amp_fit(x[near], y[near], w[near], T14, fin, 0.0)
            res['depth2_ppt'] = A * 1e3
    res['secondary_detected'] = bool(sec_ok)
    if T0force is None and 'secondary_fit' in res and res['secondary_fit']['depth_ppt'] > 1.15 * depth * 1e3 and res['secondary_fit']['snr'] > 8:
        r2 = measure(tic, row, g, prewhiten=prewhiten, T0force=T0 + res['secondary_fit']['phase'] * P)
        if r2.get('status') == 'ok':
            r2['swapped'] = True; return r2
    # out-of-eclipse harmonics on the orbit-normalised flux
    oo = np.abs(x) > 0.75 * T14
    if sec_ok: oo &= np.abs(((ph - best['phase'] + 0.5) % 1 - 0.5) * P) > 0.75 * T14 * best['width_factor']
    if oo.sum() > 50:
        a = 2 * np.pi * ph[oo]
        M = np.c_[np.ones(oo.sum()), np.cos(a), np.sin(a), np.cos(2 * a), np.sin(2 * a)]
        co, *_ = np.linalg.lstsq(M, f_orig[oo], rcond=None)
        res['ooe'] = dict(cos1_ppt=float(co[1] * 1e3), sin1_ppt=float(co[2] * 1e3), cos2_ppt=float(co[3] * 1e3), sin2_ppt=float(co[4] * 1e3),
                          scatter_ppt=float(np.median(sig) * 1e3))
    # folded curves for plots
    res['fold_full'], _ = binned(ph, y, -0.5, 0.5, 200)
    res['fold_prim'], cp = binned(x * 24, y, -3 * T14 * 24, 3 * T14 * 24, 60)
    ps0 = res.get('secondary_fit', {}).get('phase', best['phase'] if sec_ok else 0.5)
    dxs = ((ph - ps0 + 0.5) % 1 - 0.5) * P
    res['fold_sec'], _ = binned(dxs * 24, y, -3 * T14 * 24, 3 * T14 * 24, 60); res['fold_sec_phase'] = ps0
    res['fold_raw'], _ = binned(ph, f_orig, -0.5, 0.5, 100)
    res['scatter_ppt'] = float(np.median(sig) * 1e3)
    res['events'] = [dict(n=e['n'], tc=round(e['tc'], 5), et=round(e['et'], 5), amp=round(e['amp'], 3), snr=round(e['amp'] / e['eamp'], 1), sector=e['sector'],
                          good=bool(e in good)) for e in ev]
    if len(res['events']) > 1500: res['events'] = res['events'][:1500]
    res['gaia'] = E.gaia_tie(g, P, ePer, T0, np.random.default_rng(20261219))
    return res


PW = False


def run(tic):
    global TG
    out = f"{RES + ('_pw' if PW else '')}/{tic}.json"
    try:
        if TG is None: TG = json.load(open(f'{KIT}/short-targets.json', encoding='utf8'))
        r = measure(tic, ROWS[tic], TG[tic]['gaia'], prewhiten=PW)
    except Exception as ex:
        r = dict(tic=tic, status='error', error=repr(ex), tb=traceback.format_exc()[-800:])
    json.dump(r, open(out, 'w'))
    return tic, r.get('status')


ROWS = rows()
if __name__ == '__main__':
    import multiprocessing as mp
    args = sys.argv[1:]
    if args and args[0] == '--pw':
        PW = True; args = args[1:]; os.makedirs(RES + '_pw', exist_ok=True)
    tics = args or [t for t in ROWS if not os.path.exists(f"{RES + ('_pw' if PW else '')}/{t}.json")]
    t0 = time.time()
    with mp.Pool(4) as pool:
        for i, (tic, st) in enumerate(pool.imap_unordered(run, tics, chunksize=1)):
            if len(tics) < 20 or i % 50 == 0: print(i, tic, st, f'{time.time() - t0:.0f}s', flush=True)
    print('done', len(tics), f'{time.time() - t0:.0f}s')
