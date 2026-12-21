"""R423 and R371 primary times in TESS sector 111 (2026 November 26 to December 9), from the single calibrated full-frame images
on MAST's public bucket, with timing/ffi_times.py's method unchanged (tess-point position refined by a centroid,
1.5-px aperture, symmetric profile fitted per sector). Sector 111's frames arrive on the bucket a few days at a time
and carry no WCS yet; the times use what is listed when the script runs (the listing is cached in ~/.cache/eba-ffi,
so delete list-s111-* there to pick up later frames). Then the sealed forecasts of timing/etv_2026.py's models,
fitted to every time before sector 111, are compared with the new times.
Writes timing/ffi-times-s111.csv; print goes to timing/ffi-times-s111-output.txt. Run from the repository root."""
import sys, numpy as np, pandas as pd
sys.argv = sys.argv[:1]
sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_times as F
SEC = 111
rows = []
for rid in ('R423', 'R371'):
    ra, dec = F.acc.loc[rid, 'ra_deg'], F.acc.loc[rid, 'dec_deg']; P, T0 = F.ephem(rid)
    tp = F.t2p(0, ra, dec); pos = {int(s): (int(c), int(k), cp, rp) for s, c, k, cp, rp in zip(tp[3], tp[4], tp[5], tp[6], tp[7])}
    cam, ccd, cp, rp = pos[SEC]; L = F.listing(SEC, cam, ccd)
    lo, hi = F.ftime(L[0]), F.ftime(L[-1])
    E = np.arange(np.ceil((lo - 0.35 - T0) / P), np.floor((hi + 0.35 - T0) / P) + 1)
    d = F.cutout(rid, SEC, cam, ccd, cp, rp, [(T0 + P * e - 0.35, T0 + P * e + 0.35) for e in E])
    t, bc, fl = F.photometry(d); tsc = t - bc; tb = tsc + F.bary(tsc, ra, dec)
    cyc = np.round((tb - T0) / P); ev, ce = [], []
    for e in np.unique(cyc):
        m = (cyc == e) & (np.abs(tb - (T0 + P * e)) < 0.35)
        if m.sum() < 0.5 * 0.7 * 86400 / 200: continue
        k = m & (np.abs(fl - np.median(fl[m])) < 0.3); ev.append((tb[k], fl[k])); ce.append(int(e))
    p, pe, rms = F.fit_events(ev)
    print(f'{rid} s{SEC} cam {cam} ccd {ccd}: frames listed {len(L)} (BTJD {lo:.2f}-{hi:.2f}), read {len(d["t"])}; '
          f'shape d = {p[0]:.4f} d, G = {p[1]:.2f}; rms {rms:.4f}')
    for i, e in enumerate(ce):
        tt = ev[i][0]; t0 = p[2 + 4 * i]
        both = np.sum((tt > t0 - 2 * p[0]) & (tt < t0)) >= 4 and np.sum((tt < t0 + 2 * p[0]) & (tt > t0)) >= 4
        rows.append(dict(rid=rid, sector=SEC, cycle=e, t_mid_btjd=round(t0, 6), err_s=round(pe[2 + 4 * i] * 86400, 1),
                         depth=round(p[5 + 4 * i], 4), n_frames=int(np.sum(np.abs(tt - t0) < 0.35)), both_sides=both))
out = pd.DataFrame(rows); out.to_csv(F.OUT + 'ffi-times-s111.csv', index=False); print(out.to_string(index=False))
