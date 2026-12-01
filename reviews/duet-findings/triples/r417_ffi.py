"""R417 (TIC 131731452) on SPOC full-frame images, sectors 89, 90 (overlap with QLP, to calibrate the aperture's
dilution) and 99, 110 (2025-26, no QLP light curve on the bucket). 15 x 15 cutouts read by byte range from the FFI
cubes (`novelty/tess_cube.py`), aperture photometry as in `novelty/toi2008_ffi.py`, then the same per-sector
trapezoid stacks as `r417_fading.py` (ingress fraction fixed). Depths in a fixed aperture carry that aperture's
dilution, so they are scaled by the s89-90 FFI/QLP depth ratio; durations need no scaling.
Run from the repository root (network on first run; numpy, scipy, astropy, tess-point).
"""
import sys, numpy as np
sys.path.insert(0, 'reviews/duet-findings/novelty'); sys.path.insert(0, 'reviews/duet-findings/triples')
import tess_cube as C
from toi2008_ffi import phot
import r417_fading as R

RA, DEC = 147.781593, -49.199303
SECT = (89, 90, 99, 110)
EPH = {'A': (1554.93187, 13.033725), 'B': (1548.61485, 13.0333221)}
F12 = {'A': 0.41, 'B': 0.39}
QLP = {('A', 89): 0.2222, ('A', 90): 0.2252, ('B', 89): 0.1523, ('B', 90): 0.1538}   # r417-fading-output.txt


def positions():
    from tess_stars2px import tess_stars2px_function_entry as t2p
    r = t2p(1, RA, DEC)
    return [(int(s), int(c), int(d), float(x), float(y)) for s, c, d, x, y in zip(r[3], r[4], r[5], r[6], r[7]) if s in SECT]


if __name__ == '__main__':
    out = {}
    for s, cam, ccd, col, row in positions():
        d = C.cached_cutout(s, cam, ccd, int(round(row)) - 8, int(round(col)) - 8, 15, 'tic131731452')
        t, y, nap, pk = phot(d)
        print(f's{s} camera {cam} CCD {ccd}: {len(t)} cadences {t.min():.2f}-{t.max():.2f}, aperture {nap} px, peak {pk}')
        cad = np.median(np.diff(t))
        for k, (T0, P) in EPH.items():
            evs = R.events(t, y + 1, P, T0)
            if not evs:
                print(f'   {k}: no complete event'); continue
            x, e, rms = R.fit_stack(evs, cad, F12[k])
            one = [R.fit_stack([v], cad, F12[k])[0] for v in evs]
            eD, eT = e[0], e[1]
            if len(one) > 1:
                eD = max(eD, np.std([o[0] for o in one], ddof=1) / np.sqrt(len(one))); eT = max(eT, np.std([o[1] for o in one], ddof=1) / np.sqrt(len(one)))
            out[(k, s)] = (x[0], eD, x[1] * 24, eT * 24, np.mean([v[1] for v in evs]), len(evs), x[2] * 1440)
            print(f'   {k}: n={len(evs)} at BTJD {", ".join(f"{v[1]:.2f}" for v in evs)}; depth {100*x[0]:.2f} +- {100*eD:.2f} % (aperture), '
                  f'T14 {24*x[1]:.3f} +- {24*eT:.3f} h, centre {x[2]*1440:+.1f} min from ephemeris, rms {rms*1e3:.1f} ppt')
    print()
    for k in EPH:
        cal = [QLP[(k, s)] / out[(k, s)][0] for s in (89, 90) if (k, s) in out]
        if not cal: continue
        c = np.mean(cal)
        print(f'{k}: QLP/aperture depth ratio in s89-90 {", ".join(f"{x:.3f}" for x in cal)} (mean {c:.3f})')
        for s in SECT:
            if (k, s) in out:
                D, eD, T, eT, tm, n, dc = out[(k, s)]
                print(f'   s{s} BTJD {tm:7.1f}: depth on the QLP scale {100*D*c:.2f} +- {100*eD*c:.2f} %, T14 {T:.3f} +- {eT:.3f} h')
