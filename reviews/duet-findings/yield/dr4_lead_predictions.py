"""The G 11.5-12 review's PLAUSIBLE leads whose events DR4's period puts on whole cycles (dr4_lead_cycles.py): every
other predicted eclipse in every TESS sector that holds the star, measured.
Ephemeris: the lead's own like events (dr4-lead-cycles.csv) on a linear fit with the cycle counts that DR4's period
gives (each event time to 0.005 d); for TIC 437230472 (Z125) its two unlike events are the two kinds half a period apart.
Light curves: QLP SAP flux from the public bucket for sectors up to 98 (30-min bins), and for later sectors aperture
photometry on 15 x 15 pixel cutouts of the FFI cubes (novelty/tess_cube.py; a 1.6-px aperture at tess-point's position;
binned to 30 min), on the star's own pixel position. At each predicted time inside the data a box of the lead's own duration, centre free within
3 sigma of the prediction plus 0.05 d, is fitted with a quadratic baseline over +-1.5 d (at least 60% of the box and of
each side covered); the null is the same fit, over the same search window, at 60 random centres in the same sector clear of predictions.
Events the review itself fitted are marked; the rest are out of sample. A box with a data gap of 0.25 d or more within
0.5 d of its edges is flagged, since QLP's orbit-gap edges carry ramps.
Single-event PLAUSIBLE leads with a DR4 SB solution at DR3's period are run the same way from their one event and
DR4's period and error (predictions whose 3 sigma exceeds 2 d are not tested).
Run from the repository root: python3 reviews/duet-findings/yield/dr4_lead_predictions.py
Needs numpy, pandas, astropy, tess-point. Writes dr4-lead-predictions.csv and dr4-lead-predictions-output.txt here."""
import os, sys, json, glob, urllib.request, numpy as np, pandas as pd
from astropy.io import fits
from tess_stars2px import tess_stars2px_function_entry as t2p
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = []
sys.path.insert(0, os.path.join(HERE, '..', 'novelty')); import tess_cube as TC
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)
CACHE = os.path.expanduser('~/.cache/eba-tess/qlp-leads'); os.makedirs(CACHE, exist_ok=True)
cyc = pd.read_csv(os.path.join(HERE, 'dr4-lead-cycles.csv'))
LEADS = ['Z003', 'E013', 'E018', 'E020', 'E026', 'Z125']
# single-event leads: the event and DR4's period (sigma_P from DR4) predict the rest
rv = pd.read_csv('faint-band-review.csv', dtype={'tic': str}); rv = rv[rv.physical_verdict == 'PLAUSIBLE']
g4 = pd.read_csv('reviews/2026-12-04-fable51-dec4-asks/lowm2_dr4.csv').set_index('tic')
SINGLE = []
for x in rv.itertuples():
    if x.sample_id in LEADS or x.sample_id in cyc.lead.values: continue
    ev = []
    for j in sorted(glob.glob(os.path.join(os.path.dirname(x.report), '*timing*.json'))):
        for e in json.load(open(j)):
            if isinstance(e, dict) and e.get('fit_usable', True) and 'center_btjd' in e:
                ev.append((float(e['center_btjd']), float(e.get('depth_ppt', np.nan)), float(e.get('duration_d', np.nan))))
    ev = sorted(set(ev))
    tic = int(x.tic)
    if len(ev) != 1 or tic not in g4.index or str(g4.loc[tic, 'dr4_P_match']) != 'True': continue
    SINGLE.append((x.sample_id, tic, ev[0], float(g4.loc[tic, 'dr4_P']), float(g4.loc[tic, 'dr4_P_err'])))

def pos(tic):
    for f in glob.glob('reviews/2026-11-05-*/**/population.json', recursive=True):
        d = json.load(open(f))['targets'].get(str(tic))
        if d: return float(d['gaia']['ra']), float(d['gaia']['dec'])

def qlp(tic, s):
    t = f'{tic:016d}'; k = f'qlp/s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits'
    p = os.path.join(CACHE, k.split('/')[-1])
    for attempt in (0, 1):
        if not os.path.exists(p):
            try: urllib.request.urlretrieve('https://stpubdata.s3.amazonaws.com/mast/hlsp/' + k, p + '.part'); os.replace(p + '.part', p)
            except Exception: return None
        try: d = fits.open(p)[1].data; d['TIME']; break
        except Exception: os.remove(p)  # a cut-off download: fetch it again once
    else: return None
    m = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0)
    return np.array(d['TIME'][m], float), np.array(d['SAP_FLUX'][m], float)/np.nanmedian(d['SAP_FLUX'][m]) - 1

