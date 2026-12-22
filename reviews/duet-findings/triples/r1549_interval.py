"""R1549 (TIC 256514937, 5.329 d; compact triple on Gaia's 276-d orbit, triples/orbital_timing.py): the tertiary turns
the pair's orbit, and the primary-to-secondary interval shows it.
1. The interval's drift over 32 sectors from the timing sweeps (timing/apsidal-drift-sweep.csv), whose primaries and
   secondaries share the sawtooth (residual correlation +0.99), so the difference is free of it.
2. The secondary's phase in QLP sectors 14, 15, 41, 56 and 82 (SAP flux, quality 0; each sector folded on 5.328873 d,
   centres from mirror symmetry of the binned fold): e cos w ~ (pi/2)(phase - 0.5).
3. The quadrupole apsidal period a coplanar third body gives, U ~ (4/3)(P2^2/P1)(M123/m3)(1 - e2^2)^1.5, on the
   timing solution (P2 277.8 d, e2 0.607, m3/M123 >= 0.44), and the e sin w that the drift of e cos w then needs:
   d(e cos w)/dt = -(e sin w) dw/dt.
Run from reviews/duet-findings/triples:  python3 r1549_interval.py > r1549-interval-output.txt
Network (MAST's public bucket). numpy, pandas, astropy."""
import os, io, math, urllib.request
import numpy as np, pandas as pd
from astropy.io import fits
HERE = os.path.dirname(os.path.abspath(__file__))
P = 5.328873; P2, E2 = 277.8, 0.607
URL = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{0:04d}/0000/0002/5651/4937/hlsp_qlp_tess_ffi_s{0:04d}-0000000256514937_tess_v01_llc.fits'

def load(s):
    d = fits.getdata(io.BytesIO(urllib.request.urlopen(URL.format(s)).read()), 1)
    k = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0)
    return d['TIME'][k], d['SAP_FLUX'][k]/np.nanmedian(d['SAP_FLUX'][k])

def binned(t, f, T0, c, hw=0.4, nb=120):
    x = (((t - T0)/P - c + 0.5) % 1 - 0.5)*P; m = np.abs(x) < hw; b = np.linspace(-hw, hw, nb + 1); xc = 0.5*(b[1:] + b[:-1])
    y = np.array([np.median(f[m][(x[m] >= b[j]) & (x[m] < b[j+1])]) if ((x[m] >= b[j]) & (x[m] < b[j+1])).sum() > 1 else np.nan for j in range(nb)])
    ok = np.isfinite(y); return xc[ok], y[ok]

def centre(xc, y):
    best = None; u = np.linspace(0.01, 0.15, 57)
    for x0 in np.linspace(-0.1, 0.1, 801):
        s = np.sum((np.interp(x0 + u, xc, y) - np.interp(x0 - u, xc, y))**2)
        if best is None or s < best[0]: best = (s, x0)
    return best[1]

if __name__ == '__main__':
    S = pd.read_csv(os.path.join(HERE, '..', 'timing', 'apsidal-drift-sweep.csv')).set_index('row').loc['R1549']
    print(f'R1549 interval (secondary O-C minus primary O-C) over {S.n_sectors} sectors ({S.span_yr} yr): {S.slope_min_yr:+.2f} +- {S.slope_err:.2f} min/yr '
          f'(scatter term {S.scatter_min} min); primary-secondary residual correlation {S.corr_pri_sec:+.2f}')
    T0 = None; pts = []
    for s in (14, 15, 41, 56, 82):
        t, f = load(s)
        if T0 is None:
            ph = (t/P) % 1; b = np.linspace(0, 1, 501); xb = 0.5*(b[1:] + b[:-1])
            y = np.array([np.median(f[(ph >= b[j]) & (ph < b[j+1])]) if ((ph >= b[j]) & (ph < b[j+1])).sum() else np.nan for j in range(500)])
            T0 = P*xb[np.nanargmin(y)]
        cp = centre(*binned(t, f, T0, 0.0)); cs = centre(*binned(t, f, T0, 0.5))
        phs = 0.5 + (cs - cp)/P; yr = 2014.9389 + np.median(t)/365.25
        pts.append((yr, phs)); print(f'  sector {s} ({yr:.2f}): secondary at {phs:.5f} of the period, e cos w {math.pi/2*(phs - 0.5):+.4f}')
    yr = np.array([p[0] for p in pts]); ec = math.pi/2*(np.array([p[1] for p in pts]) - 0.5)
    c = np.polyfit(yr, ec, 1); k = np.array([p[0] for p in pts]) != pts[1][0]; c4 = np.polyfit(yr[k], ec[k], 1)
    dec_sweep = math.pi/2*S.slope_min_yr/(P*1440)
    print(f'  e cos w drifts {c[0]:+.5f}/yr in the five folds, {c4[0]:+.5f}/yr without sector 15 (a month after 14, 0.015 away from it), {dec_sweep:+.5f} +- {math.pi/2*S.slope_err/(P*1440):.5f}/yr from the sweep\'s interval; '
          f'mean e cos w {np.mean(ec):+.4f}')
    for q in (0.44, 0.5, 0.6):
        U = 4/3*P2**2/P/q*(1 - E2**2)**1.5/365.25; wdot = 2*math.pi/U
        esw = -dec_sweep/wdot
        print(f'  m3/M123 {q}: coplanar quadrupole apsidal period {U:.0f} yr ({math.degrees(wdot):.1f} deg/yr); the drift then needs e sin w {esw:+.4f}, '
              f'e1 = {math.hypot(esw, np.mean(ec)):.3f}')
