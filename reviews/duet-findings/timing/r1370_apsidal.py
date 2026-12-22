"""R1370 (TIC 407911681, Gaia DR3 1909280333653787008, T 8.88, TIC Teff 8,939 K; confirmed, P 6.2632 d, no Gaia
orbit): an eccentric pair whose periastron turns fast.
1. QLP SAP flux of its three sectors (16, 56, 83; quality 0): each sector folded on P 6.263235 d, both eclipses'
   centres from mirror symmetry of the binned fold (0.02-0.35 d either side), the primary-to-secondary interval, and
   the widths at 50%, 10% and 3% depth (sectors 56 and 83, 200-s cadence, 0.2-h bins).
2. Geometry: e, omega, inclination and the sum of the radii in units of a, scanned on a grid, keeping solutions whose
   interval (apsidal_rates.interval, primary = conjunction A) matches sector 56's and whose two-sphere eclipse
   durations (full chord over the sky speed at each conjunction) match the 3%-depth widths within 10%.
   For each kept solution: the interval's change per degree of omega and the turning rate the measured drift needs.
3. General relativity and tides (apsidal_rates.dw_gr, dw_tide, k2 0.002-0.005, pseudo-synchronous rotation) for
   M1 + M2 = 3.0-4.5 Msun with the radii those solutions give.
Run from reviews/duet-findings/timing:  python3 r1370_apsidal.py > r1370-apsidal-output.txt
Network (MAST's public bucket). numpy, astropy."""
import os, io, sys, math, urllib.request
import numpy as np
from astropy.io import fits
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import apsidal_rates as A
P = 6.263235
URL = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{0:04d}/0000/0004/0791/1681/hlsp_qlp_tess_ffi_s{0:04d}-0000000407911681_tess_v01_llc.fits'

def load(s):
    d = fits.getdata(io.BytesIO(urllib.request.urlopen(URL.format(s)).read()), 1)
    k = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0)
    return d['TIME'][k], d['SAP_FLUX'][k]/np.nanmedian(d['SAP_FLUX'][k])

def binned(t, f, T0, c, hw=0.6, nb=144):
    x = (((t - T0)/P - c + 0.5) % 1 - 0.5)*P; m = np.abs(x) < hw; b = np.linspace(-hw, hw, nb + 1); xc = 0.5*(b[1:] + b[:-1])
    y = np.array([np.median(f[m][(x[m] >= b[j]) & (x[m] < b[j+1])]) if ((x[m] >= b[j]) & (x[m] < b[j+1])).sum() > 1 else np.nan for j in range(nb)])
    ok = np.isfinite(y); return xc[ok], y[ok]

def centre(xc, y):
    best = None; u = np.linspace(0.02, 0.35, 67)
    for x0 in np.linspace(-0.15, 0.15, 601):
        s = np.sum((np.interp(x0 + u, xc, y) - np.interp(x0 - u, xc, y))**2)
        if best is None or s < best[0]: best = (s, x0)
    return best[1]

def widths(t, f, T0, c):
    x = (((t - T0)/P - c + 0.5) % 1 - 0.5)*P*24; m = np.abs(x) < 10; bb = np.arange(-10, 10.001, 0.2); xx = 0.5*(bb[1:] + bb[:-1])
    yc = np.array([np.median(f[m][(x[m] >= bb[q]) & (x[m] < bb[q+1])]) if ((x[m] >= bb[q]) & (x[m] < bb[q+1])).sum() > 1 else np.nan for q in range(len(xx))])
    base = np.nanmedian(yc[np.abs(xx) > 8]); dep = base - np.nanmin(yc)
    return dep*1e3, [np.ptp(xx[yc < base - lev*dep]) + 0.2 for lev in (0.5, 0.1, 0.03)]

def durations(e, w, inc, s):
    """two-sphere full eclipse durations (in units of P) at conjunctions A and B; None where one does not eclipse"""
    out = []
    for nu in (math.pi/2 - w, 3*math.pi/2 - w):
        r = (1 - e*e)/(1 + e*math.cos(nu)); bimp = r*math.cos(inc)
        if bimp >= s: return None
        L = math.sqrt(s*s - bimp*bimp)
        v = 2*math.pi*(1 + e*math.cos(nu))/math.sqrt(1 - e*e)   # sky speed in a per P, edge-on approximation
        out.append(2*L/v)
    return out

