"""Add the full-frame sectors (ffi.py) to a star's QLP measurement without letting them move it: the eclipse is
searched in each new sector at the QLP period, each event is timed with the QLP template, the cycle is assigned from
the QLP ephemeris, and the linear clock is refitted on all accepted times.  Stars with no QLP ephemeris are measured
jointly instead.  python3 -I extend.py  (reads res_v2/, res_pw_v2/; writes res/, res_pw/)"""
import sys, os, json, math, time, traceback, glob
sys.path.insert(0, '/home/user/work')
import numpy as np
import eclib as E, measure as M
D = '/home/user/data'


def extend(tic, pw, base='res'):
    src = f"{D}/{base}{'_pw' if pw else ''}_v2/{tic}.json"; dst = f"{D}/{base}{'_pw' if pw else ''}/{tic}.json"
    R = json.load(open(src))
    if R.get('status') != 'ok' and base != 'res':
        json.dump(R, open(dst, 'w')); return tic, 'ground: no QLP ephemeris'
    if R.get('status') != 'ok':
        TG = M.TG or json.load(open(f'{M.KIT}/short-targets.json')); M.TG = TG
        r = M.measure(tic, M.ROWS[tic], TG[tic]['gaia'], prewhiten=pw); r['joint_with_ffi'] = True
        json.dump(r, open(dst, 'w')); return tic, 'joint:' + str(r.get('status'))
    L = E.load_star(tic)
    fs = sorted(s for s, m in L['meta'].items() if m.get('src') == 'ffi')
    if not fs:
        json.dump(R, open(dst, 'w')); return tic, 'no ffi'
    P, T0, T14, fin, depth = R['P'], R['T0'], R['T14_h'] / 24, R['fin'], R['depth_ppt'] / 1e3
    eP, eT0 = R['eP'], R.get('eT0', 0.0)
    t, f, s, g = L['t'], L['f'], L['s'], L['g']; o = np.argsort(t); t, f, s, g = t[o], f[o], s[o], g[o]
    isf = np.isin(s, fs); t, f, s, g = t[isf], f[isf], s[isf], g[isf]
    if pw:
        try: f, _ = M.harm_remove(t, f, s, g, P, T0)
        except Exception: pass
    info = {}; new = []; cov = 0
    for sec in fs:
        m = s == sec; tt, ff, gg = t[m], f[m], g[m]
        if len(tt) < 100: continue
        y0, sg0 = E.detrend(tt, ff, gg, np.zeros(len(tt), bool), max(1.0, 4 * T14))
        snr, dep, t0s = E.box_scan(tt, y0, 1 / sg0 ** 2, np.array([P]), T14)
        nmid = round((t0s[0] - T0) / P); delta = t0s[0] - (T0 + nmid * P)
        spred = math.hypot(eT0, eP * nmid)
        rec = dict(scan_snr=float(snr[0]), scan_depth_ppt=float(dep[0] * 1e3), delta_min=float(delta * 1440), predicted_err_min=float(spred * 1440), n_cycles=int(nmid))
        info[str(sec)] = rec
        if snr[0] < 6 or dep[0] <= 0: rec['outcome'] = 'no dip found'; continue
        amb = 3 * spred > 0.3 * P
        if not amb and abs(delta) > max(5 * spred, 0.5 * T14, 0.03): rec['outcome'] = 'dip away from the predicted time'; continue
        Tl = T0 + nmid * P + delta
        ph = E.phase(tt, P, Tl); mask = np.abs(ph) * P < 0.75 * T14 + 0.01
        y, sg = E.detrend(tt, ff, gg, mask, max(0.75, 3.5 * T14))
        ev = E.event_times(tt, y, sg, P, Tl, depth, T14, fin)
        cov += len(ev)
        good = [e for e in ev if not e['edge'] and e['et'] < 0.25 * T14 and e['amp'] / e['eamp'] > 3 and 0.3 < e['amp'] < 3]
        rec['covered'] = len(ev); rec['timed'] = len(good); rec['cycle_count_secure'] = not amb
        rec['depth_ratio'] = float(np.median([e['amp'] for e in good])) if good else None
        rec['outcome'] = 'eclipses timed' if good else 'dip found, no event timed'
        for e in good:
            n = e['n'] + nmid
            new.append(dict(n=int(n), tc=round(e['tc'], 5), et=round(e['et'], 5), amp=round(e['amp'], 3), snr=round(e['amp'] / e['eamp'], 1), sector=int(sec), good=True, src='ffi', secure=not amb))
    R2 = dict(R); R2['ffi'] = info; R2['ffi_sectors'] = fs
    R2['sectors_data'] = sorted(set(R['sectors_data']) | set(fs))
    for sec in fs: R2['meta'][str(sec)] = L['meta'][sec]
    if new:
        old = [e for e in R['events'] if e['good']]
        use = old + [e for e in new if e['secure']]
        good = list(use)
        for _ in range(2):
            lf = E.linfit([e['n'] for e in good], [e['tc'] for e in good], [max(e['et'], 2e-4) for e in good])
            r = lf['resid']; sd = 1.4826 * np.median(np.abs(r - np.median(r))) + 1e-5
            keep = np.abs(r) < max(5 * sd, 3.0 / 1440)
            if keep.all() or keep.sum() < 3: break
            good = [e for e, k in zip(good, keep) if k]
        kept = set(id(e) for e in good)
        for e in new:
            if e['secure'] and id(e) not in kept: e['good'] = False
        allgood = [e for e in old if id(e) in kept or True] if False else [e for e in use if id(e) in kept] + [e for e in new if not e['secure']]
        nr = round(lf['nref']); Pn = lf['P']; T0n = lf['Tm'] + Pn * (nr - lf['nref'])
        R2['events'] = [dict(e, n=e['n'] - nr) for e in R['events']] + [dict(e, n=e['n'] - nr) for e in new]
        R2.update(P=Pn, eP=lf['eP'], T0=T0n, eT0=lf['eT'], timing_rms_min=lf['rms_min'], timing_chi2=lf['chi2'], timing_dof=lf['dof'],
                  good_events=len(allgood), covered_events=R['covered_events'] + cov, sectors_with_eclipse=sorted(set(e['sector'] for e in allgood)),
                  n_span=int(max(e['n'] for e in allgood) - min(e['n'] for e in allgood)), baseline_d=float(max(e['tc'] for e in allgood) - min(e['tc'] for e in allgood)),
                  P_qlp=R['P'], eP_qlp=R['eP'], T0_qlp=R['T0'], good_events_qlp=R['good_events'])
        TG = M.TG or json.load(open(f'{M.KIT}/short-targets.json')); M.TG = TG
        if tic in TG: R2['gaia'] = E.gaia_tie(TG[tic]['gaia'], Pn, lf['eP'], T0n, np.random.default_rng(20261219))
    json.dump(R2, open(dst, 'w'))
    return tic, f"ext:+{sum(1 for e in new if e['good'])}"


