"""Eclipse times of chosen December 19 additions from the full-frame cubes alone, with no QLP time in them, set against
the sweep's clock-corrected QLP times of the same eclipses (additions_etv_sweep.py's corrections).
Per sector: the star's cube and pixel from ffi_wcs.locate (cube WCS), an 11 x 11 cutout, background from the faintest
third of the pixels, a 3 x 3 aperture, frames with no quality bit; cube mid-times moved from the CCD's reference pixel to
the star. Each eclipse is fitted with the fold review's own template (phot.json P, T0, depth, T14, flat fraction;
eclib.event_times: centre time and depth scale, constant baseline). Prints, per sector, the cube and QLP O-C against the
phot.json ephemeris and their difference.
Run from the repository root (numpy, pandas; network): python3 reviews/duet-findings/timing/cube_retime.py R2041 R2087 R2461 R2586
  R2466 R2856 R2734 R2909 R2549 R2234 > reviews/duet-findings/timing/cube-retime-output.txt (R2586: no cube eclipse passes), then
  ... cube_retime.py R2139 R2311 R2320 R2872 R2393 R2672 R2390 >> cube-retime-output.txt; rows of other systems are kept."""
import os, sys, json
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
for p in (HERE, os.path.join(HERE, '..', 'ffi-pixels'), os.path.join(HERE, '..', 'novelty'), os.path.join(ROOT, 'reviews', '2026-12-19-dr4-fold-review', 'scripts')):
    sys.path.insert(0, p)
import ffi_wcs as FW, pix as X, eclib as E, tess_cube as TC  # noqa: E402
from time_offsets import correction_min, extra_err_min  # noqa: E402

host = pd.read_csv(os.path.join(ROOT, 'reviews', '2026-12-19-dr4-adjudication', 'host-stars.csv'), encoding='utf-8-sig', dtype={'tic': str}).set_index('review_id')


def cube_lc(s, ra, dec):
    loc = FW.locate(s, ra, dec)
    if not loc: return None
    cam, ccd, col, row = loc[0]
    L = X.layout(s, cam, ccd); N = L['n'][1]
    col0, row0 = int(round(col)) - X.H, int(round(row)) - X.H
    cube = X.cutout(L, row0, col0)
    LL = TC.layout(L['url']); T = TC.times(L['url'], LL)
    t = (T['TSTART'] + T['TSTOP']) / 2; q = T.get('DQUALITY', np.zeros(len(t)))
    w = FW.cube_meta(s, cam, ccd)['wcs']
    t = t + (E.bary_delay(t, ra, dec) - E.bary_delay(t, w['CRVAL1'], w['CRVAL2']))
    ok = (q == 0) & np.isfinite(cube).all(axis=(0, 1)) & np.isfinite(t)
    med = np.nanmedian(cube[:, :, ok], axis=2); faint = med <= np.percentile(med, 33)
    bkg = np.median(cube[faint], axis=0); cb = cube - bkg[None, None, :]
    ax, ay = int(round(col - col0)), int(round(row - row0))
    ap = cb[ay - 1:ay + 2, ax - 1:ax + 2].sum(axis=(0, 1)).astype(float)
    ok &= np.isfinite(ap) & (ap > 0)
    return t[ok], ap[ok] / np.median(ap[ok]), cam, ccd


rows = []
for rid in sys.argv[1:]:
    h = host.loc[rid]; tic = h.tic
    d = json.load(open(os.path.join(ROOT, 'reviews', '2026-12-19-dr4-fold-review', 'stars', tic, 'phot.json')))
    ev = pd.DataFrame(d['events'], columns=d['events_columns']); ev = ev[ev.used == 1]
    P, T0, dep, T14, fin = d['P'], d['T0'], d['depth_ppt'] / 1000, d['T14_h'] / 24, d['fin']
    for s in sorted(set(ev.sector)):
        e = ev[ev.sector == s]
        qlp = (e.source == 'qlp').values; tq = e.time_btjd.values
        corr = np.where(qlp, correction_min(e.sector.values, tq, h.ra_deg, h.dec_deg, tic=tic), 0.0)
        oq = (tq - corr / 1440 - (T0 + e.cycle.values * P)) * 1440
        eq = np.hypot(e.time_err_d.values * 1440, np.where(qlp, extra_err_min(e.sector.values, tic=tic, btjd=tq), 0))
        try: lc = cube_lc(int(s), h.ra_deg, h.dec_deg)
        except Exception as ex: lc = None; print(rid, s, 'cube failed', repr(ex)[:80], flush=True)
        if lc is None: continue
        t, f, cam, ccd = lc
        sig = np.full(len(f), np.std(np.diff(f)) / np.sqrt(2))
        ce = [x for x in E.event_times(t, f, sig, P, T0, dep, T14, fin) if not x['edge'] and x['amp'] > 0.3]
        if not ce: continue
        oc = np.array([(x['tc'] - (T0 + x['n'] * P)) * 1440 for x in ce]); ec = np.array([x['et'] * 1440 for x in ce])
        w = ec ** -2; wq = eq ** -2
        mc, mq = np.sum(w * oc) / w.sum(), np.sum(wq * oq) / wq.sum()
        emc = max(w.sum() ** -0.5, oc.std(ddof=1) / np.sqrt(len(oc)) if len(oc) > 1 else 0)
        emq = max(wq.sum() ** -0.5, oq.std(ddof=1) / np.sqrt(len(oq)) if len(oq) > 1 else 0)
        rows.append(dict(review_id=rid, tic=tic, sector=int(s), camera=cam, ccd=ccd, n_cube=len(ce), cube_oc_min=mc, cube_err=emc,
                         source=e.source.iloc[0], n_sweep=len(e), sweep_oc_min=mq, sweep_err=emq, clock_corr_min=float(np.mean(corr)), diff_min=mc - mq))
        print(rows[-1] and f"{rid} s{s}: cube {mc:+.2f} +- {emc:.2f} ({len(ce)})  sweep[{e.source.iloc[0]}] {mq:+.2f} +- {emq:.2f} ({len(e)}; clock {np.mean(corr):+.2f})  diff {mc - mq:+.2f}", flush=True)
R = pd.DataFrame(rows)
if len(R):
    f = os.path.join(HERE, 'cube-retime.csv')
    if os.path.exists(f):                                   # keep other systems' rows from earlier runs
        old = pd.read_csv(f, dtype={'tic': str}); R = pd.concat([old[~old.review_id.isin(sys.argv[1:])], R])
    R.to_csv(f, index=False, float_format='%.3f')
    g = R[(R.cube_err < 1.5) & (R.sweep_err < 1.5)]
    z = g.diff_min / np.hypot(g.cube_err, g.sweep_err)
    print(f'\nall systems in cube-retime.csv: {len(g)} star-sectors with both errors < 1.5 min: cube minus sweep median {g.diff_min.median():+.2f} min, chi2 {np.sum(z ** 2):.1f} for {len(g)} '
          f'(QLP sectors {int((g.source == "qlp").sum())}, cube sectors {int((g.source == "ffi").sum())})')