def cube(tic, s, cam, ccd, col, row):
    """Aperture on the target's own tess-point position (radius 1.6 px), not on the brightest nearby pixel, since several
    of these faint stars sit 2-3 px from a brighter neighbour; background the median of pixels 5 px or more away."""
    try: d = TC.cached_cutout(s, cam, ccd, int(round(row)) - 8, int(round(col)) - 8, 15, f'tic{tic}')
    except Exception: return None
    f = d['flux']; yc, xc = 7 + (row - round(row)), 7 + (col - round(col))
    yy, xx = np.mgrid[:15, :15]; r = np.hypot(yy - yc, xx - xc); ap = r <= 1.6; bk = r >= 5
    bkg = np.nanmedian(f[bk], axis=0); fl = np.nansum(f[ap] - bkg, axis=0)
    t = (d['TSTART'] + d['TSTOP'])/2; ok = (d['DQUALITY'] == 0) & np.isfinite(fl) & (fl > 0)
    return t[ok], fl[ok]/np.median(fl[ok]) - 1

def bin30(t, y):
    b = np.floor((t - t[0])/(30/1440)).astype(int); nb = np.bincount(b); ok = nb > 0
    return np.bincount(b, t)[ok]/nb[ok], np.bincount(b, y)[ok]/nb[ok]

def boxfit(t, y, tc, w, hw):
    best = None
    for c in np.arange(tc - hw, tc + hw + 1e-9, 0.01):
        sel = np.abs(t - c) < w/2 + 1.5; tt, yy = t[sel], y[sel]; x = tt - c
        inb = np.abs(x) < w/2
        if inb.sum() < 0.6*w*48 or (x < -w/2).sum() < 0.6*1.5*48 or (x > w/2).sum() < 0.6*1.5*48: continue
        A = np.vstack([np.ones_like(x), x, x*x, -inb.astype(float)]).T; cf, *_ = np.linalg.lstsq(A, yy, rcond=None)
        if best is None or cf[3] > best[1]: best = (c, cf[3])
    return best

rows = []
def one(L, refit=None):
        single = L not in LEADS
        if single:
            _, tic, e0, P, eP = next(z for z in SINGLE if z[0] == L)
            ev = [(e0[0], 0, e0[1], e0[2])]; w = max(e0[2], 0.08); T0 = e0[0]
            cov = np.array([[0.005**2, 0.], [0., eP**2]])
            if refit is not None: T0, P, cov, ev = refit
        elif L == 'Z125':
            tic = 437230472; ev = [(1551.5908, 0.0, 18.2, 1.68), (4076.3728, 53.5, 40.7, 1.73)]; w = 1.7
        else:
            c = cyc[(cyc.lead == L) & cyc.like]; tic = int(c.tic.iloc[0]); P0 = c.P_ecl_if_int.iloc[0]
            ts = sorted(set(c.t1) | set(c.t2)); t0 = ts[0]
            ev = [(t, round((t - t0)/P0), np.nan, np.nan) for t in ts]; w = float(np.median(np.r_[c.w1, c.w2]))
        if not single:
            n = np.array([e[1] for e in ev], float); tt = np.array([e[0] for e in ev])
            A = np.vstack([np.ones_like(n), n]).T; cf, *_ = np.linalg.lstsq(A, tt, rcond=None); T0, P = cf
            cov = 0.005**2*np.linalg.inv(A.T@A)
        if L == 'Z125': P = P  # one cycle unit = one full period; kinds alternate every half
        ra, dec = pos(tic); r = t2p(tic, ra, dec)
        tag = '' if not single else (' (single event, DR4 period)' if refit is None else ' (refit on its recovered events)')
        P_(f'\n{L} TIC {tic}{tag}: ephemeris T0 {T0:.4f} BTJD, P {P:.5f} +- {np.sqrt(cov[1,1]):.5f} d, box {w:.2f} d; review events {", ".join(f"{e[0]:.3f}" for e in ev)}')
        for s, cam, ccd, col, row in sorted(set(zip(r[3], r[4], r[5], r[6], r[7]))):
            s = int(s)
            lc = qlp(tic, s) if s <= 98 else None
            src = 'QLP'
            if lc is None and s >= 92: lc = cube(tic, s, int(cam), int(ccd), float(col), float(row)); src = 'FFI cube'
            if lc is None or len(lc[0]) < 100: P_(f'  s{s}: no light curve'); continue
            t, y = bin30(*lc)
            step = 0.5 if L == 'Z125' else 1.0
            ks = np.arange(np.ceil((t.min() - 1 - T0)/(P*step)), np.floor((t.max() + 1 - T0)/(P*step)) + 1)*step
            preds = [(k, T0 + k*P, np.sqrt(cov[0, 0] + k*k*cov[1, 1] + 2*k*cov[0, 1])) for k in ks]
            NULL = {}
            def nulls_for(hw):
                """The null searches the same window as the prediction, so a wide search is not favoured over the null."""
                key = round(hw, 2)
                if key not in NULL:
                    rng = np.random.default_rng(s); out = []
                    for _ in range(200):
                        c0 = rng.uniform(t.min() + 1.6, t.max() - 1.6)
                        if any(abs(c0 - p[1]) < 1 + w + hw for p in preds): continue
                        b = boxfit(t, y, c0, w, hw)
                        if b: out.append(b[1])
                        if len(out) >= 60: break
                    NULL[key] = np.array(out)
                return NULL[key]
            for k, tc, sg in preds:
                if 3*sg + 0.05 > 2.0: P_(f'  s{s} cycle {k:g}: predicted {tc:.3f} +- {sg:.3f}, too uncertain to test'); continue
                b = boxfit(t, y, tc, w, 3*sg + 0.05); nulls = nulls_for(3*sg + 0.05)
                known = any(abs(tc - e[0]) < 0.3 for e in ev)
                kind = ('B' if (k % 1) else 'A') if L == 'Z125' else 'same kind'
                if b is None:
                    P_(f'  s{s} ({src}) cycle {k:g} {kind}: predicted {tc:.3f} +- {sg:.3f}, not covered'); continue
                pct = (nulls < b[1]).mean() if len(nulls) else np.nan
                near = t[np.abs(t - b[0]) < w/2 + 0.5]
                clean = len(near) > 2 and np.max(np.diff(np.r_[b[0] - w/2 - 0.5, near, b[0] + w/2 + 0.5])) < 0.25
                P_(f'  s{s} ({src}) cycle {k:g} {kind}: predicted {tc:.3f} +- {sg:.3f}, box depth {b[1]*1e3:6.2f} ppt at {b[0]:.3f} '
                   f'({(b[0]-tc)*24:+.1f} h); null 95th {np.percentile(nulls, 95)*1e3 if len(nulls) else np.nan:5.2f} ppt, percentile {pct:.2f}; '
                   f'{("in the refit" if refit is not None else "review event") if known else "out of sample"}{"" if clean else "; a data gap within 0.5 d of the box"}')
                rows.append(dict(lead=L, refit=refit is not None, single_event=single, tic=tic, sector=s, source=src, cycle=k, kind=kind, t_pred=round(tc, 4), sigma=round(sg, 4),
                                 t_fit=round(b[0], 3), depth_ppt=round(b[1]*1e3, 2), null95_ppt=round(np.percentile(nulls, 95)*1e3, 2) if len(nulls) else np.nan,
                                 null_pct=round(pct, 3), review_event=known, clear_of_gaps=clean))