def job(a):
    try: return extend(*a)
    except Exception as ex:
        return a[0], 'error ' + repr(ex)[:150] + traceback.format_exc()[-300:]


if __name__ == '__main__':
    import multiprocessing as mp, collections
    tics = sys.argv[1:] or [os.path.basename(p) for p in glob.glob(f'{D}/ffi/*') if os.path.basename(p) in M.ROWS]
    jobs = [(t, pw) for t in tics for pw in (False, True)]
    if not sys.argv[1:]:        # the ground-survey leads keep their own folders
        jobs += [(os.path.basename(p), pw, 'res_g') for p in glob.glob(f'{D}/ffi/*') if os.path.basename(p) not in M.ROWS and os.path.exists(f'{D}/res_g_v2/' + os.path.basename(p) + '.json') for pw in (False, True)]
    if os.environ.get('EXT_BASE'):       # another list with its own folders, e.g. res_p for the catalogue's probable rows
        eb = os.environ['EXT_BASE']
        jobs = [(os.path.basename(p)[:-5], pw, eb) for p in glob.glob(f'{D}/{eb}_v2/*.json') if '_alt' not in p and os.path.isdir(f'{D}/ffi/' + os.path.basename(p)[:-5]) for pw in (False, True)]
    t0 = time.time(); c = collections.Counter()
    with mp.Pool(4) as pool:
        for i, (tic, st) in enumerate(pool.imap_unordered(job, jobs)):
            c[st.split(':')[0] if not st.startswith('ext') else 'ext'] += 1
            if st.startswith('error') or i % 100 == 0: print(i, tic, st, f'{time.time()-t0:.0f}s', flush=True)
    print('done', dict(c), f'{time.time()-t0:.0f}s')