if __name__ == '__main__':
    T0 = None; rows = []
    for s in (16, 56, 83):
        t, f = load(s)
        if T0 is None:
            ph = (t/P) % 1; b = np.linspace(0, 1, 501); xb = 0.5*(b[1:] + b[:-1])
            y = np.array([np.median(f[(ph >= b[j]) & (ph < b[j+1])]) if ((ph >= b[j]) & (ph < b[j+1])).sum() else np.nan for j in range(500)])
            T0 = P*xb[np.nanargmin(y)]
            ph2 = ((t - T0)/P) % 1; y2 = np.array([np.median(f[(ph2 >= b[j]) & (ph2 < b[j+1])]) if ((ph2 >= b[j]) & (ph2 < b[j+1])).sum() else np.nan for j in range(500)])
            y2[(xb < 0.1) | (xb > 0.9)] = np.nan; SP = xb[np.nanargmin(y2)]
        cp = centre(*binned(t, f, T0, 0.0)); cs = centre(*binned(t, f, T0, SP))
        I = SP*P + cs - cp
        dp, wp = widths(t, f, T0, 0.0); ds, ws = widths(t, f, T0, SP + (cs - cp)/P)
        yr = 2014.9389 + np.median(t)/365.25
        rows.append((s, yr, I))
        print(f'sector {s} ({yr:.2f}): primary {dp:.0f} ppt, widths {wp[0]:.1f}/{wp[1]:.1f}/{wp[2]:.1f} h (50/10/3% depth); secondary {ds:.0f} ppt, '
              f'{ws[0]:.1f}/{ws[1]:.1f}/{ws[2]:.1f} h; secondary {I/P:.5f} of the period after the primary ({I*1440:.1f} min)')
        if s == 56: PH, TA, TB = I/P, wp[2]/24/P, ws[2]/24/P
    yr = np.array([r[1] for r in rows]); I = np.array([r[2] for r in rows])*1440
    c = np.polyfit(yr, I, 1)
    print(f'Interval drift: {c[0]:+.2f} min/yr (line through three sectors; residuals ' + ' '.join(f'{v:+.1f}' for v in I - np.polyval(c, yr)) + ' min)')
    keep = []
    for e in np.arange(0.40, 0.92, 0.005):
        for wd in np.arange(0, 360, 0.25):
            w = math.radians(wd)
            if abs(A.interval(e, w, P, 'A')/P - PH) > 0.0004: continue
            for incd in np.arange(70, 90.01, 0.25):
                for s_ in np.arange(0.05, 0.60, 0.005):
                    d = durations(e, w, math.radians(incd), s_)
                    if d is None: continue
                    if abs(d[0]/TA - 1) < 0.10 and abs(d[1]/TB - 1) < 0.10:
                        di = A.dinterval_dw(e, w, P, 'A')*1440*math.pi/180
                        keep.append((e, wd, incd, s_, di, c[0]/di))
    keep = np.array(keep)
    print(f'Geometry solutions (interval {PH:.5f}, 3%-depth durations {TA*P*24:.1f} and {TB*P*24:.1f} h within 10%): {len(keep)}')
    esw = keep[:, 0]*np.sin(np.radians(keep[:, 1]))
    for lab, sel in (('primary at the faster conjunction (e sin w > 0)', esw > 0), ('primary at the slower conjunction, grazing (e sin w < 0)', esw < 0)):
        K = keep[sel]
        if not len(K): continue
        print(f' {lab}: {len(K)} solutions')
        for j, nm in ((0, 'e'), (1, 'omega deg'), (2, 'inclination deg'), (3, '(R1+R2)/a'), (5, 'needed dw/dt deg/yr')):
            print(f'   {nm}: {np.percentile(K[:, j], 2.5):.3f} - {np.percentile(K[:, j], 97.5):.3f} (median {np.median(K[:, j]):.3f})')
        print(f'   prograde in {np.mean(K[:, 5] > 0)*100:.0f}%')
        for Mt in (3.0, 4.5):
            for q in (0.6, 1.0):
                M1 = Mt/(1 + q); M2 = Mt - M1; rat = []
                for e, wd, incd, s_, di, need in K:
                    a = A.a_rsun(P, Mt); R1 = s_*a/(1 + q**0.8); R2 = s_*a - R1
                    gr = A.dw_gr(P, M1, M2, e)*180/math.pi*365.25/P
                    for k2 in (0.002, 0.005):
                        rat.append((gr + A.dw_tide(P, M1, M2, R1, R2, e, k2)*180/math.pi*365.25/P)/need)
                rat = np.array(rat)
                print(f'   M1+M2 {Mt}, q {q}: (GR + tides)/needed 16-50-84%: {np.percentile(rat,16):.2f} {np.median(rat):.2f} {np.percentile(rat,84):.2f} '
                      f'(k2 0.002-0.005, radii split as q^0.8)')
