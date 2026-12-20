"""Per-star QLP clock error in the faulty sectors (14, 15, 80, and the second orbits of 83 and 85), measured frame by frame against the full-frame cubes,
for every December 19 addition with QLP eclipse times there (fold review phot.json events) every catalogue row
whose measurements.json has events there, and every system with QLP times there in the timing sweeps.
QLP TIME minus the cube mid-time of the same frame, moved from the CCD's reference pixel to the star's direction; where the
frame counts differ, QLP's CADENCENO is laid on the cube index at the best shift and the offset wrapped to half a cadence
(these sectors' 1800-s and 200-s cadences are far longer than the errors, except s14-15's, where the wrap is checked
against the frame-matched stars of qlp-clock-audit.csv). A line in time is fitted to each stretch of data between gaps longer than 0.3 d or clock steps of more than 20 s
from one frame to the next ('orbit' numbers these stretches).
Writes qlp-cube-clock.csv (tic, sector, orbit, t_from/t_to, tmid_btjd, offset_s at tmid, slope_s_per_d, rms_s, n, match).
QLP's time minus offset_s - slope*(t - tmid) is then barycentric for the star. Checked against eclipse re-times in
qlp_cube_clock_check.py (s14-15: about 40 s rms). additions_etv_sweep.py uses it in place of the s14-15 and
s80 corrections of time_offsets.py.
Run from the repository root: python3 reviews/duet-findings/timing/qlp_cube_clock.py (numpy, pandas, tess-point; network)."""
import os, sys, json, importlib, concurrent.futures as cf
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'ffi-pixels')); sys.path.insert(0, os.path.join(HERE, '..', 'novelty'))
sys.path.insert(0, os.path.join(ROOT, 'reviews', '2026-12-19-dr4-fold-review', 'scripts'))
Q = WM = X = E = TC = t2p = None                     # network and tess-point modules load on first measure()


def _mods():
    global Q, WM, X, E, TC, t2p
    if Q is None:
        import qlp_lc as Q, wcsmeta as WM, pix as X, eclib as E  # noqa: F811
        TC = importlib.import_module('tess_cube')
        from tess_stars2px import tess_stars2px_function_entry as t2p  # noqa: F811
FAULTY = (14, 15, 80, 83, 85)
_T, _W = {}, {}


def cube(s, c, d):
    _mods(); k = (s, c, d)
    if k not in _T:
        try:
            L = X.layout(s, c, d); LL = TC.layout(L['url']); TT = TC.times(L['url'], LL)
            _T[k] = (TT['TSTART'] + TT['TSTOP']) / 2; _W[k] = WM.meta(k)[1]
        except Exception: _T[k] = None
    return _T[k], _W.get(k)


def measure(tic, s, ra, dec):
    _mods(); o = t2p(int(tic), ra, dec, trySector=s)
    if not (len(o[3]) and o[3][0] == s): return None
    c, d = int(o[4][0]), int(o[5][0])
    p = Q.fetch(s, int(tic))
    if not p: return None
    lc = Q.read(p, cols=('TIME', 'CADENCENO')); tq, cad = lc['TIME'], lc['CADENCENO']
    tc, w = cube(s, c, d)
    if tc is None or not w or 'CRVAL1' not in w: return None
    tcs = tc + (E.bary_delay(tc, ra, dec) - E.bary_delay(tc, w['CRVAL1'], w['CRVAL2']))
    cadence = float(np.nanmedian(np.diff(tcs)) * 86400)
    if len(tq) == len(tcs): dt = (tq - tcs) * 86400; how = 'frame'
    else:
        idx0 = (cad - cad[0]).astype(int); best = None
        for k in range(-60, 61):
            ii = idx0 + k; ok = (ii >= 0) & (ii < len(tcs))
            if ok.sum() < 0.5 * len(tq): continue
            m = np.nanmedian(np.abs((tq[ok] - tcs[ii[ok]]) * 86400))
            if best is None or m < best[0]: best = (m, k)
        if best is None: return None
        ii = idx0 + best[1]; ok = (ii >= 0) & (ii < len(tcs)); dt = np.full(len(tq), np.nan); dt[ok] = (tq[ok] - tcs[ii[ok]]) * 86400
        dt = (dt + cadence / 2) % cadence - cadence / 2; how = 'aligned'
    g = np.isfinite(dt) & np.isfinite(tq); tg, dg = tq[g], dt[g]
    # segments between data gaps and between clock steps (s85's step falls mid-orbit, with no gap)
    cuts = tg[1:][(np.diff(tg) > 0.3) | (np.abs(np.diff(dg)) > 20)]
    edges = np.concatenate([[-np.inf], cuts, [np.inf]])
    out = []
    for k, (a, b) in enumerate(zip(edges[:-1], edges[1:]), 1):
        m = (tg >= a) & (tg < b)
        if m.sum() < 50: continue
        tm = float(np.median(tg[m])); A = np.vstack([np.ones(m.sum()), tg[m] - tm]).T
        cf_, *_ = np.linalg.lstsq(A, dg[m], rcond=None); r = dg[m] - A @ cf_
        out.append(dict(tic=str(tic), sector=s, orbit=k, camera=c, ccd=d, t_from=float(tg[m].min()), t_to=float(tg[m].max()), tmid_btjd=tm,
                        offset_s=cf_[0], slope_s_per_d=cf_[1], rms_s=float(np.std(r)), n=int(m.sum()), match=how, cadence_s=cadence))
    return out


