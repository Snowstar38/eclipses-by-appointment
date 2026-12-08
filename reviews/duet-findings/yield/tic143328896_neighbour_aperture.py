"""TIC 143328896's transit at Gaia's conjunction A, on SPOC full-frame pixels, measured in a 3 x 3 aperture on the target and in a
3 x 3 aperture on the brightest neighbour of the out-of-dip image (2-4 px away; the 51" star), each in units of its own out-of-dip
flux. Dilution only lowers a fractional depth, so the true source shows the larger one. Also fitted: the depth map over the 9 x 9 core as
s_t x (out-of-dip image on the target's side) + s_n x (out-of-dip image on the neighbour's side), the sides split by the nearer peak.
Then the out-of-dip image itself is shifted (cubic spline, 0.05-px grid over +-2.5 px) and scaled onto the depth map over the 7 x 7
core around the target's peak: a source 2 px away (the 42-51" star) needs a 2-px shift, the target none. Errors from chi2 + chi2/dof along each axis.
Same dips, windows and per-pixel fit as longbox_pixel_check.py (sectors 7, 61, 62 at A), and the quadrature control boxes ('Actl')
of sectors 7 and 61 as a null. Sectors are kept apart (their orientations differ, so pixel maps do not stack on the sky).
Run from the repository root (network; numpy, pandas, astropy, tess-point):
python3 reviews/duet-findings/yield/tic143328896_neighbour_aperture.py  (writes tic143328896-neighbour-aperture-output.txt)"""
import sys, importlib.util, numpy as np, pandas as pd
from scipy.ndimage import shift as nshift
HERE = 'reviews/duet-findings/yield/'
spec = importlib.util.spec_from_file_location('pc', HERE + 'longbox_pixel_check.py'); pc = importlib.util.module_from_spec(spec)
sys.argv = sys.argv[:1]; spec.loader.exec_module(pc)
F = pc.F
TIC, RA, DEC = 143328896, 117.698066, -46.752688
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

ev = pd.read_csv(HERE + 'giant-long-box-events.csv').drop_duplicates()
ev = ev[(ev.tic == TIC) & ((ev.kind == 'A') & ev.sector.isin([7, 61, 62]) | (ev.kind == 'Actl') & ev.sector.isin([7, 61]))]
tp = F.t2p(0, RA, DEC)
pos = {int(s): (int(c), int(k), cp, rp) for s, c, k, cp, rp in zip(tp[3], tp[4], tp[5], tp[6], tp[7])}
yy, xx = np.mgrid[:21, :21]
for _, r in ev.sort_values(['kind', 'sector']).iterrows():
    sec, t0, D = int(r.sector), float(r.t), float(r.dur)
    cam, ccd, cp, rp = pos[sec]
    d = F.cutout(f'TIC{TIC}', sec, cam, ccd, cp, rp, [(t0 - D / 2 - 2.5, t0 + D / 2 + 2.5)], H=10, ra=RA, dec=DEC, tag=f'-lb{t0:.0f}')
    dm, de, oot, nin, nall = pc.depth_map(d, t0, D)
    if dm.shape != (21, 21): P_(f'{r.kind} s{sec}: edge cutout {dm.shape}'); continue
    x0, y0 = float(d['x']), float(d['y'])
    # target peak: brightest pixel within 1 px of the catalogue position
    m1 = np.hypot(xx - x0, yy - y0) <= 1.5; ty, tx = np.unravel_index(np.argmax(np.where(m1, oot, -np.inf)), oot.shape)
    ring = (np.hypot(xx - tx, yy - ty) >= 2) & (np.hypot(xx - tx, yy - ty) <= 4)
    ny, nx = np.unravel_index(np.argmax(np.where(ring, oot, -np.inf)), oot.shape)
    def ap(cx, cy): return (np.abs(xx - cx) <= 1) & (np.abs(yy - cy) <= 1)
    def frac(m): return dm[m].sum() / oot[m].sum() * 1e3, np.sqrt((de[m] ** 2).sum()) / oot[m].sum() * 1e3
    at, an = ap(tx, ty), ap(nx, ny)
    dt_, et_ = frac(at); dn_, en_ = frac(an)
    core = (np.abs(xx - tx) <= 4) & (np.abs(yy - ty) <= 4)
    side_n = core & (np.hypot(xx - nx, yy - ny) < np.hypot(xx - tx, yy - ty)); side_t = core & ~side_n
    A = np.vstack([(oot * side_t)[core], (oot * side_n)[core]]).T; w = 1 / de[core]
    c, *_ = np.linalg.lstsq(A * w[:, None], dm[core] * w, rcond=None)
    cov = np.linalg.inv((A * w[:, None]).T @ (A * w[:, None])); chi = (((dm[core] - A @ c) * w) ** 2).sum() / core.sum()
    sep = np.hypot(nx - tx, ny - ty) * 21; rel = oot[ny, nx] / oot[ty, tx]
    P_(f'{r.kind} s{sec} t0 {t0:.3f} (D {D*24:.0f} h): {nall} frames, {nin} in the box; neighbour peak {sep:.0f}" away at '
       f'{rel:.2f} of the target pixel; target 3x3 {dt_:.2f} +- {et_:.2f} ppt, neighbour 3x3 {dn_:.2f} +- {en_:.2f} ppt '
       f'(ratio {dn_/dt_ if abs(dt_) > 2*et_ else float("nan"):.2f}); two-side fit: target side {c[0]*1e3:.2f} +- {np.sqrt(cov[0,0])*1e3:.2f}, '
       f'neighbour side {c[1]*1e3:.2f} +- {np.sqrt(cov[1,1])*1e3:.2f} ppt (chi2/px {chi:.1f})')
    c7 = (np.abs(xx - tx) <= 3) & (np.abs(yy - ty) <= 3); w7 = 1 / de[c7] ** 2; b7 = dm[c7]
    def fit(dx, dy):
        a = nshift(oot, (dy, dx), order=3, mode='nearest')[c7]; s_ = (w7 * a * b7).sum() / (w7 * a * a).sum()
        return (w7 * (b7 - s_ * a) ** 2).sum(), s_
    g = np.arange(-2.5, 2.501, 0.05); G = np.array([[fit(gx, gy)[0] for gx in g] for gy in g])
    iy, ix = np.unravel_index(np.argmin(G), G.shape); c2 = G[iy, ix]; red = c2 / (c7.sum() - 3); s_ = fit(g[ix], g[iy])[1]
    def half(v): ok = v <= c2 + red; return max((g[ok].max() - g[ok].min()) / 2, 0.025)
    P_(f'    shifted image: dx {g[ix]*21:+.1f} +- {half(G[iy])*21:.1f}", dy {g[iy]*21:+.1f} +- {half(G[:, ix])*21:.1f}" '
       f'(|r| {np.hypot(g[ix], g[iy])*21:.1f}"; the neighbour peak is at {(nx-tx)*21:+.0f}", {(ny-ty)*21:+.0f}"), scale {s_*1e3:.2f} ppt, chi2/px {red:.1f}')
open(HERE + 'tic143328896-neighbour-aperture-output.txt', 'w').write('\n'.join(OUT) + '\n')
