"""R1678 on SPOC full-frame images: eclipse times for sector 25 (2020 May-June), which has no QLP times, with sector 19
(QLP-timed) as the check. Uses timing/ffi_times.py for the frame listing, cutouts, barycentric times and the profile
fit; the photometry here takes its background only from science columns, because in sector 25 R1678 sits about two
pixels from the CCD's first science column. Ephemeris: the linear fit to R1678's QLP times in
triples/orbital-timing-events.csv; primaries and secondaries (O-C of secondaries from phase 0.5) are both timed.
triples/r1678_dynamical.py then uses the sector-25 primaries as an out-of-sample test.
Needs numpy, scipy, pandas, astropy, tess-point. Run from the repository root (network; cutouts cached in ~/.cache/eba-ffi):
  python3 reviews/duet-findings/triples/r1678_ffi.py > reviews/duet-findings/triples/r1678-ffi-output.txt
Writes triples/r1678-ffi-times.csv."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_times as F
from tess_stars2px import tess_stars2px_function_entry as t2p

RID, RA, DEC = 'R1678', 43.7109167, 68.2595556
ev = pd.read_csv('reviews/duet-findings/triples/orbital-timing-events.csv'); ev = ev[ev.review_id == RID]
pr = ev[ev.kind == 'pri']; P, T0 = np.polyfit(pr.cycle, pr.btjd, 1)
SEC_OFF = 0.5 * P


def phot(d, R=1.5, x0=None):
    t, bc, im = d['t'], d['bc'], d['im']; o = np.argsort(t); t, bc, im = t[o], bc[o], im[o]
    yy, xx = np.mgrid[:im.shape[1], :im.shape[2]]; med = np.nanmedian(im, 0); x, y = float(d['x']), float(d['y'])
    sci = xx >= x0 if x0 is not None else np.ones_like(xx, bool)
    for _ in range(3):
        w = np.clip(med - np.median(med[sci]), 0, None) * (np.hypot(xx - x, yy - y) < 2.5) * sci
        x, y = (w * xx).sum() / w.sum(), (w * yy).sum() / w.sum()
    r = np.hypot(xx - x, yy - y)
    fl = (im[:, (r <= R) & sci] - np.median(im[:, (r > 5) & sci], axis=1)[:, None]).sum(1); ok = np.isfinite(fl)
    return t[ok], bc[ok], fl[ok] / np.median(fl[ok]), x, y


tp = t2p(0, RA, DEC); pos = {int(s): (int(c), int(k), cp, rp) for s, c, k, cp, rp in zip(tp[3], tp[4], tp[5], tp[6], tp[7])}
rows = []
print(f"R1678 QLP ephemeris: P {P:.6f} d, T0 {T0:.5f} BTJD")
for sec in (19, 25):
    cam, ccd, cp, rp = pos[sec]
    L = F.listing(sec, cam, ccd); lo, hi = F.ftime(L[0]) - 1, F.ftime(L[-1]) + 1
    for kind, off in (('pri', 0.0), ('sec', SEC_OFF)):
        E = np.arange(np.ceil((lo - T0 - off) / P), np.floor((hi - T0 - off) / P) + 1)
        wins = [(T0 + off + P * e - 0.5, T0 + off + P * e + 0.5) for e in E]
        d = F.cutout(RID, sec, cam, ccd, cp, rp, wins, H=7, ra=RA, dec=DEC, tag=f'-{kind}')
        # first science column (0-based 44) in cutout coordinates: the cutout starts at column max(round(x) - 7, 0)
        x0 = 44 - max(int(round(cp - 1)) - 7, 0)
        t, bc, fl, x, y = phot(d, x0=x0 if x0 > 0 else None)
        tsc = t - bc; tb = tsc + F.bary(tsc, RA, DEC)
        cyc = np.round((tb - T0 - off) / P); evs, ce = [], []
        for e in np.unique(cyc):
            m = (cyc == e) & (np.abs(tb - (T0 + off + P * e)) < 0.5)
            if m.sum() < 15: continue
            k = m & (np.abs(fl - np.median(fl[m])) < 0.3); evs.append((tb[k], fl[k])); ce.append(int(e))
        if not evs:
            print(f"  s{sec} {kind}: no event windows with data"); continue
        p, pe, rms = F.fit_events(evs)
        print(f"  s{sec} cam {cam} ccd {ccd} {kind}: {len(d['t'])} frames, centroid ({x:.1f}, {y:.1f}) in the cutout; shape d {p[0]:.4f} d, G {p[1]:.2f}; rms {rms:.4f}")
        for i, e in enumerate(ce):
            tt = evs[i][0]; t0 = p[2 + 4 * i]
            both = np.sum((tt > t0 - 2 * p[0]) & (tt < t0)) >= 3 and np.sum((tt < t0 + 2 * p[0]) & (tt > t0)) >= 3
            oc = (t0 - (T0 + off + P * e)) * 1440
            rows.append(dict(sector=sec, kind=kind, cycle=e, btjd=round(t0, 6), err_min=round(pe[2 + 4 * i] * 1440, 2), depth=round(p[5 + 4 * i], 4),
                             both_sides=both, oc_min=round(oc, 2)))
out = pd.DataFrame(rows); print(out.to_string(index=False))
out.to_csv('reviews/duet-findings/triples/r1678-ffi-times.csv', index=False)
q = ev[ev.sector == 19].copy(); q['cycle'] = q.cycle.astype(int)
v = out[out.sector == 19].merge(q[['kind', 'cycle', 'btjd', 'err_min']], on=['kind', 'cycle'], suffixes=('', '_qlp'))
dd = (v.btjd - v.btjd_qlp) * 1440
print("check s19, FFI minus QLP (min): " + ', '.join(f"{x:+.1f}" for x in dd) + f"; mean {dd.mean():+.2f}")
