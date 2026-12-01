"""R1643 (TIC 72149493): all three eclipses the tabled 24.4449681-d ephemeris predicts are there, 54-58 ppt deep (the
tabled depth is 51.1 ppt) and about 27 h long at half depth, more than twice the tabled 12 h duration.  QLP's
detrended flux (KSPSAP_FLUX, DET_FLUX) removes them entirely, which is why sparse_rows_check.py, run on that flux,
found two of them absent; QLP's SAP flux, TESS-SPOC and full-frame-image photometry agree.
Run from the repository root:  python3 reviews/duet-findings/host-table/r1643_depth.py
Print goes to r1643-depth-output.txt next to this script.

Full-frame images via timing/ffi_band_phot.py (2.5-px aperture, 4.5-7 px annulus), QLP and TESS-SPOC light curves
from MAST's public bucket (QUALITY = 0). Depth: mean within 0.1 d of the predicted centre against the median 1.2-2.5 d
from it; half-depth length from 0.05-d bins. Needs numpy, pandas, astropy, tess-point."""
import os, sys
import numpy as np, pandas as pd
from astropy.io import fits
sys.path.insert(0, 'reviews/duet-findings/timing')
from ruwe_all_sectors import keys, load, sector, CACHE
import ffi_band_phot as FB
from tess_stars2px import tess_stars2px_function_entry as T2P
H = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv').set_index('review_id')
r = H.loc['R1643']; RA, DEC, TIC = float(r.ra_deg), float(r.dec_deg), int(r.tic)
P, T0 = float(r.adopted_period_days), float(r.adopted_epoch_btjd)
o = T2P(1, RA, DEC); CCD = {int(s): (int(a), int(b)) for s, a, b in zip(o[3], o[4], o[5])}
print(f"R1643: tabled P {P} d, epoch {T0}, depth {r.depth_ppt} ppt, duration {r.duration_h} h\n")


def measure(t, f, tc):
    base = (np.abs(t - tc) > 1.2) & (np.abs(t - tc) < 2.5); core = np.abs(t - tc) < 0.1
    if base.sum() < 5 or core.sum() < 3: return np.nan, np.nan
    y = f / np.median(f[base]) - 1
    dep = -np.mean(y[core])
    g = np.arange(tc - 1.2, tc + 1.2, 0.05); b = np.array([np.mean(y[(t >= a) & (t < a + 0.05)]) if ((t >= a) & (t < a + 0.05)).sum() else np.nan for a in g])
    inn = g[b < -dep / 2] + 0.025
    return dep * 1e3, ((inn.max() - inn.min()) * 24 if len(inn) and dep > 0.005 else np.nan)


rows = []
for k in keys(TIC):
    s = sector(k); prod = 'qlp' if 'qlp' in k else 'tess-spoc' if 'tess-spoc' in k else 'spoc'
    load(k); d = fits.open(os.path.join(CACHE, k.split('/')[-1]))[1].data
    t = np.array(d['TIME'], float); q = np.array(d['QUALITY']) == 0
    cols = [c for c in ('SAP_FLUX', 'KSPSAP_FLUX', 'DET_FLUX', 'PDCSAP_FLUX') if c in d.columns.names]
    tcs = [T0 + n * P for n in range(int(np.ceil((t[np.isfinite(t)].min() - T0) / P)), int(np.floor((t[np.isfinite(t)].max() - T0) / P)) + 1)]
    for tc in tcs:
        for c in cols:
            f = np.array(d[c], float); m = q & np.isfinite(f) & np.isfinite(t)
            dep, ln = measure(t[m], f[m], tc)
            rows.append(dict(sector=s, source=f'{prod} {c}', t_pred=round(tc, 3), depth_ppt=round(dep, 1), half_depth_h=round(ln, 1)))
for s in sorted({x['sector'] for x in rows}):
    tc = [x['t_pred'] for x in rows if x['sector'] == s][0]
    dd = FB.ffi_lc(RA, DEC, s, *CCD[s], [(tc - 2.5, tc + 2.5)])
    t, f = np.array(dd['t']), np.array(dd['flux']); ok = np.isfinite(f)
    dep, ln = measure(t[ok], f[ok], tc)
    rows.append(dict(sector=s, source='full-frame images', t_pred=round(tc, 3), depth_ppt=round(dep, 1), half_depth_h=round(ln, 1)))
R = pd.DataFrame(rows).sort_values(['sector', 'source'])
print("At each predicted eclipse of the tabled ephemeris:")
print(R.to_string(index=False))
