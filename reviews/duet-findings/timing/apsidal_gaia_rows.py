"""Apsidal motion in the eccentric Gaia SB1 rows whose primary-to-secondary interval drifts (apsidal-drift-sweep.csv,
|z| >= 3, five or more sectors): R156, R161, R167 and R169, the method of r156_apsidal.py for each.
1. QLP SAP folds of every QLP sector in the sweep's list (those with at least half the deepest fold's depth):
   median secondary phase after the primary, and which eclipse is narrower at half depth.
2. omega from that interval on Gaia's e (apsidal_rates.interval; primary = star 1 eclipsed at conjunction A; the
   solution within 60 deg of Gaia's omega), the interval's change per degree of omega, and the turning rate the
   sweep's drift needs (Gaia's e error carried).
3. General relativity for M1 from Teff (MS relation 1.0 at 5,800 K to 1.4 at 6,600 K, linear) and M2 from Gaia's
   mass function (edge-on); R1 from M_G and Teff (no extinction); the tidal remainder as k2 at that R1 (R2 = M2^0.8).
Run from reviews/duet-findings/timing after apsidal_drift_sweep.py:  python3 apsidal_gaia_rows.py > apsidal-gaia-rows-output.txt
Network (MAST's public bucket). numpy, pandas, astropy."""
import os, sys, json, math
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import apsidal_rates as A, ruwe_all_sectors as RS
EVD = os.path.join(HERE, '..', '..', '2026-10-30-final34')
ROWS = {'R156': 382260140, 'R161': 266486943, 'R167': 259853508, 'R169': 28634340}

def gaia(tic):
    for b in sorted(os.listdir(EVD)):
        f = os.path.join(EVD, b, 'raw-evidence', str(tic), 'gaia.json')
        if os.path.exists(f):
            d = json.load(open(f)); s, n = d['src'][0], d['nss'][0]
            return dict(G=float(s['phot_g_mean_mag']), plx=float(s['parallax']), teff=float(s['teff_gspphot']), P=float(n['period']),
                        e=float(n['eccentricity']), ee=float(n['eccentricity_error']), w=float(n['arg_periastron']), K=float(n['semi_amplitude_primary']))

def fold(t, f, P):
    ph = (t/P) % 1; nb = int(min(2000, max(400, P/0.01))); b = np.linspace(0, 1, nb + 1); xc = 0.5*(b[1:] + b[:-1])
    y = np.array([np.median(f[(ph >= b[j]) & (ph < b[j+1])]) if ((ph >= b[j]) & (ph < b[j+1])).sum() > 1 else np.nan for j in range(nb)])
    i = np.nanargmin(y); y2 = y.copy(); y2[np.abs((xc - xc[i] + 0.5) % 1 - 0.5) < 0.05] = np.nan; j = np.nanargmin(y2)
    out = []
    for c in (xc[i], xc[j]):
        x = (((t/P) - c + 0.5) % 1 - 0.5)*P; m = np.abs(x) < 0.6
        bb = np.linspace(-0.6, 0.6, 145); xx = 0.5*(bb[1:] + bb[:-1])
        yc = np.array([np.median(f[m][(x[m] >= bb[q]) & (x[m] < bb[q+1])]) if ((x[m] >= bb[q]) & (x[m] < bb[q+1])).sum() > 1 else np.nan for q in range(144)])
        base = np.nanmedian(yc[np.abs(xx) > 0.45]); dep = base - np.nanmin(yc); idx = np.where(yc < base - dep/2)[0]
        best = None; u = np.linspace(0.01, 0.3, 59)
        for x0 in np.linspace(-0.1, 0.1, 401):
            s = np.nansum((np.interp(x0 + u, xx, yc) - np.interp(x0 - u, xx, yc))**2)
            if best is None or s < best[0]: best = (s, x0)
        out.append((c + best[1]/P, dep*1e3, (xx[idx[-1]] - xx[idx[0]])*24 + 0.2))
    return out

