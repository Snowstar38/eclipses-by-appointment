"""Injection-recovery of the fresh-band appointment search: how often does it find the yield model's own eclipses?

fresh_band_yield.py predicts, for each of the 2,392 science targets of the five frozen G 11.5-12 cohorts, the chance
of a covered eclipse (p_det) and its depth and longest duration. This injects that eclipse into the star's own QLP
light curves (the same files, matched by sha256) and runs the search as the paper's Methods describe it:
15-min bins of SAP_FLUX (quality 0, 2.5 h trimmed at every gap > 0.2 d), a 1-14 h box against the mean of side
windows 0.75-2.5 durations out, the far ratio (3-6 durations) and both-halves tests, and the triage cuts of
triage_fresh.py (SNR >= 8, far ratio 0.6-1.6, halves, within 3 sigma_T, above every null window, z >= 8 where the
star's saved null has MAD > 0, and a 14 h best box needing |far - 1| <= 0.25). The star's saved null is reused:
injections fall in predicted windows, which the null excludes. The period-free dip harvest
(reviews/2026-11-05-period-free/selection/bulk_events.py, run unchanged on the injected flux) is scored too.
Without injection the statistic reproduces the saved per-window best SNRs of 16 stars (validate mode; output's first line).

Each injection draws cos i among eclipsing orientations, the duration and ingress at each conjunction from the
model's radii and orbit, and one offset per conjunction kind of N(0, 1) x each window's sigma_T; depth is the
model's central (R2/R1)^2, capped at 500 ppt. An injection counts as covered when an injected eclipse has at
least half its duration on data; recovery is quoted among covered injections, so it multiplies p_det
(which already holds the window coverage). Sectors 99-104 missing from the public bucket are left out.

Modes: validate (the box statistic against 16 stars' saved windows), display (whether the injected eclipse reaches the
triage sheet), conjunction (repeated harvest flags at Gaia's conjunctions, no injection), own (each target's model eclipse, 2 injections per target with p_det >= 0.01), grid (160 targets x a
depth-duration grid), summary. Run from the repository root:
    python3 reviews/duet-findings/yield/injection_recovery.py own|grid|summary
Needs numpy, pandas, astropy; fetches QLP files from https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/
(about 1.5 GB in all, deleted per star). Writes injection-validation.csv, injection-own.csv, injection-display.csv, injection-grid.csv, conjunction-flags.csv and
injection-recovery-output.txt.
"""
import glob, hashlib, json, os, sys, time, urllib.request
import numpy as np, pandas as pd
from astropy.io import fits

HERE = os.path.dirname(os.path.abspath(__file__))
G = 6.674e-11; MSUN = 1.989e30; RSUN = 6.957e8; DAY = 86400.
DURS = np.array([1, 1.5, 2, 3, 4, 6, 8, 11, 14.])
LCD = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'qlp-injection')
BUCKET = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/'

# ------------------------------------------------------------------ light curves
IDX = {}
for f in glob.glob('reviews/2026-11-0*/**/downloads.json', recursive=True):
    try: L = json.load(open(f))
    except Exception: continue
    for r in L:
        if r.get('status') == 'success' and 'uri' in r: IDX.setdefault(str(r['tic']), {})[r['sector']] = (r['uri'], r.get('sha256'))
FAILED = set()
def get(tic):
    os.makedirs(LCD, exist_ok=True); out = []
    for s, (u, h) in sorted(IDX.get(str(tic), {}).items()):
        p = f'{LCD}/{tic}_s{s:03d}.fits'
        if p in FAILED: continue
        if not os.path.exists(p):
            try: urllib.request.urlretrieve(BUCKET + u.split('HLSP/')[1], p)
            except Exception: FAILED.add(p); continue
        out.append((s, p, h is None or hashlib.sha256(open(p, 'rb').read()).hexdigest() == h))
    return out