for L in LEADS + [z[0] for z in SINGLE]: one(L)
# Single-event leads that recur: the review event plus every out-of-sample box clear of gaps, above all of its null
# (percentile 0.99) and at least half the review depth, refitted to a linear ephemeris and searched again.
d = pd.DataFrame(rows); P_('\nREFITS')
for L, g in d[d.single_event].groupby('lead', sort=False):
    rd = g[g.review_event].depth_ppt.max()
    ok = g[g.review_event | ((g.null_pct >= 0.99) & g.clear_of_gaps & (g.depth_ppt >= 0.5*rd))].drop_duplicates('cycle')
    if (~ok.review_event).sum() < 1: continue
    A = np.vstack([np.ones(len(ok)), ok.cycle]).T; cf, *_ = np.linalg.lstsq(A, ok.t_fit, rcond=None)
    r = ok.t_fit - A@cf; s2 = max(np.sum(r**2)/max(len(ok) - 2, 1), 0.005**2) if len(ok) > 2 else 0.02**2
    cov = s2*np.linalg.inv(A.T@A)
    P_(f'{L}: {len(ok)} events (cycles {", ".join(f"{c:g}" for c in ok.cycle)}), P {cf[1]:.5f} +- {np.sqrt(cov[1,1]):.5f} d, '
       f'residuals {", ".join(f"{x*24:+.1f}" for x in r)} h; depths {", ".join(f"{x:.1f}" for x in ok.depth_ppt)} ppt')
    rows[:] = [x for x in rows if not (x['lead'] == L and x['refit'])]
    one(L, (cf[0], cf[1], cov, [(t, c, np.nan, np.nan) for t, c in zip(ok.t_fit, ok.cycle)]))
pd.DataFrame(rows).to_csv(os.path.join(HERE, 'dr4-lead-predictions.csv'), index=False)
open(os.path.join(HERE, 'dr4-lead-predictions-output.txt'), 'w').write('\n'.join(OUT) + '\n')
