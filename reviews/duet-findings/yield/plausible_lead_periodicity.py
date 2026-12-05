"""A periodicity screen of the G 11.5-12 review's 40 PLAUSIBLE leads: does each lead's light curve hold a strict short
period (0.6-15 d) that is not Gaia's, and do the review's own events fall on it?
Light curves: QLP SAP flux (quality 0) of every sector on the public bucket, a 1.5-d running median removed, points beyond
8 MAD + 4 ppt dropped (ramps), sectors losing a fifth of their points left out. Box least squares (dy = the scatter,
objective SNR, durations 1-12 h) on all sectors together; a signal counts when its SNR is 15 or more, it is found in at
least two sectors and half of those tested on its own (per-sector box depth over 4 sigma at the joint ephemeris), its
period is not within 2% of Gaia's P or P/n for n = 1-6, nor at 10-16 d (TESS's 13.7-d orbit, where scattered light and
momentum dumps put boxes in most stars), and odd and even depths agree or one is at least half the other (so a single artefact does not
make it). For each such lead the review's own fitted events (timing JSONs, fit_usable) are phased on the ephemeris.
Run from the repository root: python3 reviews/duet-findings/yield/plausible_lead_periodicity.py
Needs numpy, scipy, pandas, astropy, tess-point; network (QLP files). Writes plausible-lead-periodicity.csv and
plausible-lead-periodicity-output.txt here."""
import os, glob, json, urllib.request, numpy as np, pandas as pd
from astropy.io import fits
from astropy.timeseries import BoxLeastSquares
from scipy.ndimage import median_filter
from tess_stars2px import tess_stars2px_function_entry as t2p
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)
CACHE = os.path.expanduser('~/.cache/eba-tess/qlp-attrib'); os.makedirs(CACHE, exist_ok=True)
POP = {}
for f in glob.glob('reviews/2026-11-05-*/**/population.json', recursive=True):
    for k, v in json.load(open(f))['targets'].items(): POP.setdefault(k, v)

def qlp(tic, s):
    t = f'{tic:016d}'; k = f'qlp/s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits'
    p = os.path.join(CACHE, k.split('/')[-1])
    if not os.path.exists(p):
        try: urllib.request.urlretrieve('https://stpubdata.s3.amazonaws.com/mast/hlsp/' + k, p + '.part'); os.replace(p + '.part', p)
        except Exception: return None
    try: d = fits.open(p)[1].data
    except Exception: os.remove(p); return None
    m = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0) & (d['SAP_FLUX'] > 0)
    t, y = np.array(d['TIME'][m], float), np.array(d['SAP_FLUX'][m], float)
    o = np.argsort(t); return t[o], y[o]/np.median(y) - 1