def load(p, binmin=15, trim_h=2.5, gap=0.2):
    x = fits.open(p)[1].data; t = np.asarray(x['TIME'], float); f = np.asarray(x['SAP_FLUX'], float)
    m = np.isfinite(t) & np.isfinite(f) & (x['QUALITY'] == 0) & (f > 0); t, f = t[m], f[m]; f = f/np.median(f)
    if np.median(np.diff(t)) < 0.8*binmin/1440:
        k = np.floor((t - t[0])/(binmin/1440)).astype(int); _, inv, n = np.unique(k, return_inverse=True, return_counts=True)
        t, f = np.bincount(inv, t)/n, np.bincount(inv, f)/n
    tr = trim_h/24; gi = np.flatnonzero(np.diff(t) > gap)
    keep = np.ones(len(t), bool)
    for s, e in zip(np.r_[t[0], t[gi + 1]], np.r_[t[gi], t[-1]]): keep &= ~(((t >= s) & (t < s + tr)) | ((t > e - tr) & (t <= e)))
    return t[keep], f[keep]

def sigpt(t, f):
    dt = np.diff(t); cad = np.median(dt); df = np.diff(f)[dt < 1.8*cad]
    return 1.4826*np.median(np.abs(df - np.median(df)))/np.sqrt(2), cad

# ------------------------------------------------------------------ the window statistic
def window_best(t, f, tc, hw, sig, cad, cov=0.5, durs=DURS):
    S = np.r_[0, np.cumsum(f)]
    def seg(a, b):
        lo = np.searchsorted(t, a); hi = np.searchsorted(t, b); return S[hi] - S[lo], hi - lo
    best = None
    for dh in durs:
        D = dh/24; step = min(D/4, 20/1440); c = np.arange(tc - hw, tc + hw + 1e-9, step)
        sb, nb = seg(c - D/2, c + D/2); sl, nl = seg(c - 2.5*D, c - 0.75*D); sr, nr = seg(c + 0.75*D, c + 2.5*D)
        ok = (nb >= max(2, cov*D/cad)) & (nl >= cov*1.75*D/cad) & (nr >= cov*1.75*D/cad)
        if not ok.any(): continue
        with np.errstate(invalid='ignore', divide='ignore'):
            base = 0.5*(sl/nl + sr/nr); dep = base - sb/nb
            snr = dep/(sig*np.sqrt(1/nb + 1/(nl + nr)))
        snr[~ok] = -np.inf; j = int(np.argmax(snr))
        if best is None or snr[j] > best['snr']:
            cj = c[j]; s1, n1 = seg(cj - D/2, cj); s2, n2 = seg(cj, cj + D/2)
            fl, nfl = seg(cj - 6*D, cj - 3*D); fr, nfr = seg(cj + 3*D, cj + 6*D)
            parts = [x/n for x, n in [(fl, nfl), (fr, nfr)] if n > 0]
            far = ((np.mean(parts) - sb[j]/nb[j])/dep[j]) if parts else np.nan
            halves = (n1 > 0 and n2 > 0 and s1/n1 < base[j] and s2/n2 < base[j])
            best = dict(t=float(cj), dur_h=float(dh), depth_ppm=float(dep[j]*1e6), snr=float(snr[j]), far=float(far), halves=bool(halves))
    return best

# the period-free dip harvest, unchanged but for an injection hook
src = open('reviews/2026-11-05-period-free/selection/bulk_events.py').read()
src = src.replace("rec={'path':str(path),'sha256':sha(path)}", "rec={'path':str(path)}").replace(" f/=np.median(f)\n", " f/=np.median(f)\n f=f*INJ(t)\n")
BULK = {}; exec(compile(src, 'bulk_events_injected', 'exec'), BULK)

AP = {}
for f in glob.glob('reviews/2026-11-05-*/fresh-band*/appointment-results/*.json'):
    if 'stage1' in f: continue
    d = json.load(open(f)); AP[str(d['tic'])] = d

