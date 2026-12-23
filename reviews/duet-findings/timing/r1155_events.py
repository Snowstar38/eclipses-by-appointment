"""R1155 (TIC 412945441, 15.743 d, T 10.5): per-eclipse times from TESS's full-frame cubes, for its three-body fit.
R1155's Gaia DR4 Orbital solution (P 218.15 d, e 0.264, i 90.9 deg, significance 37.6) is an outer orbit only 13.9 times
the eclipse period, and the earlier sweeps timed one sector (65). tess-point puts the star in sectors 65 (2023) and 99-102
(2026) through sector 111. Each sector: cube_retime.cube_lc (3x3 aperture at the cube WCS position, background from the
faintest third of an 11x11 cutout, quality-0 frames, times moved from the CCD's reference pixel to the star); each eclipse
window (+-0.45 d about the dip's lowest point in a 1-h running median, searched within +-0.4 d of the tabled
ephemeris, because the eclipses run hours off any one ephemeris) divided by a line through its out-of-eclipse part (|dt| > 0.17 d); one trapezoid per eclipse kind and
camera fitted to the folded windows of that camera (the aperture dilutes differently per camera), then each eclipse's
centre fitted with that shape held; formal error = residual rms / sqrt(J^T J). Events with fewer than 15 points in
|dt| < 0.12 d or a side with fewer than 10 out-of-eclipse points are dropped.
Run from the repository root (network; ~3 min):  python3 reviews/duet-findings/timing/r1155_events.py > reviews/duet-findings/timing/r1155-events-output.txt
Writes reviews/duet-findings/timing/r1155-events.csv (name, kind, sector, cycle, btjd, err_min, camera, depth)."""
import os, sys, csv
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, '..', 'ffi-pixels'), os.path.join(HERE, '..', 'novelty'),
          os.path.join(HERE, '..', '..', '2026-12-19-dr4-fold-review', 'scripts')):
    sys.path.insert(0, p)
argv = sys.argv; sys.argv = [argv[0]]
import cube_retime as CR  # noqa: E402
sys.argv = argv
from additions_dec20_secondaries import trap  # noqa: E402
RA, DEC = 204.558574, -56.118821
P, T0, PH2 = 15.743439, 3079.10, 0.503   # tabled period; primary (deeper) epoch and secondary phase from sector 65
SECTORS = [65, 99, 100, 101, 102]
HW, OUT = 0.45, 0.17


def windows(t, f, s, cam):
    ws = []
    for n in range(int(np.floor((t.min() - T0)/P)) - 1, int(np.ceil((t.max() - T0)/P)) + 2):
        for kind, ph in (('pri', 0.0), ('sec', PH2)):
            c = T0 + (n + ph)*P; m = np.abs(t - c) < 0.4
            if m.sum() < 30: continue
            # the eclipses sit hours off any one ephemeris here, so each window is centred on the dip itself: the lowest
            # point of a 1-h running median within +-0.4 d of the tabled ephemeris
            tt, ff = t[m], f[m]; sm = np.array([np.median(ff[np.abs(tt - x) < 1/48]) for x in tt])
            c = tt[np.argmin(sm)]; m = np.abs(t - c) < HW
            if m.sum() < 30: continue
            x, y = t[m] - c, f[m]; o = np.abs(x) > OUT
            if (x[o] < 0).sum() < 10 or (x[o] > 0).sum() < 10 or (np.abs(x) < 0.12).sum() < 15: continue
            k = np.polyfit(x[o], y[o], 1); ws.append(dict(kind=kind, cycle=n, c=c, x=x, y=y/np.polyval(k, x), sector=s, cam=cam))
    return ws


def main():
    ws = []
    for s in SECTORS:
        r = CR.cube_lc(s, RA, DEC)
        if r is None: print(f'sector {s}: star not on a cube'); continue
        t, f, cam, ccd = r; print(f'sector {s}: camera {cam} CCD {ccd}, {len(t)} frames, BTJD {t.min():.2f}-{t.max():.2f}')
        ws += windows(t, f, s, cam)
    rows = []
    for kind in ('pri', 'sec'):
        for cam in sorted({w['cam'] for w in ws}):
            g = [w for w in ws if w['kind'] == kind and w['cam'] == cam]
            if not g: continue
            # first pass: shape on the windows as predicted; then re-centre each and refit the shape on the re-centred set
            sh = least_squares(lambda p: trap(np.concatenate([w['x'] for w in g]), *p) - np.concatenate([w['y'] for w in g]),
                               [0.0, 0.15, 0.2, 0.06]).x
            for it in range(2):
                cen = []
                for w in g:
                    fr = lambda p: trap(w['x'], p[0], *sh[1:]) - w['y']
                    b = min((least_squares(fr, [d0]) for d0 in np.linspace(-0.08, 0.08, 9)), key=lambda q: q.cost); cen.append(b)
                xs = np.concatenate([w['x'] - b.x[0] for w, b in zip(g, cen)]); ys = np.concatenate([w['y'] for w in g])
                sh = least_squares(lambda p: trap(xs, *p) - ys, sh).x; sh[0] = 0.0
            print(f'  {kind} camera {cam}: {len(g)} eclipses, trapezoid depth {sh[1]*1e3:.1f} ppt, T14 {sh[2]*24:.2f} h, ingress {sh[3]*24:.2f} h')
            for w, b in zip(g, cen):
                jj = float((b.jac.T @ b.jac)[0, 0]); err = np.std(b.fun)/np.sqrt(jj)*1440 if jj > 0 else np.inf
                rows.append(dict(kind=kind, sector=w['sector'], cycle=w['cycle'], btjd=w['c'] + b.x[0], err_min=err, camera=cam,
                                 depth=sh[1]))
    rows.sort(key=lambda r: r['btjd'])
    for r in rows:
        oc = (r['btjd'] - (T0 + (r['cycle'] + (PH2 if r['kind'] == 'sec' else 0))*P))*1440
        print(f"  {r['kind']} s{r['sector']} n{r['cycle']:4d} camera {r['camera']} BTJD {r['btjd']:.5f} +- {r['err_min']:.2f} min, O-C {oc:+8.1f} min (tabled P)")
    with open(os.path.join(HERE, 'r1155-events.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['name', 'kind', 'sector', 'cycle', 'btjd', 'err_min', 'camera', 'depth'])
        for r in rows: w.writerow(['R1155', r['kind'], r['sector'], r['cycle'], f"{r['btjd']:.6f}", f"{r['err_min']:.2f}", r['camera'], f"{r['depth']:.4f}"])


if __name__ == '__main__':
    main()
