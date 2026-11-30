"""R1003's 2026 primary eclipses timed on SPOC full-frame images (sectors 99, 100, 101), as an independent product
for the QLP s99/s101 and SPOC s100 times in triples/fable-r1003/. Same machinery as timing/ffi_times.py (cutouts
from MAST's public bucket, header BARYCORR removed and the target's barycentric correction recomputed); the
windows come from the clock-corrected deep events. Writes timing/r1003-ffi-times.csv.
usage (from the repository root, network): python3 reviews/duet-findings/timing/r1003_ffi_times.py"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ffi_times as F  # noqa: E402

RID, SECTORS = 'R1003', (99, 100, 101)
ev = pd.read_csv('reviews/duet-findings/triples/fable-r1003/r1003_events_clock_corrected.csv'); ev = ev[ev.depth_ppt > 50]
P, T0 = np.polyfit(ev.epoch, ev.t_btjd, 1)
ra, dec = F.acc.loc[RID, 'ra_deg'], F.acc.loc[RID, 'dec_deg']
tp = F.t2p(0, ra, dec); pos = {int(s): (int(c), int(k), cp, rp) for s, c, k, cp, rp in zip(tp[3], tp[4], tp[5], tp[6], tp[7])}
rows = []
for sec in SECTORS:
    cam, ccd, cp, rp = pos[sec]
    L = F.listing(sec, cam, ccd); lo, hi = F.ftime(L[0]) - 1, F.ftime(L[-1]) + 1
    E = np.arange(np.ceil((lo - T0) / P), np.floor((hi - T0) / P) + 1)
    d = F.cutout(RID, sec, cam, ccd, cp, rp, [(T0 + P * e - 0.35, T0 + P * e + 0.35) for e in E])
    t, bc, fl = F.photometry(d); tsc = t - bc; tb = tsc + F.bary(tsc, ra, dec)
    steps = np.diff(tsc) * 86400; steps = steps[steps < 1.5 * np.median(steps)]
    cyc = np.round((tb - T0) / P); evs, ce = [], []
    for e in np.unique(cyc):
        m = (cyc == e) & (np.abs(tb - (T0 + P * e)) < 0.35)
        if m.sum() < 0.5 * 0.7 * 86400 / np.median(np.diff(tsc) * 86400):
            continue
        k = m & (np.abs(fl - np.median(fl[m])) < 0.3); evs.append((tb[k], fl[k])); ce.append(int(e))
    for _ in range(3):
        p, pe, rms = F.fit_events(evs)
        good = [i for i, (tt, _) in enumerate(evs) if np.sum((tt > p[2 + 4 * i] - 2 * p[0]) & (tt < p[2 + 4 * i])) >= 4
                and np.sum((tt < p[2 + 4 * i] + 2 * p[0]) & (tt > p[2 + 4 * i])) >= 4 and pe[2 + 4 * i] < 5 * np.median(pe[2::4])]
        if len(good) == len(evs):
            break
        evs = [evs[i] for i in good]; ce = [ce[i] for i in good]
    print(f'{RID} s{sec} cam {cam} ccd {ccd}: {len(d["t"])} frames; spacecraft-time step {np.median(steps):.5f} s '
          f'(spread {np.ptp(steps):.5f}); target minus header barycentric correction {np.median((tb - t) * 86400):+.1f} s; rms {rms:.4f}')
    for i, e in enumerate(ce):
        rows.append(dict(rid=RID, sector=sec, cycle=e, t_mid_btjd=round(p[2 + 4 * i], 6), err_s=round(pe[2 + 4 * i] * 86400, 1),
                         depth=round(p[5 + 4 * i], 4)))
out = pd.DataFrame(rows); out.to_csv('reviews/duet-findings/timing/r1003-ffi-times.csv', index=False)
print(out.to_string(index=False))
P_mean = 2.8788598   # triples/r1003-scatter-errors-output.txt, all deep product events
print('local period per sector minus the mean P, FFI times (error scaled by the scatter about the line when above 1):')
for sec in SECTORS:
    g = out[out.sector == sec]; E = g.cycle.values.astype(float); y = g.t_mid_btjd.values * 86400; w = 1 / g.err_s.values ** 2
    Bm = np.column_stack([np.ones_like(E), E - E.mean()]); C = np.linalg.inv(Bm.T @ (Bm * w[:, None])); c = C @ Bm.T @ (w * y)
    fs = max(1.0, np.sqrt(((y - Bm @ c) ** 2 * w).sum() / (len(E) - 2)))
    print(f'  s{sec}: {c[1] - P_mean * 86400:+6.1f} +- {np.sqrt(C[1, 1]) * fs:4.1f} s per cycle ({len(E)} eclipses, median depth {g.depth.median():.3f})')