# ------------------------------------------------------------------ injections
def trap(t, t0, D, depth, tau):
    x = np.abs(t - t0); h = D/2; ing = max(tau*D, 1e-4); m = np.ones_like(t)
    m[x <= h - ing] = 1 - depth; e = (x > h - ing) & (x < h); m[e] = 1 - depth*(h - x[e])/ing
    return m

def draws(r, rng):
    P, e, w, a, R1, R2 = r.P, r.e, np.radians(r.omega), r.a_rsun, r.R1, r.R2; S = R1 + R2
    while True:
        cosi = rng.uniform(0, 1); ev = {}
        for kind, s in (('A', +1), ('B', -1)):
            rc = a*(1 - e*e)/(1 + s*e*np.sin(w)); b = rc*cosi/S
            if b < 1:
                dur = P*24/np.pi*S/a*np.sqrt(1 - e*e)/(1 + s*e*np.sin(w))*np.sqrt(1 - b*b)
                ev[kind] = (dur, min(0.5, (R2/S)/max(np.sqrt(1 - b*b), 1e-3)))
        if ev: return ev

def run_star(r, rng, ninj=3, depth_override=None, dur_override=None):
    d = AP[str(r.tic)]; nl = d.get('null') or {}
    files = dict((s, p) for s, p, ok in get(r.tic) if ok)
    wins = [w for w in d.get('windows', []) if w['sector'] in files]
    if not wins: return None
    cache = {}
    for s, p in files.items():
        t, f = load(p); sg, _ = sigpt(t, f); cache[s] = (t, f, sg)
    depth = (depth_override if depth_override is not None else min(r.depth_ppt, 500))/1e3
    out = []
    for k in range(ninj):
        ev = draws(r, rng)
        if dur_override is not None: ev = {kk: (dur_override, v[1]) for kk, v in ev.items()}
        delta = {kk: rng.normal() for kk in 'AB'}
        inj = [(w['sector'], w['tc'] + delta[w['kind']]*w['sig'], ev[w['kind']][0]/24, ev[w['kind']][1]) for w in wins if w['kind'] in ev]
        def INJ_for(sector):
            def fn(t):
                m = np.ones_like(t)
                for s, t0, D, tau in inj:
                    if s == sector: m *= trap(t, t0, D, depth, tau)
                return m
            return fn
        best = None
        for w in wins:
            t, f, sg = cache[w['sector']]
            b = window_best(t, f*INJ_for(w['sector'])(t), w['tc'], w['hw'], sg, 15/1440, 0.5)
            if b and (best is None or b['snr'] > best['snr']): best = dict(b, kind=w['kind'], sector=w['sector'], tc=w['tc'], sig=w['sig'])
        ok_ap = False; reasons = []
        if best:
            near = any(s == best['sector'] and abs(best['t'] - t0) < D/2 + 0.05 for s, t0, D, _ in inj)
            if best['snr'] < 8: reasons.append('snr')
            if not np.isfinite(best['far']) or not .6 <= best['far'] <= 1.6: reasons.append('far')
            if not best['halves']: reasons.append('halves')
            if abs(best['t'] - best['tc']) > 3*best['sig'] + 1e-6: reasons.append('offset')
            if nl.get('max') is not None and best['snr'] <= nl['max']: reasons.append('null')
            if nl.get('mad') and (best['snr'] - nl['med'])/nl['mad'] < 8: reasons.append('z')
            if best['dur_h'] >= 14 and (not np.isfinite(best['far']) or abs(best['far'] - 1) > .25): reasons.append('maxbox')
            if not near: reasons.append('not_injected')
            ok_ap = not reasons
        ok_bulk = False
        for s in sorted({x[0] for x in inj}):
            BULK['INJ'] = INJ_for(s)
            for x in BULK['scan'](files[s], r.tic).get('windows', []):
                if x['kind'] == 'dip' and x['flag'] and any(ss == s and abs(x['time'] - t0) < D/2 + x['duration']/2 for ss, t0, D, _ in inj):
                    ok_bulk = True
        ncov = 0
        for s_, t0, D, _ in inj:
            t = cache[s_][0]
            if ((t > t0 - D/2) & (t < t0 + D/2)).sum()*15/1440 >= 0.5*D: ncov += 1
        out.append(dict(tic=r.tic, k=k, n_cov=ncov, depth_ppt=depth*1e3, durA=ev.get('A', (np.nan,))[0], durB=ev.get('B', (np.nan,))[0],
                        n_inj_windows=len(inj), ap_snr=best and best['snr'], ap_dur=best and best['dur_h'], ap_far=best and best['far'],
                        ap_pass=ok_ap, ap_reasons=';'.join(reasons), bulk_flag=ok_bulk))
    return out

