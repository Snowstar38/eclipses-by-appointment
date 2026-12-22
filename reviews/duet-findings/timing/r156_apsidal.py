"""R156 (TIC 382260140, Gaia DR3 4760187364544951296; 5.70-d SB1, e 0.353 +- 0.018, omega 64.6 deg, K1 58.7 km/s,
Teff 6356 K, G 11.06, parallax 2.129 mas): apsidal motion from the primary-to-secondary interval.
1. Both eclipses folded in QLP sectors 34 and 61 (SAP flux, quality 0, 0.0025-phase bins): secondary phase after the
   primary, depths, widths at half depth and at 10% depth.
2. The interval's drift: D = (secondary O-C) - (primary O-C) per sector from the timing sweeps
   (apsidal-drift-sweep.csv, 43 sectors 2018.6-2025.9), a weighted line with a scatter term (apsidal_drift_sweep.line).
3. omega from the interval on Gaia's e (apsidal_rates.interval, primary = star 1 eclipsed at true anomaly 90 - omega),
   the interval's change per degree of omega, the turning rate the drift needs, and its sign.
4. What general relativity and tides give (apsidal_rates.dw_gr, dw_tide; pseudo-synchronous rotation): M1 1.33,
   M2 from Gaia's mass function on an edge-on orbit, R1 from M_G and Teff, R2 0.75-0.85, and the k2 R1^5 the tidal
   remainder needs.
Run from reviews/duet-findings/timing after apsidal_drift_sweep.py:  python3 r156_apsidal.py > r156-apsidal-output.txt
Network (MAST's public bucket). numpy, pandas, astropy."""
import os, io, sys, math, urllib.request
import numpy as np, pandas as pd
from astropy.io import fits
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import apsidal_rates as A
from apsidal_drift_sweep import line
P = 5.700865; E, E_ERR, W_GAIA, K1 = 0.35298, 0.01754, 64.594, 58.7037
M1 = 1.33; G, PLX, TEFF = 11.0551, 2.128508, 6356.0
URL = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{0:04d}/0000/0003/8226/0140/hlsp_qlp_tess_ffi_s{0:04d}-0000000382260140_tess_v01_llc.fits'

def fold(s):
    d = fits.getdata(io.BytesIO(urllib.request.urlopen(URL.format(s)).read()), 1)
    k = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0)
    t, f = d['TIME'][k], d['SAP_FLUX'][k]/np.nanmedian(d['SAP_FLUX'][k])
    ph = (t/P) % 1; b = np.linspace(0, 1, 401); xc = 0.5*(b[1:] + b[:-1])
    y = np.array([np.median(f[(ph >= b[j]) & (ph < b[j+1])]) if ((ph >= b[j]) & (ph < b[j+1])).sum() > 1 else np.nan for j in range(400)])
    i = np.nanargmin(y); y2 = y.copy(); y2[np.abs((xc - xc[i] + 0.5) % 1 - 0.5) < 0.06] = np.nan; j = np.nanargmin(y2)
    out = []
    for c in (xc[i], xc[j]):
        dd = ((ph - c + 0.5) % 1 - 0.5)*P*24; m = np.abs(dd) < 9; x, yy = dd[m], f[m]
        bb = np.linspace(-9, 9, 73); xx = 0.5*(bb[1:] + bb[:-1])
        yc = np.array([np.median(yy[(x >= bb[q]) & (x < bb[q+1])]) if ((x >= bb[q]) & (x < bb[q+1])).sum() > 2 else np.nan for q in range(72)])
        base = np.nanmedian(yc[np.abs(xx) > 6]); dep = base - np.nanmin(yc)
        # centre: midpoint of the half-depth crossings (linear interpolation on the binned curve)
        lo = yc < base - dep/2; idx = np.where(lo)[0]
        w50 = xx[idx[-1]] - xx[idx[0]] + 0.25; w10 = np.ptp(xx[yc < base - 0.1*dep]) + 0.25
        cen = 0.5*(xx[idx[0]] + xx[idx[-1]])/24/P
        out.append((c + cen, dep*1e3, w50, w10))
    return out

