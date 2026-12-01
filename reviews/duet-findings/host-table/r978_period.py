"""R978 (TIC 245482681): the period is 44.335 d, four times the tabled 11.083501 d, with the deeper eclipse at phase
0.746 of the shallower one.  QLP's sector-86 light curve has lost both sector-86 eclipses; full-frame-image photometry
recovers them where 44.335 d predicts.
Run from the repository root:  python3 reviews/duet-findings/host-table/r978_period.py
Print goes to r978-period-output.txt next to this script.

QLP light curves (QUALITY = 0, 1.5-d running median) via timing/ruwe_all_sectors.py; full-frame-image aperture
photometry via timing/ffi_band_phot.py (2.5-px aperture, 4.5-7 px annulus, normalised to the window median). Eclipses
are timed by the bisector at half depth. Needs numpy, pandas, astropy."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
from ruwe_all_sectors import keys, load, sector
import ffi_band_phot as FB
HERE = os.path.dirname(os.path.abspath(__file__))
TIC, RA, DEC = 245482681, 39.1426667, 57.1188611
CCD = {18: (2, 4), 58: (2, 4), 85: (2, 4), 86: (2, 3)}


def bisector(t, y, c, w=0.5):
    m = np.abs(t - c) < w; tt, yy = t[m], y[m]
    d = -yy.min(); b = tt[yy < -d / 2]
    return (b.min() + b.max()) / 2, d * 1e3, (b.max() - b.min()) * 24


def ffi(sec, a, b):
    r = FB.ffi_lc(RA, DEC, sec, *CCD[sec], [(a, b)])
    t, f = np.array(r['t']), np.array(r['flux']); o = np.argsort(t); t, f = t[o], f[o]
    ok = (t > a) & (t < b) & np.isfinite(f)
    return t[ok], f[ok] / np.median(f[ok]) - 1


ev = []
for k in keys(TIC):
    if 'qlp' not in k: continue
    d = load(k, raw=True)
    if d is None: continue
    t, f = d; s = sector(k)
    y = f / np.array([np.median(f[np.abs(t - x) < 0.75]) for x in t]) - 1
    low = np.where(y < -0.08)[0]
    for g in np.split(low, np.where(np.diff(t[low]) > 0.1)[0] + 1):
        if len(g) >= 3:
            tc, dep, ln = bisector(t, y, t[g][np.argmin(y[g])])
            ev.append(dict(source=f'QLP s{s}', t=round(tc, 4), depth_ppt=round(dep), half_depth_h=round(ln, 1)))
for sec, c in ((58, 2896.68), (58, 2907.92), (85, 3617.29), (86, 3650.3), (86, 3661.55)):
    t, y = ffi(sec, c - 0.45, c + 0.45)
    if sec == 86 and c < 3655: t, y = t[1:], y[1:]   # first frame after the data gap at 3649.7 is a settling frame
    tc, dep, ln = bisector(t, y, c, 0.35)
    ev.append(dict(source=f'FFI s{sec}', t=round(tc, 4), depth_ppt=round(dep), half_depth_h=round(ln, 1)))
ev = pd.DataFrame(ev).sort_values('t').reset_index(drop=True)
print("Eclipses (QLP sector 86 shows none; it is flattened to +-35 ppt wiggles there):")
print(ev.to_string(index=False)); print()
# time on QLP where only QLP sees the eclipse (sector 18), on the full-frame images elsewhere; the sector-85 eclipse
# has its ingress in a data gap (BTJD 3616.98-3617.20) and only its egress is seen, so it is left out of the timing
print("Sector 85: ingress in the data gap BTJD 3616.98-3617.20, egress ends at 3617.44; not used for timing.\n")
ev = ev[(ev.source == 'QLP s18') | (ev.source.str.startswith('FFI') & (ev.source != 'FFI s85'))].reset_index(drop=True)

ph0 = ((ev.t - ev.t.iloc[0]) / 44.334) % 1
shal = ev[np.abs((ph0 + 0.5) % 1 - 0.5) < 0.05]; deep = ev[np.abs(ph0 - 0.746) < 0.05]
P0 = 44.335
n = np.round((shal.t - shal.t.iloc[0]) / P0).astype(int)
c = np.polyfit(n, shal.t, 1); res = (shal.t - np.polyval(c, n)) * 1440
P, T0 = c
cov = np.polyfit(n, shal.t, 1, cov=True)[1]
print(f"Sector-85 egress end vs prediction: the shallower eclipse predicted at {np.polyval(np.polyfit(np.round((shal.t - shal.t.iloc[0]) / 44.334), shal.t, 1), 41):.4f} lasts about 5.6 h at half depth, so it would end near {np.polyval(np.polyfit(np.round((shal.t - shal.t.iloc[0]) / 44.334), shal.t, 1), 41) + 0.16:.3f}\n")
print(f"Shallower eclipses (cycles {list(n)}): P = {P:.5f} +- {np.sqrt(cov[0, 0]):.5f} d, T0 = {T0:.4f}; "
      f"residuals {', '.join(f'{x:+.1f}' for x in res)} min")
ph = ((deep.t - T0) / P) % 1
print(f"Deeper eclipses at phase {', '.join(f'{x:.4f}' for x in ph)} ({len(deep)}, {', '.join(deep.source)})")
print(f"e cos w ~ pi/2 (phase - 0.5) = {np.pi / 2 * (ph.mean() - 0.5):+.3f} (first order)\n")

print("Shorter periods: every factor of 44.335 d puts an eclipse where full-frame images are flat:")
for sec, tc, lab in [(58, T0 + P * round((2885.8 - T0) / P * 2) / 2, 'P/2'), (18, T0 + P * round((1810.6 - T0) / P * 4) / 4, 'P/4')]:
    t, y = ffi(sec, tc - 0.6, tc + 0.6)
    m = np.abs(t - tc) < 0.08
    print(f"  {lab} = {P / (2 if lab == 'P/2' else 4):.4f} d predicts BTJD {tc:.3f} (sector {sec}): "
          f"{-np.mean(y[m]) * 1e3:+.1f} +- {np.std(y[~m]) / np.sqrt(m.sum()) * 1e3:.1f} ppt in {m.sum()} frames")
qlp = []
for k in keys(TIC):
    if 'qlp' in k and sector(k) in (18, 58, 85):
        t, f = load(k, raw=True); qlp.append((t, f / np.array([np.median(f[np.abs(t - x) < 0.75]) for x in t]) - 1))
excl = []
for j in range(2, 45):
    hit = None
    for t, y in qlp:
        for m in range(int((t.min() - T0) / P * j) - 1, int((t.max() - T0) / P * j) + 2):
            if m % j == 0: continue
            tc = T0 + m * P / j
            L = (t > tc - 0.06) & (t <= tc); R = (t > tc) & (t < tc + 0.06)
            if L.sum() >= 3 and R.sum() >= 3 and -np.mean(y[L | R]) < 0.045: hit = tc; break
        if hit: break
    excl.append((j, hit))
print("  P/j for j = 2..44 on QLP sectors 18, 58 and 85 (a predicted shallow eclipse with flat data, under 45 ppt):")
print("    excluded: " + ", ".join(f"j={j}" for j, h in excl if h) + "; not excluded: " + (", ".join(f"j={j}" for j, h in excl if not h) or "none"))