def pool():
    y = pd.read_csv(os.path.join(HERE, 'fresh-band-yield.csv'), dtype={'tic': str})
    y['a_rsun'] = ((G*(y.M1 + y.M2)*MSUN*(y.P*DAY)**2)/(4*np.pi**2))**(1/3)/RSUN
    return y[y.accepted.isna() & y.tic.isin(AP.keys()) & (y.p_det >= 0.01)].copy()

def cleanup(tic):
    for f in os.listdir(LCD):
        if f.startswith(tic + '_'): os.remove(os.path.join(LCD, f))

def run_own(out, seed=2026, shards=8):
    p = pool().sample(frac=1, random_state=seed)
    for k in range(shards):   # the shard order the published table was made in
        rng = np.random.default_rng(seed + k); sh = p.iloc[k::shards]
        for r in sh.sample(len(sh), random_state=seed + k).itertuples():
            res = run_star(r, rng, ninj=2)
            if res:
                df = pd.DataFrame(res); df['group'] = r.group; df['p_det'] = r.p_det; df['significance'] = r.significance; df['giant'] = r.giant
                df.to_csv(out, mode='a', header=not os.path.exists(out), index=False)
            cleanup(r.tic)

DEP = [3, 6, 12, 25, 50, 100]; DUR = [2, 5, 10, 20, 30, 45]
def run_grid(out, shards=4):
    p = pool().sample(160, random_state=99)
    for k in range(shards):
        rng = np.random.default_rng(1000 + k)
        for r in p.iloc[k::shards].itertuples():
            rows = []
            for dp in DEP:
                for du in DUR:
                    res = run_star(r, rng, ninj=1, depth_override=dp, dur_override=du)
                    if res is None: break
                    for x in res: x.update(grid_depth=dp, grid_dur=du); rows.append(x)
                else: continue
                break
            if rows:
                df = pd.DataFrame(rows); df['group'] = r.group; df['significance'] = r.significance; df['giant'] = r.giant
                df.to_csv(out, mode='a', header=not os.path.exists(out), index=False)
            cleanup(r.tic)

def validate(n=16, seed=1):
    """The box statistic against each window's saved best (no injection): n targets drawn from the sorted list."""
    tics = sorted(AP); rng = np.random.default_rng(seed); rows = []
    for tic in rng.choice(tics, n, replace=False):
        d = AP[tic]; files = dict((s, p) for s, p, ok in get(tic) if ok); cache = {}
        for w in d.get('windows', []):
            if w['sector'] not in files or not w.get('best'): continue
            if w['sector'] not in cache:
                t, f = load(files[w['sector']]); cache[w['sector']] = (t, f, sigpt(t, f)[0])
            t, f, sg = cache[w['sector']]
            b = window_best(t, f, w['tc'], w['hw'], sg, 15/1440, 0.5)
            n_in = int((np.abs(t - w['tc']) <= w['hw']).sum())
            rows.append(dict(tic=tic, sector=w['sector'], kind=w['kind'], n_in_saved=w['n_in'], n_in=n_in,
                             snr_saved=w['best']['snr'], snr=b['snr'] if b else np.nan,
                             dur_saved=w['best']['dur_h'], dur=b['dur_h'] if b else np.nan,
                             dt=abs(w['best']['t'] - b['t']) if b else np.nan))
        cleanup(tic)
    v = pd.DataFrame(rows); v.to_csv(os.path.join(HERE, 'injection-validation.csv'), index=False)
    return v

