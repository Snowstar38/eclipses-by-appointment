"""P004 and P008: the shallow sweeps' large timing swings are a neighbour's pulsation in QLP's aperture.

Both rows' review reports (reviews/2026-10-31-appointments/reports/<tic>/REPORT.md) note a pulsating neighbour
that QLP's aperture takes in, and adopt TGLC or a custom aperture. For each: the QLP light curves of the sectors the
sweeps timed (ruwe_all_sectors.load, i.e. QLP's detrended flux), the four strongest Lomb-Scargle lines between 0.2
and 50 c/d with their semi-amplitudes, the light curve's rms, and where the sweep's ephemeris (P_fit and its
sector times in etv-sweep-shallow-sectors.csv / etv-sweep-band30-sectors.csv) puts the eclipse against the
review's primary epoch, in cycles.
Needs numpy, pandas, astropy. Network. Run from the repository root; prints what is kept in
timing/pulsating-neighbour-timing-output.txt."""
import os, sys
import numpy as np, pandas as pd
from astropy.timeseries import LombScargle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R
import etv_sweep_untimed as U

OUT = 'reviews/duet-findings/timing/'
# row: (TIC, review period, review primary epoch BTJD, sectors, sweep sector-means file)
SYS = {'P004': (384026617, 30.05386902, 2903.27302, [63, 64, 89, 90], 'etv-sweep-shallow-sectors.csv'),
       'P008': (112232265, 28.40515, 2978.3647, None, 'etv-sweep-band30-sectors.csv')}

for rid, (tic, P, T0, secs, f) in SYS.items():
    sm = pd.read_csv(OUT + f); sm = sm[(sm.review_id == rid) & (sm.kind == 'pri')]
    secs = secs or sorted(sm.sector.astype(int))
    ph = ((sm.btjd - sm.oc_min / 1440 - T0) / P) % 1
    print(f"{rid} (TIC {tic}): sweep's eclipse times sit at review phase {', '.join(f'{v:.3f}' for v in ph)} "
          f"(0 = the review's primary); sector O-C span {sm.oc_min.max() - sm.oc_min.min():.1f} min")
    for k in U.keys_in(tic, secs):
        if R.product(k) != 'qlp':
            continue
        r = R.load(k)
        if r is None:
            continue
        t, y = r[0], r[1]; ok = np.isfinite(y); t, y = t[ok], y[ok] / np.nanmedian(y[ok])
        ls = LombScargle(t, y); fr, pw = ls.autopower(minimum_frequency=0.2, maximum_frequency=50, samples_per_peak=20)
        lines = []
        for j in np.argsort(pw)[::-1]:
            if all(abs(fr[j] - q) > 0.05 for q in lines):
                lines.append(fr[j])
            if len(lines) == 4:
                break
        amps = [np.ptp(ls.model(t, q)) / 2 * 1000 for q in lines]
        print(f"  s{R.sector(k)} QLP: rms {np.std(y) * 1000:.1f} ppt; lines " +
              ', '.join(f'{q:.3f} c/d ({a:.1f} ppt)' for q, a in zip(lines, amps)))