if __name__ == '__main__':
    S = pd.read_csv(os.path.join(HERE, 'apsidal-drift-sweep.csv')).set_index('row')
    for row, tic in ROWS.items():
        g = gaia(tic); r = S.loc[row]; P = g['P']
        secs = [int(x.split(':')[0][1:]) for x in r.sectors.split()]
        ks = [k for k in RS.keys(tic) if RS.product(k) == 'qlp' and RS.sector(k) in secs]
        ks = sorted(ks, key=RS.sector)
        folds = []
        for k in ks:
            try:
                t, f = RS.load(k, raw=True); (cp, dp, wp), (cs, ds, ws) = fold(t, f, P)
            except Exception:
                continue   # a fold with no usable eclipse
            folds.append((RS.sector(k), (cs - cp) % 1, dp, wp, ds, ws))
        dmax = max(x[2] for x in folds); folds = [x for x in folds if x[2] > 0.5*dmax]
        ph = float(np.median([x[1] for x in folds])); narrow_pri = np.median([x[3] - x[5] for x in folds]) < 0
        desc = [f's{x[0]}: {x[2]:.0f} ppt {x[3]:.2f} h, {x[4]:.0f} ppt {x[5]:.2f} h at {x[1]:.4f}' for x in folds]
        print(f'{row} (TIC {tic}; P {P:.5f} d; Gaia e {g["e"]:.3f} +- {g["ee"]:.3f}, omega {g["w"]:.1f}, K1 {g["K"]:.1f}; Teff {g["teff"]:.0f}, G {g["G"]:.2f}, plx {g["plx"]:.3f}): ' + '; '.join(desc[:3]) + (' ...' if len(desc) > 3 else ''))
        drift, derr = r.slope_min_yr, r.slope_err
        res = []
        for e in (g['e'] - g['ee'], g['e'], g['e'] + g['ee']):
            best = None
            for wd in np.arange(g['w'] - 60, g['w'] + 60, 0.02):
                if (math.sin(math.radians(wd)) > 0) != narrow_pri: continue   # the narrower eclipse sits nearer periastron
                dv = abs(A.interval(e, math.radians(wd), P, 'A')/P - ph)
                if best is None or dv < best[0]: best = (dv, wd)
            di = A.dinterval_dw(e, math.radians(best[1]), P, 'A')*1440*math.pi/180
            res.append((best[0], best[1], di, drift/di))
        dv, wd, di, wdot = res[1]
        werr = math.hypot(derr/abs(di), abs(res[0][3] - res[2][3])/2)
        M1 = float(np.clip(1.0 + (g['teff'] - 5800)/2000, 0.8, 1.6))
        fm = 1.0361e-7*(1 - g['e']**2)**1.5*g['K']**3*P; M2 = 0.5
        for _ in range(60): M2 = (fm*(M1 + M2)**2)**(1/3)
        MG = g['G'] + 5*math.log10(g['plx']/100); R1 = math.sqrt(10**(-0.4*(MG - 4.74)))/(g['teff']/5772)**2; R2 = M2**0.8
        gr = A.dw_gr(P, M1, M2, g['e'])*180/math.pi*365.25/P
        t1 = A.dw_tide(P, M1, M2, R1, R2, g['e'], 1.0)*180/math.pi*365.25/P
        print(f'  {len(folds)} QLP folds, median secondary phase {ph:.4f}, primary {"narrower" if narrow_pri else "wider"}')
        print(f'  interval drift {drift:+.3f} +- {derr:.3f} min/yr ({r.n_sectors} sectors, {r.span_yr} yr); omega from the interval {wd:.1f} '
              f'(Gaia {g["w"]:.1f}; phase matched to {dv:.4f}); {di:+.2f} min per degree -> dw/dt {wdot:+.4f} +- {werr:.4f} deg/yr '
              f'({"prograde" if wdot > 0 else "RETROGRADE"})')
        print(f'  M1 {M1:.2f} (Teff), M2 {M2:.2f} (mass function), R1 {R1:.2f} (M_G {MG:.2f}): GR {gr:.4f} deg/yr; tides {t1:.2f} k2 deg/yr '
              f'-> k2 {(wdot - gr)/t1:+.4f} +- {werr/t1:.4f} for the remainder')