# ------------------------------------------------------------------ the triage display
BR = {}
for f in glob.glob('reviews/2026-11-05-*/fresh-band*/bulk-results/*.json'):
    if 'stage1' not in f: BR[os.path.basename(f)[:-5]] = f

def run_display(out, seed=4040, shards=8, only=None):
    """Would the injected eclipse be on the triage sheet? triage_fresh*.py plots one star's three dip windows from the
    harvest, ranked by (flag, contrast), one per sector. Sectors without an injection keep their saved harvest windows
    (reviews/2026-11-05-*/fresh-band*/bulk-results, all sectors including 99-104); injected sectors are rescanned."""
    p = pool(); p = p[p.tic.isin(BR)].sample(frac=1, random_state=seed)
    for k in (range(shards) if only is None else [only]):
        rng = np.random.default_rng(seed + k)
        for r in p.iloc[k::shards].itertuples():
            d = AP[str(r.tic)]; files = dict((s, q) for s, q, ok in get(r.tic) if ok)
            wins = [w for w in d.get('windows', []) if w['sector'] in files]
            saved = json.load(open(BR[r.tic]))['files']
            rows = []
            if wins:
                depth = min(r.depth_ppt, 500)/1e3
                for k2 in range(2):
                    ev = draws(r, rng); delta = {kk: rng.normal() for kk in 'AB'}
                    inj = [(w['sector'], w['tc'] + delta[w['kind']]*w['sig'], ev[w['kind']][0]/24, ev[w['kind']][1]) for w in wins if w['kind'] in ev]
                    isec = sorted({x[0] for x in inj}); cand = []
                    for f in saved:
                        if f.get('status') == 'ok' and f.get('sector') not in isec:
                            cand += [dict(x, sector=f['sector'], inj=False) for x in f['windows'] if x['kind'] == 'dip']
                    ncov = 0
                    for s in isec:
                        def fn(t, s=s):
                            m = np.ones_like(t)
                            for ss, t0, D, tau in inj:
                                if ss == s: m *= trap(t, t0, D, depth, tau)
                            return m
                        BULK['INJ'] = fn
                        for x in BULK['scan'](files[s], r.tic).get('windows', []):
                            if x['kind'] != 'dip': continue
                            hit = any(ss == s and abs(x['time'] - t0) < D/2 + x['duration']/2 for ss, t0, D, _ in inj)
                            cand.append(dict(x, sector=s, inj=hit))
                        t = load(files[s])[0]
                        for ss, t0, D, _ in inj:
                            if ss == s and ((t > t0 - D/2) & (t < t0 + D/2)).sum()*15/1440 >= 0.5*D: ncov += 1
                    picks = []
                    for x in sorted(cand, key=lambda x: (x['flag'], x['contrast']), reverse=True):
                        if x['sector'] not in [y['sector'] for y in picks]: picks.append(x)
                        if len(picks) == 3: break
                    flagged = any(x['inj'] and x['flag'] for x in cand)
                    n_inj_flag = len({x['sector'] for x in cand if x['inj'] and x['flag']})
                    rows.append(dict(tic=r.tic, k=k2, n_cov=ncov, depth_ppt=depth*1e3, n_inj_windows=len(inj), harvest_flag=flagged, n_inj_flagged_sectors=n_inj_flag,
                                     on_sheet=any(x['inj'] for x in picks), on_sheet_flagged=any(x['inj'] and x['flag'] for x in picks),
                                     n_flagged_other_sectors=len({x['sector'] for x in cand if x['flag'] and not x['inj']})))
            if rows:
                df = pd.DataFrame(rows); df['group'] = r.group; df['p_det'] = r.p_det; df['significance'] = r.significance; df['giant'] = r.giant
                df.to_csv(out, mode='a', header=not os.path.exists(out), index=False)
            cleanup(r.tic)