def load():
    f = os.path.join(HERE, 'qlp-cube-clock.csv')
    if not os.path.exists(f): return {}
    t = pd.read_csv(f, dtype={'tic': str})
    out = {}
    for r in t.itertuples(): out.setdefault((r.tic, int(r.sector)), []).append((r.t_from, r.t_to, r.tmid_btjd, r.offset_s, r.slope_s_per_d))
    return out


def correction_s(tab, tic, s, t):
    """QLP clock error (s) at times t for a star-sector in the table, nan where it has none; the nearest orbit's line."""
    rows = tab.get((str(tic), int(s)))
    t = np.atleast_1d(np.asarray(t, float))
    if not rows: return np.full(len(t), np.nan)
    out = np.empty(len(t))
    for i, x in enumerate(t):
        a = min(rows, key=lambda r: 0 if r[0] <= x <= r[1] else min(abs(x - r[0]), abs(x - r[1])))
        out[i] = a[3] + a[4] * (x - a[2])
    return out


if __name__ == '__main__':
    os.chdir(ROOT)
    host = pd.read_csv('reviews/2026-12-19-dr4-adjudication/host-stars.csv', encoding='utf-8-sig', dtype={'tic': str})
    jobs = []
    for h in host.itertuples():
        f = f'reviews/2026-12-19-dr4-fold-review/stars/{h.tic}/phot.json'
        if not os.path.exists(f): continue
        d = json.load(open(f)); ev = pd.DataFrame(d['events'], columns=d['events_columns'])
        for s in sorted(set(ev[(ev.source == 'qlp') & ev.sector.isin(FAULTY) & (ev.used == 1)].sector)):
            jobs.append((h.tic, int(s), h.ra_deg, h.dec_deg))
    # and every catalogue row whose measurements.json (the house's QLP eclipse times) has events in these sectors
    import subprocess
    sys.path.insert(0, HERE); from time_offsets import positions
    pos, _ = positions(); have = {(j[0], j[1]) for j in jobs}
    for f in subprocess.run(['git', 'ls-files', '*measurements.json'], capture_output=True, text=True).stdout.split():
        try: d = json.load(open(f))
        except Exception: continue
        if not isinstance(d, dict) or not isinstance(d.get('events'), list): continue
        t = str(d.get('tic'))
        if t not in pos: continue
        for s_ in sorted({x.get('sector') for x in d['events'] if isinstance(x, dict) and x.get('sector') in FAULTY}):
            if (t, s_) not in have: have.add((t, s_)); jobs.append((t, int(s_), *pos[t]))
    # and every system with QLP sector means or events there in the timing sweeps
    import glob
    _, rid = positions(); r2t = {v: k for k, v in rid.items()}
    sw = pd.concat([pd.read_csv(f) for f in glob.glob(os.path.join(HERE, 'etv-sweep-*-sectors.csv'))] + [pd.read_csv(os.path.join(HERE, 'ltt-candidates-events.csv'))])
    sw = sw[(sw['product'] == 'qlp') & sw.sector.isin(FAULTY)]
    for r_, s_ in sorted(set(zip(sw.review_id, sw.sector))):
        t = r2t.get(r_)
        if t in pos and (t, s_) not in have: have.add((t, s_)); jobs.append((t, int(s_), *pos[t]))
    print(f'{len(jobs)} star-sectors in sectors {FAULTY}', flush=True)
    with cf.ThreadPoolExecutor(8) as ex: R = [x for r in ex.map(lambda j: measure(*j), jobs) if r for x in r]
    R = pd.DataFrame(R).sort_values(['sector', 'camera', 'ccd', 'tic', 'orbit'])
    R.to_csv(os.path.join(HERE, 'qlp-cube-clock.csv'), index=False, float_format='%.6g')
    pd.set_option('display.width', 200)
    print(R.groupby(['sector', 'orbit', 'camera']).offset_s.agg(['count', 'median', 'min', 'max']).round(1).to_string())
    print(f"match: {R.match.value_counts().to_dict()}; within-star rms after a line: median {R.rms_s.median():.1f} s, max {R.rms_s.max():.1f} s")
