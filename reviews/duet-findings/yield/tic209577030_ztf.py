"""TIC 209577030 in ZTF DR23: is the G = 14 star 18.9" away the eclipser, and how much neighbour light falls near the
target? ZTF has no catalogue light curve for the target itself (G 11.3, saturated): every object within 8" has at
most 36 good epochs and none sits at the star. Every ZTF object within 25" (catflags 0, ztf/ztf_lc.py) is folded on
the eclipse ephemeris T0 = BTJD 1702.8340 + 37.18931 E (occultation B at phase 0, transit A at phase 0.5): mean
magnitude within 21 h of each conjunction (the flat bottom; T14 52 h) minus the median more than 3 d from both,
with 400 random phases as the null. Neighbour light: each object's median magnitude in one ZTF field per band (g
field 591, ccd-quadrant objects 5911064..., r 5912064...), summed within 16", 20" and 25" against the target's g and
r from Gaia DR3 G and BP-RP (the DR3 G-to-SDSS polynomials of Riello et al. 2021).
Run from the repository root: python3 reviews/duet-findings/yield/tic209577030_ztf.py
Needs numpy, pandas, pyarrow, fsspec, aiohttp, astropy-healpix (network). Writes tic209577030-ztf-output.txt."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'ztf'))
import ztf_lc as Z
RA, DEC, G, BPRP = 297.645563, 17.819611, 11.3114, 1.31
P, T0, HALF = 37.18931, 1702.8340, 21 / 24
OUT = []
def P_(s=''): print(s, flush=True); OUT.append(s)


def fold(t, m):
    dB = np.abs(((t - T0) / P + 0.5) % 1 - 0.5) * P; dA = np.abs(((t - T0) / P) % 1 - 0.5) * P
    out = (dB > 3) & (dA > 3); base = np.median(m[out]); sd = 1.4826 * np.median(np.abs(m[out] - base))
    res = {k: (np.mean(m[d < HALF]) - base, sd / np.sqrt((d < HALF).sum()), int((d < HALF).sum())) if (d < HALF).sum() else None
           for k, d in (('B', dB), ('A', dA))}
    rng = np.random.default_rng(1); nul = []
    for c in rng.uniform(0, P, 400):
        k = np.abs(((t - T0 - c) / P + 0.5) % 1 - 0.5) * P < HALF
        if k.sum() >= 3: nul.append(np.mean(m[k]) - base)
    return res, np.std(nul), sd


def main():
    rows = Z.lightcurves(RA, DEC, 25.0)
    X = BPRP; gT = G - (0.13518 - 0.46245 * X - 0.25171 * X ** 2 + 0.021349 * X ** 3)
    rT = G - (-0.12879 + 0.24662 * X - 0.027464 * X ** 2 - 0.049465 * X ** 3)
    P_(f'TIC 209577030: {len(rows)} ZTF objects within 25"; target g {gT:.2f}, r {rT:.2f} (from Gaia)')
    near = [r for r in rows if r['sep'] < 8]
    P_(f'within 8": {len(near)} objects, good epochs {sorted(len(r["t"]) for r in near)}, '
       f'median mags {sorted(round(float(np.median(r["mag"])), 2) for r in near if len(r["mag"]))}: no light curve of the target')
    P_('\nObjects brighter than 16 mag, folded (dmag = in-window mean minus baseline; + is fainter):')
    for r in sorted(rows, key=lambda r: r['sep']):
        if len(r['t']) < 20 or np.median(r['mag']) > 16: continue
        res, nsd, sd = fold(r['t'], r['mag'])
        s = '; '.join(f'{k} {v[0] * 1e3:+.1f} +- {v[1] * 1e3:.1f} mmag (n {v[2]})' if v else f'{k} no epochs' for k, v in res.items())
        P_(f'  {r["objectid"]} {r["filter"]} {r["sep"]:.1f}" mag {np.median(r["mag"]):.2f}, {len(r["t"])} epochs, rms {sd * 1e3:.1f} mmag: '
           f'{s}; null sd {nsd * 1e3:.1f} mmag')
    P_('\nNeighbour light relative to the target (one field per band):')
    for band, field, mT in (('g', '5911064', gT), ('r', '5912064', rT)):
        src = [(r['sep'], float(np.median(r['mag']))) for r in rows if str(r['objectid']).startswith(field) and len(r['t']) >= 20]
        for R in (16, 20, 25):
            f = sum(10 ** (-0.4 * (m - mT)) for s, m in src if s <= R)
            P_(f'  {band} within {R}": {sum(1 for s, m in src if s <= R)} objects, flux {f:.3f} of the target')
    open(os.path.join(HERE, 'tic209577030-ztf-output.txt'), 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