# ------------------------------------------------------------------ are the missing eclipses in the light curves?
LAGS = [0, -0.375, -0.25, -0.125, 0.125, 0.25, 0.375]   # in units of Gaia's period; 0 is the conjunction itself
def conjunction_flags():
    """For every target with saved harvest results: the most sectors in which a flagged harvest dip falls inside one
    conjunction kind's window (|t - tc| <= max(min(3 sigma_T, 7 d), 0.25 d)), at the conjunctions and at control times
    shifted by fractions of the period. No injection."""
    y = pd.read_csv(os.path.join(HERE, 'fresh-band-yield.csv'), dtype={'tic': str})
    y['found'] = y.accepted.notna() & ~y.off_gaia_period; rows = []
    for r in y.itertuples():
        if r.tic not in AP or r.tic not in BR: continue
        d = AP[r.tic]
        fl = [(f['sector'], x) for f in json.load(open(BR[r.tic]))['files'] if f.get('status') == 'ok' for x in f['windows'] if x['kind'] == 'dip' and x['flag']]
        row = dict(tic=r.tic, group=r.group, found=r.found, significance=r.significance, p_det=r.p_det)
        for lf in LAGS:
            lag = lf*d['P_gaia']; hits = {}
            for w in d.get('windows', []):
                for s, x in fl:
                    if s == w['sector'] and abs(x['time'] - (w['tc'] + lag)) <= max(min(3*w['sig'], 7), 0.25): hits.setdefault(w['kind'], set()).add(s)
            row[f'lag{lf}'] = max([len(v) for v in hits.values()], default=0)
        rows.append(row)
    t = pd.DataFrame(rows); t.to_csv(os.path.join(HERE, 'conjunction-flags.csv'), index=False)

