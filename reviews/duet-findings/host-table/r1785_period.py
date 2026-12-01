"""R1785 (TIC 389203635): the period is 29.2547 d, not 15.245475 d.  A short deep eclipse and a long shallower one
15.29 d later make an eccentric pair (e sin w about 0.5); QLP's sector-67 and -94 light curves have lost the long
eclipses, which full-frame-image photometry recovers, and 29.2547 d predicts both eclipses in sector 105 (2026).
Run from the repository root:  python3 reviews/duet-findings/host-table/r1785_period.py
Print goes to r1785-period-output.txt next to this script.

Full-frame-image aperture photometry via timing/ffi_band_phot.py (2.5-px aperture, 4.5-7 px annulus; frames whose
centroid is more than 0.2 px from the median dropped), normalised outside +-0.4 d of the eclipse; eclipses timed by
the bisector at half depth. Needs numpy, pandas, astropy, tess-point."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_band_phot as FB
from tess_stars2px import tess_stars2px_function_entry as T2P
H = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv').set_index('review_id')
r = H.loc['R1785']; RA, DEC = float(r.ra_deg), float(r.dec_deg)
o = T2P(1, RA, DEC); CCD = {int(s): (int(a), int(b)) for s, a, b in zip(o[3], o[4], o[5])}


def window(sec, c, w=0.7):
    d = FB.ffi_lc(RA, DEC, sec, *CCD[sec], [(c - w, c + w)])
    t, f = np.array(d['t']), np.array(d['flux']); oo = np.argsort(t); t, f = t[oo], f[oo]
    cx = np.array(d['cx'])[oo]; ok = np.isfinite(f) & (np.abs(cx - np.median(cx)) < 0.2) & (np.abs(t - c) < w)
    t, f = t[ok], f[ok]
    return t, f / np.median(f[np.abs(t - c) > 0.4]) - 1


def bisect(t, y):
    dep = -y.min(); b = t[y < -dep / 2]
    return (b.min() + b.max()) / 2, dep * 1e3, (b.max() - b.min()) * 24, b.min() > t.min() and b.max() < t.max()


ev = []
for sec, c, kind in [(27, 2047.80, 'short'), (67, 3130.23, 'short'), (67, 3145.5, 'long'), (94, 3861.60, 'short'), (94, 3876.9, 'long')]:
    t, y = window(sec, c)
    tc, dep, ln, full = bisect(t, y)
    ev.append(dict(sector=sec, kind=kind, t=round(tc, 4), depth_ppt=round(dep), half_depth_h=round(ln, 2), both_sides=full))
ev = pd.DataFrame(ev)
print("Eclipses on full-frame images (QLP has the short ones and loses the long ones: its depth at the sector-67 long\n"
      "eclipse is 18 ppt, and nothing at the sector-94 one):")
print(ev.to_string(index=False)); print()

s = ev[ev.kind == 'short']
d1, d2 = s.t.iloc[1] - s.t.iloc[0], s.t.iloc[2] - s.t.iloc[1]
print(f"Short-eclipse intervals {d1:.4f} and {d2:.4f} d: at the tabled 15.245475 d these are {d1 / 15.245475:.3f} and "
      f"{d2 / 15.245475:.3f} cycles (the second misses by {abs(d2 - 48 * 15.245475) * 24:.1f} h);")
print(f"  as 37 and 25 cycles they give {d1 / 37:.5f} and {d2 / 25:.5f} d.")
n = np.array([0, 37, 62]); c, cov = np.polyfit(n, s.t, 1, cov=True)
P, T0 = c; res = (s.t - np.polyval(c, n)) * 1440
print(f"P = {P:.5f} +- {max(np.sqrt(cov[0, 0]), 2e-5):.5f} d, T0 = {T0:.4f} (short eclipse); residuals "
      + ", ".join(f"{x:+.1f}" for x in res) + " min")
l = ev[ev.kind == 'long']; ph = ((l.t - T0) / P) % 1
print(f"Long eclipse at phase {', '.join(f'{x:.4f}' for x in ph)}; durations long/short = "
      f"{l.half_depth_h.mean() / s.half_depth_h.mean():.2f}")
ecw = np.pi / 2 * (ph.mean() - 0.5); rr = l.half_depth_h.mean() / s.half_depth_h.mean()
esw = (rr - 1) / (rr + 1)
print(f"  first order: e cos w = {ecw:+.3f}, e sin w = {esw:+.2f} (from the duration ratio), e >= {np.hypot(ecw, esw):.2f}\n")

print("Checks:")
for lab, tc in [('half the period (14.627 d) predicts an eclipse at', T0 + 37.5 * P)]:
    t, y = window(67, tc)
    t, y = t[t < 3145.05], y[t < 3145.05]          # before the long eclipse's ingress
    m = np.abs(t - tc) < 0.06; base = np.abs(t - tc) > 0.15
    y = y - np.median(y[base])
    print(f"  {lab} BTJD {tc:.3f} (sector 67, against the 0.5 d before it): {-np.mean(y[m]) * 1e3:+.1f} +- "
          f"{np.std(y[base]) / np.sqrt(m.sum()) * 1e3:.1f} ppt")
for kind, tc in [('short', T0 + 74 * P), ('long', T0 + (74 + ph.mean()) * P)]:
    if tc < 4205.4 or tc > 4233.0: print(f"  sector 105 {kind} eclipse predicted at {tc:.3f}: outside the sector"); continue
    t, y = window(105, tc, 0.8)
    tm, dep, ln, full = bisect(t, y)
    print(f"  sector 105 (2026) {kind} eclipse predicted at BTJD {tc:.4f}: seen at {tm:.4f} ({(tm - tc) * 1440:+.1f} min), "
          f"{dep:.0f} ppt, {ln:.2f} h at half depth" + ('' if full else ' (partly covered)'))
