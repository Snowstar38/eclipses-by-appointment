"""Switch candidates in ZTF: independent ground photons, season by season, at the TESS ephemeris.

ZTF DR23 light curves within 3" of the target (ztf/ztf_lc.py, catflags 0), each filter's magnitudes turned into flux
relative to that light curve's median. Ephemeris: a line through the TESS mid-times of switch_events.py
(switch-events-ROW.csv). In each ZTF season (points grouped where gaps exceed 60 d) and filter: the mean flux deficit
of points within 0.35 T14 of mid-eclipse (a mid-eclipse shift of up to +-T14/2 allowed, steps of T14/8, the best
taken), against points more than T14 from it, with its error from the out-of-eclipse scatter; and the same
statistic at 40 random phases (away from 0 and 0.5) as a null.
Run from the repository root:  [ZSHIFT=x] python3 reviews/duet-findings/triples/switch_ztf.py ROW_ID RA DEC [EVENTS_CSV]
(ZSHIFT: the largest mid-eclipse shift tried, in T14, default 0.5; EVENTS_CSV: the switch-events file for the line.)
Appends to switch-ztf-output.txt next to this script.
"""
import importlib.util, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sp = importlib.util.spec_from_file_location('z', os.path.join(HERE, '..', 'ztf', 'ztf_lc.py'))
z = importlib.util.module_from_spec(sp); sp.loader.exec_module(z)
rid, ra, dec = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
ev = sys.argv[4] if len(sys.argv) > 4 else f'switch-events-{rid}.csv'
ZS = float(os.environ.get('ZSHIFT', '0.5'))
e = pd.read_csv(os.path.join(HERE, ev))
A = np.vstack([np.ones(len(e)), e.cycle]).T; c = np.linalg.lstsq(A, e.tc, rcond=None)[0]
T0, P = c[0], c[1]; W = np.median(e.T14_h) / 24
L = [f'{rid}: ZTF at the TESS ephemeris of {ev} (shifts up to {ZS} T14) T0 {T0:.4f} + {P:.6f} E (cycle 0 as in switch-events), T14 {W*24:.2f} h']
rng = np.random.default_rng(1)
for l in z.lightcurves(ra, dec, 3):
    if len(l['t']) < 40: continue
    t = l['t']; f = 10**(-0.4 * (l['mag'] - np.median(l['mag']))) - 1
    o = np.argsort(t); t, f = t[o], f[o]
    br = np.where(np.diff(t) > 60)[0]; seg = np.split(np.arange(len(t)), br + 1)
    for s in seg:
        ts, fs = t[s], f[s]
        def stat(ph0, shifts):
            best = None
            for sh in shifts:
                dt = (((ts - T0) / P - ph0 + 0.5) % 1 - 0.5) * P - sh
                inn = np.abs(dt) < 0.35 * W; out = np.abs(dt) > W
                if inn.sum() < 2 or out.sum() < 10: continue
                sd = 1.4826 * np.median(np.abs(fs[out] - np.median(fs[out])))
                dep = np.median(fs[out]) - np.mean(fs[inn]); err = sd / np.sqrt(inn.sum())
                if best is None or dep > best[0]: best = (dep, err, inn.sum(), sh)
            return best
        sh = np.arange(-ZS, ZS + 0.001, 0.125) * W
        b = stat(0.0, sh)
        nul = [x[0] for x in (stat(p, sh) for p in rng.uniform(0.1, 0.9, 40)) if x is not None and abs(1) > 0]
        nul = [x for x in nul]
        if b is None:
            L.append(f'  {l["filter"]} sep {l["sep"]:.1f}" BTJD {ts.min():.0f}-{ts.max():.0f}: {len(ts)} pts, no point in eclipse'); continue
        if len(nul) < 10:
            L.append(f'  {l["filter"]} sep {l["sep"]:.1f}" BTJD {ts.min():.0f}-{ts.max():.0f}: {len(ts)} pts, {b[2]} in eclipse, too few for a null'); continue
        q = np.mean(np.array(nul) >= b[0])
        L.append(f'  {l["filter"]} sep {l["sep"]:.1f}" BTJD {ts.min():.0f}-{ts.max():.0f}: {len(ts)} pts, {b[2]} in eclipse, '
                 f'deficit {b[0]*1e3:.0f} ± {b[1]*1e3:.0f} ppt at {b[3]*24:+.1f} h; random-phase null: 95th pct {np.percentile(nul, 95)*1e3:.0f} ppt, '
                 f'fraction at or above {q:.2f}')
        if q <= 0.05:
            dt = (((ts - T0) / P + 0.5) % 1 - 0.5) * P - b[3]; k = np.abs(dt) < 0.35 * W
            L.append('     in eclipse: ' + ', '.join(f'BTJD {x:.3f} ({y*1e3:+.0f} ppt)' for x, y in zip(ts[k], -fs[k])))
print('\n'.join(L))
open(os.path.join(HERE, 'switch-ztf-output.txt'), 'a').write('\n'.join(L) + '\n')
