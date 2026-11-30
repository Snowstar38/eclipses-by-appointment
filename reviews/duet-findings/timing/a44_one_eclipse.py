"""A44 (TIC 355477435) shows one eclipse per orbit. The secondary that apsidal_measure.py reports at phase 0.3225
(S/N 29) comes from one stretch of TESS-SPOC sector 68 PDCSAP flux recovering just after a data gap; the
same cadences in QLP, and every other sector, show nothing there. With Gaia's SB2 orbit (e = 0.546, omega = 289 deg,
a = 41.6 Rsun, radii 1.64 and 1.02 Rsun from timing/apsidal-forecast.csv) the eclipse seen is the conjunction at
periastron (separation 19.3 Rsun, the larger star in front), grazing at b ~ 0.84; the other conjunction is at
60.4 Rsun with b ~ 2.6 and cannot eclipse. If instead the eclipse seen were at apastron, the periastron one would be
near-central (b ~ 0.3) at phase 0.631, where the light curves are flat. So A44 has no eclipse interval to time and
no apsidal test from TESS. Uses ruwe_all_sectors.py's loader and flattening. Needs numpy, pandas, astropy.
Run from the repository root; prints to timing/a44-one-eclipse-output.txt."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R

TIC, P = 355477435, 21.1060199
OUT = 'reviews/duet-findings/timing/a44-one-eclipse-output.txt'
E, W, A, R1, R2 = 0.546, 289.0, 41.6, 1.64, 1.02


def frac_time(nu, e):
    Ea = 2 * np.arctan(np.sqrt((1 - e) / (1 + e)) * np.tan(nu / 2))
    return (Ea - e * np.sin(Ea)) / (2 * np.pi)


def main():
    L = []
    ev, eph = R.run('A44', TIC, 21.10603, sec_min=30, durs=(0.04, 0.06, 0.1, 0.15, 0.22, 0.3))
    t0, D = eph['t0'], eph['D']
    L.append(f"ephemeris: P {eph['P']:.7f} d, t0 {t0 + np.ceil((1325 - t0) / eph['P']) * eph['P']:.4f} BTJD, "
             f"box {D:.2f} d; deepest secondary box at phase {eph['sec_phase']:.4f}, S/N {eph['sec_snr']:.1f}")
    # orbit geometry
    w = np.radians(W); nuA, nuB = np.pi / 2 - w, 3 * np.pi / 2 - w
    geo = {}
    for lab, nu in (('A', nuA), ('B', nuB)):
        r = A * (1 - E ** 2) / (1 + E * np.cos(nu)); vt = 2 * np.pi * A / P * (1 + E * np.cos(nu)) / np.sqrt(1 - E ** 2)
        geo[lab] = (r, vt, 2 * (R1 + R2) / vt)
    phB = (frac_time(nuB, E) - frac_time(nuA, E)) % 1
    # measured duration of the eclipse seen: first-to-last contact from the s28 10-min light curve
    k28 = [k for k in R.keys(TIC) if R.sector(k) == 28 and R.product(k) == 'tess-spoc'][0]
    t, fl = R.load(k28); y = R.flatten(t, fl, eph['P'], t0, 2.2 * D)
    tc = t0 + np.round((2064.2 - t0) / eph['P']) * eph['P']
    m = np.abs(t - tc) < 0.3; inn = m & (y < -3 * 1.4826 * np.median(np.abs(y[~m])))
    T14 = t[inn].max() - t[inn].min() + np.median(np.diff(t))
    L.append(f"eclipse seen (s28): depth {-y[m].min() * 1e3:.0f} ppt, first-to-last contact about {T14:.2f} d")
    for lab, (r, vt, Tc) in geo.items():
        L.append(f"conjunction {lab}: separation {r:.1f} Rsun, transverse speed {vt:.2f} Rsun/d, central duration {Tc:.3f} d")
    for seen, other in (('B', 'A'), ('A', 'B')):
        r, vt, Tc = geo[seen]; b = np.sqrt(max(0.0, 1 - (T14 / Tc) ** 2)); bo = b * geo[other][0] / r
        L.append(f"if the eclipse seen is conjunction {seen}: b = {b:.2f} there, b = {bo:.2f} at the other "
                 f"({'no eclipse' if bo > 1 else 'eclipse expected'})")
    L.append(f"the other conjunction falls at phase {phB:.4f} after conjunction A, or {1 - phB:.4f} after B")
    L.append('')
    L.append('per light curve: mean flattened flux in the box at the reported secondary phase and at phase 0.631 '
             '(where a near-central eclipse would be if the eclipse seen were at apastron)')
    for k in sorted(R.keys(TIC), key=lambda k: (R.sector(k), R.product(k))):
        r = R.load(k)
        if r is None:
            continue
        t, fl = r; y = R.flatten(t, fl, eph['P'], t0, 2.2 * D)
        ph = ((t - t0) / eph['P']) % 1; noise = 1.4826 * np.median(np.abs(y - np.median(y)))
        s = f"  s{R.sector(k)} {R.product(k):9s}"
        for g, half in ((eph['sec_phase'], 0.5 * D / P), (0.6312, 0.5 * geo['A'][2] / P)):
            mm = np.abs(ph - g) < half
            s += (f" | phase {g:.4f}: {-np.mean(y[mm]) * 1e3:+6.2f} ppt ({mm.sum()} pts, noise {noise * 1e3:.2f} ppt/pt)"
                  if mm.sum() else f" | phase {g:.4f}: no data")
        L.append(s)
    L.append('')
    L.append('s68 TESS-SPOC PDCSAP around the reported secondary (0.1-d medians, all quality flags shown):')
    from astropy.io import fits
    k68 = [k for k in R.keys(TIC) if R.sector(k) == 68 and R.product(k) == 'tess-spoc'][0]
    R.load(k68); d = fits.open(os.path.join(R.CACHE, k68.split('/')[-1]))[1].data
    tt, ff, qq = np.array(d['TIME'], float), np.array(d['PDCSAP_FLUX'], float), np.array(d['QUALITY'])
    ok = np.isfinite(tt) & np.isfinite(ff); tt, ff, qq = tt[ok], ff[ok] / np.median(ff[ok]), qq[ok]
    tcs = t0 + (np.round((3168.5 - t0) / eph['P'] - eph['sec_phase']) + eph['sec_phase']) * eph['P']
    for lo in np.arange(tcs - 0.6, tcs + 0.6, 0.1):
        mm = (tt >= lo) & (tt < lo + 0.1)
        L.append(f"  {lo + 0.05:.2f}  " + (f"{np.median(ff[mm]):.4f}  ({mm.sum()} pts, {(qq[mm] != 0).sum()} flagged)"
                                           if mm.sum() else 'no data'))
    open(OUT, 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))


if __name__ == '__main__':
    main()