rv = pd.read_csv('faint-band-review.csv', dtype={'tic': str}); rv = rv[rv.physical_verdict == 'PLAUSIBLE']
rows = []
for x in rv.itertuples():
    tic = int(x.tic); g = POP[str(tic)]['gaia']; Pg = float(g['period']); ra, de = float(g['ra']), float(g['dec'])
    secs = sorted(set(int(s) for s in t2p(tic, ra, de)[3]))
    T, Y, S = [], [], []
    for s in secs:
        lc = qlp(tic, s)
        if lc is None or len(lc[0]) < 200: continue
        t, y = lc; k = max(3, int(1.5/np.median(np.diff(t))) | 1); yd = y - median_filter(y, k, mode='nearest')
        mad = 1.4826*np.median(np.abs(yd)); ok = np.abs(yd) < 8*mad + 0.004
        if ok.mean() < 0.8: continue
        T.append(t[ok]); Y.append(yd[ok]); S.append(s)
    ev = []
    for j in sorted(glob.glob(os.path.join(os.path.dirname(x.report), '*timing*.json'))):
        try: d = json.load(open(j))
        except Exception: continue
        for e in (d if isinstance(d, list) else []):
            if isinstance(e, dict) and e.get('fit_usable', True) and 'center_btjd' in e and e['center_btjd'] is not None:
                ev.append(float(e['center_btjd']))
    ev = sorted(set(round(v, 4) for v in ev))
    row = dict(lead=x.sample_id, tic=tic, gaia_P=Pg, sectors=' '.join(map(str, S)), n_review_events=len(ev))
    if len(S) < 1: rows.append(row); P_(f'{x.sample_id} TIC {tic}: no usable QLP sector'); continue
    t = np.concatenate(T); y = np.concatenate(Y); sd = 1.4826*np.median(np.abs(y)); b = BoxLeastSquares(t, y, dy=np.full_like(t, sd))
    durs = np.array([1, 2, 3, 5, 8, 12])/24; base = t.max() - t.min()
    grid = np.exp(np.arange(np.log(0.6), np.log(min(15, base/1.5)), 1/24/base/3))
    r = b.power(grid, durs, objective='snr'); j = np.argmax(r.power)
    P0 = r.period[j]; fine = np.linspace(P0*(1 - 3e-4), P0*(1 + 3e-4), 3001); rf = b.power(fine, durs, objective='snr'); j = np.argmax(rf.power)
    P, Tc, dur, snr, dep = rf.period[j], rf.transit_time[j], rf.duration[j], rf.depth_snr[j], rf.depth[j]
    st = b.compute_stats(P, dur, Tc); od, ev_ = st['depth_odd'][0], st['depth_even'][0]
    persec = []
    for s, ts, ys in zip(S, T, Y):
        ph = ((ts - Tc)/P + 0.5) % 1 - 0.5; inb = np.abs(ph*P) < dur/2
        if inb.sum() < 3: continue
        dd = ys[~inb].mean() - ys[inb].mean(); ee = ys[~inb].std()/np.sqrt(inb.sum()); persec.append((s, dd/ee))
    nsec = sum(z > 4 for _, z in persec)
    alias = any(abs(P/(Pg/n) - 1) < 0.02 for n in range(1, 7))
    oe = min(od, ev_)/max(od, ev_) if max(od, ev_) > 0 else 0
    band = 10 <= P <= 16   # TESS's 13.7-d orbit: scattered light and momentum dumps make boxes at 10-16 d in most stars
    strict = snr >= 15 and nsec >= 2 and 2*nsec >= len(persec) and not alias and not band and oe >= 0.5
    phs = [((e - Tc)/P + 0.5) % 1 - 0.5 for e in ev]; onp = sum(abs(p_*P) < max(dur, 0.1) for p_ in phs)
    row.update(P_box=round(P, 6), dur_h=round(dur*24, 1), depth_ppt=round(1e3*dep, 2), snr=round(snr, 1), odd_even=round(oe, 2),
               sectors_detected=nsec, sectors_tested=len(persec), gaia_alias=alias, tess_orbit_band=band, strict_short_period=strict, review_events_on_it=onp)
    rows.append(row)
    P_(f'{x.sample_id} TIC {tic} (Gaia P {Pg:.2f} d; QLP {S}): best box P {P:.5f} d, {dur*24:.0f} h, {1e3*dep:.2f} ppt, SNR {snr:.0f}, '
       f'odd/even {oe:.2f}, in {nsec} of {len(persec)} sectors{" (a Gaia alias)" if alias else ""}'
       f'{"; STRICT SHORT PERIOD" if strict else ""}; review events on it {onp} of {len(ev)}')
R = pd.DataFrame(rows); R.to_csv(os.path.join(HERE, 'plausible-lead-periodicity.csv'), index=False)
P_(f'\n{int(R.strict_short_period.fillna(False).sum())} of {len(R)} PLAUSIBLE leads hold a strict short period that is not Gaia\'s: '
   + ', '.join(f'{a} ({p} d, {n}/{m} review events)' for a, p, n, m in R[R.strict_short_period.fillna(False)][['lead', 'P_box', 'review_events_on_it', 'n_review_events']].values))
open(os.path.join(HERE, 'plausible-lead-periodicity-output.txt'), 'w').write('\n'.join(OUT) + '\n')
