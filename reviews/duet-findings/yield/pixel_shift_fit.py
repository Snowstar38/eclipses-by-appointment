"""Per-sector source test for eclipses on SPOC full-frame pixels: the out-of-dip image is shifted (cubic spline, 0.05-px grid over
+-2.5 px) and scaled onto the dip's depth map (longbox_pixel_check.py's per-pixel box fit) over the 7 x 7 core around the target's
peak. The source of the dip sits at the best shift from the image's light; a star one or two pixels away needs a shift that large.
Sectors are kept apart, since their pixel grids lie at different angles on the sky. Also listed: the brightest other peak within 4 px.
Errors: chi2 + chi2/dof along each axis (at least half the grid step).
Run from the repository root (network; numpy, pandas, scipy, astropy, tess-point):
python3 reviews/duet-findings/yield/pixel_shift_fit.py [tic:kind:s1,s2[:t0/dur;t0/dur]] ...
(no arguments: the three stars in JOBS, written to pixel-shift-fit-output.txt; with arguments, pixel-shift-fit-<tics>-output.txt)"""
import sys, importlib.util, numpy as np, pandas as pd
from scipy.ndimage import shift as nshift
HERE = 'reviews/duet-findings/yield/'
ARGS = sys.argv[1:]
spec = importlib.util.spec_from_file_location('pc', HERE + 'longbox_pixel_check.py'); pc = importlib.util.module_from_spec(spec)
sys.argv = sys.argv[:1]; spec.loader.exec_module(pc); F = pc.F
g = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv')
JOBS = {236899970: ('B', [18, 56, 84]), 231922372: ('A', [7, 34, 87]), 143328896: ('A', [7, 61, 62])}
if ARGS:   # tic:kind:sector,sector[:t0/dur_d;t0/dur_d...] ...  (t0, dur from giant-long-box-events.csv unless given)
    JOBS = {}; GIVEN = {}
    for a in ARGS:
        f = a.split(':'); JOBS[int(f[0])] = (f[1], [int(x) for x in f[2].split(',')])
        if len(f) > 3: GIVEN[int(f[0])] = [tuple(float(v) for v in x.split('/')) for x in f[3].split(';')]
TAG = '' if not ARGS else '-' + '-'.join(sorted(set(''.join(a.split(':')[:2]) for a in ARGS)))
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)
ev = pd.read_csv(HERE + 'giant-long-box-events.csv').drop_duplicates()
yy, xx = np.mgrid[:21, :21]; grid = np.arange(-2.5, 2.501, 0.05)
for tic, (kind, secs) in JOBS.items():
    r0 = g[g.tic == tic].iloc[0]; ra, dec = r0.ra, r0.dec
    tp = F.t2p(0, ra, dec); pos = {int(s): (int(c), int(k), cp, rp) for s, c, k, cp, rp in zip(tp[3], tp[4], tp[5], tp[6], tp[7])}
    todo = ([(s_, t_, d_) for s_, (t_, d_) in zip(secs, GIVEN[tic])] if ARGS and tic in GIVEN else
            [(int(r.sector), float(r.t), float(r.dur)) for _, r in ev[(ev.tic == tic) & (ev.kind == kind) & ev.sector.isin(secs)].sort_values('sector').iterrows()])
    for sec, t0, D in todo:
        cam, ccd, cp, rp = pos[sec]
        d = F.cutout(f'TIC{tic}', sec, cam, ccd, cp, rp, [(t0 - D / 2 - 2.5, t0 + D / 2 + 2.5)], H=10, ra=ra, dec=dec, tag=f'-lb{t0:.0f}')
        dm, de, oot, nin, nall = pc.depth_map(d, t0, D); x0, y0 = float(d['x']), float(d['y'])
        if dm.shape != (21, 21): P_(f'{tic} {kind} s{sec}: edge cutout'); continue
        ty, tx = np.unravel_index(np.argmax(np.where(np.hypot(xx - x0, yy - y0) <= 1.5, oot, -np.inf)), oot.shape)
        ring = (np.hypot(xx - tx, yy - ty) >= 2) & (np.hypot(xx - tx, yy - ty) <= 4)
        ny, nx = np.unravel_index(np.argmax(np.where(ring, oot, -np.inf)), oot.shape)
        c7 = (np.abs(xx - tx) <= 3) & (np.abs(yy - ty) <= 3); w7 = 1 / de[c7] ** 2; b7 = dm[c7]
        def fit(dx, dy):
            a = nshift(oot, (dy, dx), order=3, mode='nearest')[c7]; s_ = (w7 * a * b7).sum() / (w7 * a * a).sum()
            return (w7 * (b7 - s_ * a) ** 2).sum(), s_
        G = np.array([[fit(gx, gy)[0] for gx in grid] for gy in grid])
        iy, ix = np.unravel_index(np.argmin(G), G.shape); c2 = G[iy, ix]; red = c2 / (c7.sum() - 3); s_ = fit(grid[ix], grid[iy])[1]
        def half(v): ok = v <= c2 + red; return max((grid[ok].max() - grid[ok].min()) / 2, 0.025)
        P_(f'{tic} {kind} s{sec} t0 {t0:.3f}: shift dx {grid[ix]*21:+.1f} +- {half(G[iy])*21:.1f}", dy {grid[iy]*21:+.1f} +- {half(G[:, ix])*21:.1f}" '
           f'(|r| {np.hypot(grid[ix], grid[iy])*21:.1f}"), scale {s_*1e3:.2f} ppt, chi2/px {red:.1f}; brightest other peak within 4 px: '
           f'{np.hypot(nx-tx, ny-ty)*21:.0f}" at {oot[ny, nx]/oot[ty, tx]:.2f} of the target pixel')
open(HERE + f'pixel-shift-fit{TAG}-output.txt', 'w').write('\n'.join(OUT) + '\n')