if __name__ == '__main__':
    print(f'R156 / TIC 382260140: P {P} d; Gaia SB1 e {E} +- {E_ERR}, omega {W_GAIA} deg, K1 {K1} km/s')
    phs = []
    for s in (34, 61):
        (cp, dp, wp, w10p), (cs, ds, ws, w10s) = fold(s)
        phs.append((cs - cp) % 1)
        print(f'  sector {s}: primary {dp:.0f} ppt, width {wp:.2f} h at half depth, {w10p:.2f} h at 10%; secondary {ds:.0f} ppt, '
              f'{ws:.2f} h, {w10s:.2f} h; secondary at {(cs - cp) % 1:.4f} of the period after the primary')
    ph = float(np.mean(phs))
    print(f'  secondary phase {ph:.4f}: e cos w ~ (pi/2)(phase - 0.5) = {math.pi/2*(ph - 0.5):+.3f} (Gaia e cos w {E*math.cos(math.radians(W_GAIA)):+.3f}); '
          f'the primary is the shorter eclipse, so it sits nearer periastron')
    S = pd.read_csv(os.path.join(HERE, 'apsidal-drift-sweep.csv')).set_index('row').loc['R156']
    sec = [x.split(':') for x in S.sectors.split()]
    D = np.array([float(v.split('+-')[0]) for _, v in sec]); De = np.array([float(v.split('+-')[1]) for _, v in sec])
    sn = [int(k[1:]) for k, _ in sec]
    tm = {}
    for f in [f for f in os.listdir(HERE) if f.endswith('sectors.csv')]:
        d = pd.read_csv(os.path.join(HERE, f))
        if {'review_id', 'sector', 'btjd', 'kind'} <= set(d.columns):
            for r in d[(d.review_id == 'R156') & (d.kind == 'pri')].itertuples(): tm.setdefault(int(r.sector), r.btjd)
    t = np.array([(tm[s] - 2000)/365.25 for s in sn])
    b, be, sc = line(t, D, De)
    r = D - (b[0] + b[1]*t); print(f'Interval drift over {len(D)} sectors ({t.min()+2020.41:.1f}-{t.max()+2020.41:.1f}): '
          f'{b[1]:+.3f} +- {be[1]:.3f} min/yr (scatter term {sc:.2f} min; chi2 about the line {np.sum((r/De)**2):.1f} for {len(D)-2}); '
          f'a parabola changes chi2 by {np.sum((r/De)**2) - np.sum(((D - np.polyval(np.polyfit(t, D, 2, w=1/De), t))/De)**2):.1f}')
    rows = []
    for e in (E - E_ERR, E, E + E_ERR):
        best = None
        for wd in np.arange(W_GAIA - 60, W_GAIA + 60, 0.02):
            dv = abs(A.interval(e, math.radians(wd), P, 'A')/P - ph)
            if best is None or dv < best[0]: best = (dv, wd)
        wd = best[1]; di = A.dinterval_dw(e, math.radians(wd), P, 'A')*1440*math.pi/180
        rows.append((e, wd, di, b[1]/di, be[1]/abs(di)))
        print(f'  e {e:.3f}: primary = star 1 eclipsed (conjunction A), omega {wd:.1f} deg from the interval (Gaia {W_GAIA}); '
              f'interval changes {di:+.2f} min per degree; drift needs dw/dt {b[1]/di:+.4f} +- {be[1]/abs(di):.4f} deg/yr '
              f'(apsidal period {360/abs(b[1]/di):.0f} yr), {"prograde" if b[1]/di > 0 else "retrograde"}')
    # masses and radii
    fm = 1.0361e-7*(1 - E**2)**1.5*K1**3*P
    M2 = 0.5
    for _ in range(60): M2 = (fm*(M1 + M2)**2)**(1/3)
    MG = G + 5*math.log10(PLX/100)
    L = 10**(-0.4*(MG - 4.74)); R1 = math.sqrt(L)/(TEFF/5772)**2
    print(f'Masses: Gaia mass function {fm:.4f} Msun, M1 {M1} -> M2 {M2:.2f} Msun edge-on. M_G {MG:.2f} (no extinction, '
          f'companion light ignored) -> L {L:.1f} Lsun, R1 {R1:.2f} Rsun: an evolved F star')
    need = rows[1][3]; need_e = math.hypot(rows[1][4], abs(rows[0][3] - rows[2][3])/2)
    gr = A.dw_gr(P, M1, M2, E)*180/math.pi*365.25/P
    print(f'  general relativity: {gr:.4f} deg/yr; drift needs {need:.4f} +- {need_e:.4f} (statistical and Gaia e), so tides supply '
          f'{need - gr:.4f} +- {need_e:.4f} deg/yr ({(need - gr)/need*100:.0f}%)')
    for R1x in (1.8, 2.0, R1, 2.2, 2.4):
        for R2 in (0.75, 0.85):
            t1 = A.dw_tide(P, M1, M2, R1x, R2, E, 1.0)*180/math.pi*365.25/P
            print(f'  R1 {R1x:.2f}, R2 {R2:.2f}: tides give {t1:.2f} k2 deg/yr -> k2 {(need - gr)/t1:.4f} +- {need_e/t1:.4f} for the remainder')
    # the primaries alone: light travel or a third body's delay would bend them
    pts = {}
    for f in sorted(os.listdir(HERE)):
        if f.endswith('sectors.csv') and f.startswith(('etv-sweep', 'epoch-accel', 'ltt-cand', 'longp', 'sec-pri', 'ruwe-all-sectors-summary')) and 'fewsector' not in f:
            d = pd.read_csv(os.path.join(HERE, f))
            for r in d[(d.review_id == 'R156') & (d.kind == 'pri')].itertuples(): pts.setdefault(int(r.sector), (r.btjd, r.oc_min, r.err_min))
    tt = np.array([(v[0] - 2000)/365.25 for v in pts.values()]); yy = np.array([v[1] for v in pts.values()]); ee = np.array([v[2] for v in pts.values()])
    for deg in (1, 2):
        c = np.polyfit(tt, yy, deg, w=1/ee); rr = yy - np.polyval(c, tt)
        print(f'Primaries alone ({len(yy)} sectors), polynomial degree {deg}: chi2 {np.sum((rr/ee)**2):.1f} for {len(yy) - deg - 1}, rms {np.std(rr):.2f} min')
