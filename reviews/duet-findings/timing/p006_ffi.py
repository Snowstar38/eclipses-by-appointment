"""P006 (TIC 4808224, 25.083 d, 51 ppt): primary times from TESS full-frame images in every sector tess-point
lists up to 110 (8, 9, 35, 62, 89, 99; sector 99's one predicted primary falls in the mid-sector gap, which the
script reports), all with the same
timing/ffi_times.py's cutout photometry and profile fit; the window is widened to +-0.6 d for the long eclipse.
Then the times (events with ingress and egress covered) against a line, a parabola and circular light-travel
orbits; the shallow sweep's sector means are printed for comparison.
Needs numpy, scipy, pandas, astropy, tess-point. Network. Run from the repository root; writes
timing/p006-ffi-times.csv and prints what is kept in timing/p006-ffi-output.txt."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ffi_times as F

OUT = 'reviews/duet-findings/timing/'
RID, P, T0 = 'P006', 25.08348476, 1526.830229          # review period and primary epoch (REPORT.md)
W = 0.6
ra, dec = F.acc.loc[RID, 'ra_deg'], F.acc.loc[RID, 'dec_deg']
tp = F.t2p(0, ra, dec); pos = {int(s): (int(c), int(k), cp, rp) for s, c, k, cp, rp in zip(tp[3], tp[4], tp[5], tp[6], tp[7])}
rows = []
for sec in (8, 9, 35, 62, 89, 99):
    cam, ccd, cp, rp = pos[sec]
    L = F.listing(sec, cam, ccd)
    lo, hi = F.ftime(L[0]) - 1, F.ftime(L[-1]) + 1
    E = np.arange(np.ceil((lo - T0) / P), np.floor((hi - T0) / P) + 1)
    ts = np.array([F.ftime(k) for k in L]); inwin = [e for e in E if np.any(np.abs(ts - (T0 + P * e)) < W)]
    if not inwin:
        print(f"s{sec}: frames cover BTJD {ts.min():.2f}-{ts.max():.2f}; the predicted primaries "
              f"({', '.join(f'{T0 + P * e:.2f}' for e in E)}) fall outside them (gaps "
              f"{', '.join(f'{ts[j]:.2f}-{ts[j + 1]:.2f}' for j in np.where(np.diff(ts) > 0.1)[0])})")
        continue
    d = F.cutout(RID, sec, cam, ccd, cp, rp, [(T0 + P * e - W, T0 + P * e + W) for e in inwin])
    t, bc, fl = F.photometry(d); tsc = t - bc; tb = tsc + F.bary(tsc, ra, dec)
    cyc = np.round((tb - T0) / P)
    for e in np.unique(cyc):
        m = (cyc == e) & (np.abs(tb - (T0 + P * e)) < W)
        if m.sum() < 0.5 * 2 * W * 86400 / np.median(np.diff(tsc) * 86400):
            continue
        k = m & (np.abs(fl - np.median(fl[m])) < 0.3)
        p, pe, rms = F.fit_events([(tb[k], fl[k])])
        tt = tb[k]; t0 = p[2]
        both = np.sum((tt > t0 - 2 * p[0]) & (tt < t0)) >= 4 and np.sum((tt < t0 + 2 * p[0]) & (tt > t0)) >= 4
        rows.append(dict(sector=sec, cycle=int(e), t_mid_btjd=round(t0, 6), err_min=round(pe[2] * 1440, 2), depth=round(p[5], 4),
                         width_d=round(p[0], 4), rms=round(rms, 5), both_sides=both, oc_min=round((t0 - T0 - P * e) * 1440, 2)))
        print(f"s{sec} cycle {int(e)}: {m.sum()} frames, t_mid {t0:.5f} +- {pe[2] * 1440:.2f} min, depth {p[5]:.4f}, "
              f"shape d {p[0]:.4f} d, O-C {(t0 - T0 - P * e) * 1440:+.2f} min, ingress and egress covered: {both}")
ff = pd.DataFrame(rows); ff.to_csv(OUT + 'p006-ffi-times.csv', index=False)
sw = pd.read_csv(OUT + 'etv-sweep-shallow-sectors.csv'); sw = sw[(sw.review_id == RID) & (sw.kind == 'pri')]
print('\nsweep sector means for comparison (its own ephemeris, min): ' +
      ', '.join(f's{int(r.sector)} {r.oc_min:+.1f} +- {r.err_min:.1f}' for _, r in sw.iterrows()))
ff = ff[ff.both_sides]
x = ff.cycle.values.astype(float); y = ff.t_mid_btjd.values; e = np.hypot(ff.err_min.values, 0.5) / 1440
for deg in (1, 2):
    A = np.vstack([x ** k for k in range(deg + 1)]).T
    c, *_ = np.linalg.lstsq(A / e[:, None], y / e, rcond=None); r = (y - A @ c) / e
    print(f"degree {deg}: chi2 {np.sum(r ** 2):.1f} for {len(x) - deg - 1}; residuals (min) " + ', '.join(f'{v:+.1f}' for v in r * e * 1440)
          + (f"; quadratic term {c[2] * 1440:+.2e} min/cycle^2, dP/dt {2 * c[2] / c[1] * 365.25:+.2e} d/yr" if deg == 2 else ''))
best = None
for Pout in np.arange(1000, 12001, 100):
    A = np.vstack([np.ones_like(x), x, np.sin(2 * np.pi * y / Pout), np.cos(2 * np.pi * y / Pout)]).T
    c, *_ = np.linalg.lstsq(A / e[:, None], y / e, rcond=None); ch = np.sum(((y - A @ c) / e) ** 2)
    if best is None or ch < best[0]:
        best = (ch, Pout, np.hypot(c[2], c[3]) * 1440)
print(f"circular light travel, P_out 1000-12000 d: best chi2 {best[0]:.1f} for {len(x) - 4} at {best[1]:.0f} d, semi-amplitude {best[2]:.1f} min")