# ------------------------------------------------------------------ summary
def summary():
    out = open(os.path.join(HERE, 'injection-recovery-output.txt'), 'w')
    P = lambda *a: print(*a, file=out)
    vp = os.path.join(HERE, 'injection-validation.csv')
    if os.path.exists(vp):
        v = pd.read_csv(vp).dropna(subset=['snr']); q = v.snr/v.snr_saved
        P(f'validation, no injection: {v.tic.nunique()} targets, {len(v)} windows; window points {(v.n_in/v.n_in_saved).median():.3f} of the saved count (median); '
          f'best-box SNR / saved: median {q.median():.3f}, within 10% in {(abs(q - 1) < 0.1).mean():.0%}, r = {np.corrcoef(v.snr, v.snr_saved)[0, 1]:.3f}; '
          f'same duration in {(v.dur == v.dur_saved).mean():.0%}, same time to 0.1 d in {(v.dt < 0.1).mean():.0%}\n')
    d = pd.read_csv(os.path.join(HERE, 'injection-own.csv'), dtype={'tic': str})
    d['either'] = d.ap_pass | d.bulk_flag; d['covered'] = d.n_cov > 0
    y = pd.read_csv(os.path.join(HERE, 'fresh-band-yield.csv'), dtype={'tic': str})
    y['found'] = y.accepted.notna() & ~y.off_gaia_period
    P(f'own-model injections: {d.tic.nunique()} targets (p_det >= 0.01, no accepted eclipse), {len(d)} injections, '
      f'{d.covered.mean():.1%} with an eclipse on data')
    c = d[d.covered]
    s = c.groupby('tic').agg(group=('group', 'first'), p_det=('p_det', 'first'), sig=('significance', 'first'),
                             appointment=('ap_pass', 'mean'), dip_harvest=('bulk_flag', 'mean'), either=('either', 'mean'))
    def eff(x):
        w = x.p_det; return pd.Series(dict(targets=len(x), p_det_sum=w.sum(), appointment=(x.appointment*w).sum()/w.sum(),
                                           dip_harvest=(x.dip_harvest*w).sum()/w.sum(), either=(x.either*w).sum()/w.sum()))
    g = s.groupby('group').apply(eff, include_groups=False)
    obs = y.groupby('group').agg(expected=('p_det', 'sum'), found=('found', 'sum'))
    g = g.join(obs); g['found/expected'] = g.found/g.expected
    g['expected x appointment'] = g.expected*g.appointment; g['expected x either'] = g.expected*g.either
    g['found/(expected x either)'] = g.found/g['expected x either']
    P('\nrecovery among covered injections, weighted by p_det, against the yield model (expected, found from fresh-band-yield.csv):')
    P(g.round(3).to_string())
    tot_e = (g.expected*g.either).sum(); P(f'all groups: expected x either = {tot_e:.1f} against {int(g.found.sum())} found '
                                           f'(ratio {g.found.sum()/tot_e:.2f}; before the efficiency {g.found.sum()/g.expected.sum():.2f})')
    s['significance'] = pd.cut(s.sig, [0, 15, 30, 1e4], labels=['<15', '15-30', '>=30'])
    P('\nby orbit significance:'); P(s.groupby(['group', 'significance'], observed=True).apply(eff, include_groups=False).round(3).to_string())
    y['significance_bin'] = pd.cut(y.significance, [0, 15, 30, 1e4], labels=['<15', '15-30', '>=30'])
    o = y.groupby(['group', 'significance_bin'], observed=True).agg(expected=('p_det', 'sum'), found=('found', 'sum'))
    o['found/expected'] = o.found/o.expected; P('\nobserved, same bins:'); P(o.round(2).to_string())
    r = c[~c.ap_pass].ap_reasons.str.split(';').explode().value_counts()
    P('\nwhy covered injections fail the appointment cuts (a failure can carry several):'); P(r.to_string())
    lg = c[c.group == 'long (>30 h)']
    P(f"long group: best box 14 h in {(lg.ap_dur == 14).mean():.0%} of covered injections; far ratio median {lg.ap_far.median():.2f}")
    dp = os.path.join(HERE, 'injection-display.csv')
    if os.path.exists(dp):
        q = pd.read_csv(dp, dtype={'tic': str}); q = q[q.n_cov > 0]
        P(f'\ntriage display ({q.tic.nunique()} targets, {len(q)} covered injections; saved harvest windows in the other sectors):')
        q['repeat'] = q.n_inj_flagged_sectors >= 2
        t = q.groupby('tic').agg(group=('group', 'first'), p_det=('p_det', 'first'), sig=('significance', 'first'), harvest=('harvest_flag', 'mean'),
                                 on_sheet=('on_sheet_flagged', 'mean'), repeat=('repeat', 'mean'))
        def eff2(x):
            w = x.p_det; return pd.Series({c: (x[c]*w).sum()/w.sum() for c in ['harvest', 'on_sheet', 'repeat']} | {'targets': len(x)})
        g2 = t.groupby('group').apply(eff2, include_groups=False).join(obs)
        g2['expected x on_sheet'] = g2.expected*g2.on_sheet; g2['found/(expected x on_sheet)'] = g2.found/g2['expected x on_sheet']
        P('flag on the injected eclipse / that flag among the three plotted windows / flagged in two or more sectors:'); P(g2.round(3).to_string())
        t['significance'] = pd.cut(t.sig, [0, 15, 30, 1e4], labels=['<15', '15-30', '>=30'])
        P(t.groupby(['group', 'significance'], observed=True).apply(eff2, include_groups=False).round(3).to_string())
        cp = os.path.join(HERE, 'conjunction-flags.csv')
        if os.path.exists(cp):
            cf = pd.read_csv(cp, dtype={'tic': str}); L = [f'lag{l}' for l in LAGS[1:]]
            P('\ntargets without an accepted eclipse with flagged harvest dips in two or more sectors at one conjunction, '
              'against control times 1/8, 1/4 and 3/8 of a period away; the injections give the number the missing eclipses would add:')
            for gname, x in cf[~cf.found].groupby('group'):
                c = x[L].ge(2).sum(); miss = g2.loc[gname, 'expected x on_sheet'] - g2.loc[gname, 'found']
                add_ = miss*g2.loc[gname, 'repeat']/g2.loc[gname, 'on_sheet']
                P(f'  {gname}: {int((x.lag0 >= 2).sum())} at the conjunction, controls {c.mean():.1f} +- {c.std():.1f}, excess '
                  f'{(x.lag0 >= 2).sum() - c.mean():.1f}; if the {miss:.1f} missing eclipses were in the data they would add about {add_:.1f}')
            clean = cf[~cf.found & (cf.lag0 >= 2) & (cf[L].max(axis=1) < 2)].sort_values('p_det', ascending=False)
            P(f'  repeated at the conjunction and at no control time ({len(clean)}): ' + ', '.join(f'TIC {a} ({b.split()[0]})' for a, b in zip(clean.tic, clean.group)))
        # what the found rate follows once the search and the sheets are allowed for
        from scipy.optimize import minimize
        z = y[(y.group != 'long (>30 h)') & y.significance.notna()].copy()
        z['eff'] = z.tic.map(t.on_sheet); z['eff'] = z.eff.fillna(z.groupby('group').eff.transform('mean'))
        z['ex'] = np.maximum(z.p_det*z.eff, 1e-4); z['f'] = z.found.astype(int)
        Xs = {'M2': np.log(z.M2/0.4), 'significance': np.log(z.significance/20), 'depth': np.log(z.depth_ppt/60)}
        def pfit(cols):
            A = np.column_stack([np.ones(len(z))] + [Xs[c].values for c in cols]); ex = z.ex.values; f = z.f.values
            r = minimize(lambda b: -(f*(np.log(ex) + A@b) - ex*np.exp(A@b)).sum(), np.zeros(A.shape[1]), method='BFGS')
            return 2*r.fun, r.x, np.sqrt(np.diag(r.hess_inv))
        P('\ndeep and shallow groups, found against expected x on-sheet, Poisson fit of found rate ~ M2^a significance^b depth^c:')
        for cols in [[], ['significance'], ['M2'], ['depth'], ['M2', 'significance'], ['M2', 'depth', 'significance']]:
            c2, b, se = pfit(cols)
            P(f'  -2 ln L {c2:7.1f}  ' + ', '.join(f'{c} {x:+.2f} +- {e:.2f}' for c, x, e in zip(cols, b[1:], se[1:])))
        z['M2 (Msun)'] = pd.cut(z.M2, [0, 0.25, 0.4, 0.6, 0.9, 5])
        g3 = z.groupby(['group', 'M2 (Msun)'], observed=True).agg(targets=('tic', 'size'), expected_on_sheet=('ex', 'sum'), found=('f', 'sum'))
        g3['ratio'] = g3.found/g3.expected_on_sheet; P(g3.round(2).to_string())
    gp = os.path.join(HERE, 'injection-grid.csv')
    if os.path.exists(gp):
        q = pd.read_csv(gp, dtype={'tic': str}); q = q[q.n_cov > 0]; q['either'] = q.ap_pass | q.bulk_flag
        P(f'\ndepth-duration grid ({q.tic.nunique()} targets, covered injections): appointment cuts / dip harvest / either')
        for col in ['ap_pass', 'bulk_flag', 'either']:
            P(f'\n{col}:'); P(q.pivot_table(index='grid_depth', columns='grid_dur', values=col, aggfunc='mean').round(2).to_string())
    out.close()

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'summary'
    if mode == 'validate': validate()
    elif mode == 'conjunction': conjunction_flags()
    elif mode == 'own': run_own(os.path.join(HERE, 'injection-own.csv'))
    elif mode == 'display': run_display(os.path.join(HERE, 'injection-display.csv'))
    elif mode == 'grid': run_grid(os.path.join(HERE, 'injection-grid.csv'))
    summary()
