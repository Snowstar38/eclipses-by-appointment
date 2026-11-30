"""TIC 273812442 in 2026 (TESS sectors 99-101, full-frame images only): a forecast test of the conjunction-B dips.
The B dips of sectors 11, 37 and 38 lie on BTJD 1601.671 + n x 42.0457 d (yield/tic273812442-events-output.txt); this
script writes that forecast for every conjunction B and A (A at Gaia's offset, -11.068 d) inside sectors 99-101 before
reading any 2026 data, then measures each from SPOC FFI cutouts (timing/ffi_times.py: 15 x 15 pixels, 1.5-pixel
aperture, 200-s frames binned to 30 min), with the box search of yield/tic195525295_events.py (free centre within
1.5 d, duration 4-32 h, quadratic baseline over +-3 d), a fixed 11-h box at the forecast time, and the fixed box at
every whole day at least 3 d from both conjunctions and 1 d from a data gap as the null. Run from the repository root (network; tess-point);
prints to yield/tic273812442-2026-output.txt."""
import sys, numpy as np
sys.path.insert(0, 'reviews/duet-findings/timing'); sys.path.insert(0, 'reviews/duet-findings/yield')
import ffi_times as F, tic195525295_events as E
from tess_stars2px import tess_stars2px_function_entry as t2p

TIC, RA, DEC = 273812442, 189.040967781, -55.055455709
PB, TB, DA = 42.0457, 1601.671, -11.068
out = []


def say(x):
    out.append(x); print(x, flush=True)


r = t2p(TIC, RA, DEC); fov = {s: (c, cc, col, row) for s, c, cc, col, row in zip(r[3], r[4], r[5], r[6], r[7])}
plan = []
for s in (99, 100, 101):
    c, cc, col, row = fov[s]; ts = sorted(F.ftime(k) for k in F.listing(s, c, cc))
    for kind, T0 in (('B', TB), ('A', TB + DA)):
        for n in range(int((ts[0] - T0) / PB) - 1, int((ts[-1] - T0) / PB) + 2):
            tc = T0 + n * PB
            if ts[0] + 1 < tc < ts[-1] - 1: plan.append((s, kind, n, tc))
say('forecast (written before the 2026 frames are read): ' + '; '.join(f'{k} s{s} n {n} at BTJD {tc:.3f}' for s, k, n, tc in plan))
for s in (99, 100, 101):
    c, cc, col, row = fov[s]; ts = sorted(F.ftime(k) for k in F.listing(s, c, cc))
    d = F.cutout(f'TIC{TIC}', s, c, cc, col, row, [(ts[0] - 1, ts[-1] + 1)], H=7, ra=RA, dec=DEC)
    t, bc, f = F.photometry(d)
    t = t - bc + F.bary(t - bc, RA, DEC)
    # 30-min bins
    edges = np.arange(t.min(), t.max() + 1 / 48, 1 / 48); idx = np.digitize(t, edges)
    tb = np.array([t[idx == i].mean() for i in np.unique(idx) if np.sum(idx == i) >= 5])
    fb = np.array([np.median(f[idx == i]) for i in np.unique(idx) if np.sum(idx == i) >= 5])
    say(f's{s} (camera {c}-{cc}): {len(t)} frames, {len(tb)} bins, BTJD {t.min():.2f}-{t.max():.2f}, 30-min rms {np.std(np.diff(fb)) / np.sqrt(2) * 1e3:.2f} ppt')
    D = 11 / 24
    g = np.where(np.diff(tb) > 0.2)[0]; gaps = np.r_[tb[g], tb[g + 1]]  # days within 1 d of a data gap are left out of the null
    conj = [tc for ss, k, n, tc in plan if ss == s]
    null = []
    for td in np.arange(np.ceil(tb.min()) + 3, tb.max() - 3, 1.0):
        if conj and min(abs(td - x) for x in conj) < 3: continue
        if gaps.size and np.min(np.abs(gaps - td)) < 1: continue
        sel = np.abs(tb - td) < 3
        if np.sum(np.abs(tb[sel] - td) < D / 2) < 15: continue
        null.append(E.boxfit(tb[sel], fb[sel], td, D)[0] * 1e3)
    if null: say(f'   null (fixed 11-h box at {len(null)} whole days): median {np.median(null):+.2f}, 95th percentile {np.percentile(null, 95):+.2f}, max {np.max(null):+.2f} ppt')
    for ss, kind, n, tc in plan:
        if ss != s: continue
        sel = np.abs(tb - tc) < 3
        if np.sum(np.abs(tb[sel] - tc) < D / 2) < 15:
            say(f'   {kind} n {n} at {tc:.3f}: not covered (gap)'); continue
        fx = E.boxfit(tb[sel], fb[sel], tc, D)
        b = E.best(tb, fb, tc, Ds=np.arange(4 / 24, 32 / 24 + 1e-9, 1 / 24))
        txt = f'   {kind} n {n} at {tc:.3f}: fixed 11-h box {fx[0] * 1e3:+.2f} +- {fx[1] * 1e3:.2f} ppt'
        if b is not None: txt += f'; free fit {b[0] * 1e3:+.2f} +- {b[1] * 1e3:.2f} ppt, {b[6] * 24:.0f} h, centre {b[5] - tc:+.2f} d from the forecast'
        say(txt)
open('reviews/duet-findings/yield/tic273812442-2026-output.txt', 'w').write('\n'.join(out) + '\n')
