"""TIC 313323494 (Gaia DR3 1508231646356731392, a Gaia vari_eclipsing_binary source):
eclipse times, an eclipse ephemeris, and the ellipsoidal amplitude with the eclipses masked.
Reads the Gaia row from main-search-gaia-rows.csv and QLP SAP light curves from the public
TESS bucket (sectors from tess-point). Writes ellipsoidal-313323494-output.txt."""
import os, urllib.request
import numpy as np, pandas as pd
from astropy.io import fits
from tess_stars2px import tess_stars2px_function_entry as s2p
HERE = os.path.dirname(os.path.abspath(__file__))
TIC = 313323494
BUCKET = 'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/'
LCD = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'qlp-ellipsoidal-main'); os.makedirs(LCD, exist_ok=True)
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s); OUT.append(s)

g = pd.read_csv(os.path.join(HERE, '..', '..', '2026-11-26-fable51-main-search-gaia', 'main-search-gaia-rows.csv'))
r = g[g.tic == TIC].iloc[0]; P = r.period
nu = np.deg2rad(90 - r.arg_periastron); e = r.eccentricity
E = 2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu/2)); M = E - e*np.sin(E)
cA = r.t_periastron + 389.0 + (M % (2*np.pi))/(2*np.pi)*P          # Gaia conjunction A, BTJD
P_(f'Gaia: P {P:.4f} d, e {e:.3f}, K1 {r.semi_amplitude_primary:.1f} km/s, veb {int(r.veb) if pd.notna(r.veb) else "none"}; conjunction A BTJD {cA:.2f}')

def fetch():
    out = []
    for s in sorted(set(int(x) for x in s2p(TIC, r.ra, r.dec)[3] if int(x) <= 98)):
        t = f'{TIC:016d}'; p = f'{LCD}/{TIC}_s{s:03d}.fits'
        u = f'{BUCKET}s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits'
        if not os.path.exists(p):
            try: urllib.request.urlretrieve(u, p)
            except Exception: continue
        out.append((s, p))
    return out

def design(t, T0, Pe):
    w = 2*np.pi*(t - T0)/Pe; tc = t - t.mean()
    return np.c_[np.ones_like(t), tc, tc**2, np.cos(2*w), np.sin(2*w), np.cos(w), np.sin(w)]

lcs = []
for s, p in fetch():
    x = fits.open(p)[1].data; t = np.asarray(x['TIME'], float); f = np.asarray(x['SAP_FLUX'], float)
    m = np.isfinite(t) & np.isfinite(f) & (x['QUALITY'] == 0) & (f > 0); t, f = t[m], f[m]
    if len(t) > 50: lcs.append((s, t, f/np.median(f)))

# dips: residuals below 5 robust sigma after a robust tide+trend fit, grouped; time = flux-weighted centre
dips = []
for s, t, f in lcs:
    A = design(t, cA, P); c = np.linalg.lstsq(A, f, rcond=None)[0]; res = f - A@c
    sg = 1.4826*np.median(abs(res - np.median(res))); ok = res > -4*sg
    c = np.linalg.lstsq(A[ok], f[ok], rcond=None)[0]; res = f - A@c
    k = np.flatnonzero(res < -5*sg)
    for grp in np.split(k, np.flatnonzero(np.diff(t[k]) > 0.5) + 1):
        if len(grp) < 10: continue
        wts = -res[grp]; tm = np.sum(t[grp]*wts)/np.sum(wts)
        edge = min(tm - t.min(), t.max() - tm) < 0.5
        dips.append((s, tm, -res[grp].min()*1e3, t[grp].max() - t[grp].min(), edge))
P_('dips (sector, BTJD, depth ppt, duration below 5 sigma d, at sector edge):')
for d in dips: P_(f'  s{d[0]:03d} {d[1]:.2f} {d[2]:.0f} {d[3]:.2f} {d[4]}')
ph = [((d[1] - cA)/P) % 1 for d in dips]
grpA = [d for d, q in zip(dips, ph) if (q < 0.1 or q > 0.9)]; grpB = [d for d, q in zip(dips, ph) if 0.4 < q < 0.6]
deepB = np.median([d[2] for d in grpB]) > np.median([d[2] for d in grpA]) if grpA and grpB else bool(grpB)
prim, secn, cname = (grpB, grpA, 'B') if deepB else (grpA, grpB, 'A')
off = 0.5 if deepB else 0.0
pri = np.array([d[1] for d in prim if not d[4]])
n = np.round((pri - pri[0])/P); cf, cv = np.polyfit(n, pri, 1, cov=True)
dT = ((cf[1] - (cA + off*P) + P/2) % P) - P/2
P_(f'deeper eclipses sit at Gaia conjunction {cname}: {len(pri)} away from sector edges; ephemeris T0 {cf[1]:.2f} BTJD, P {cf[0]:.4f} +- {np.sqrt(cv[0,0]):.4f} d '
   f'(Gaia {P:.4f} +- {r.period_error:.4f}); O-C rms {np.std(pri - np.polyval(cf, n)):.2f} d; T0 minus Gaia conjunction {cname} propagated: {dT:+.2f} d')
for d in secn: P_(f'other conjunction: s{d[0]:03d} BTJD {d[1]:.2f}, phase from T0 {((d[1]-cf[1])/cf[0]) % 1:.3f}, depth {d[2]:.0f} ppt, edge {d[4]}')
T0, Pe = cf[1], cf[0]
am, ak = [], []
for s, t, f in lcs:
    q = ((t - T0)/Pe + 0.5) % 1 - 0.5; ecl = (abs(q) < 0.04) | (abs(abs(q) - 0.5) < 0.04)
    A = design(t, T0, Pe)
    am.append(-np.linalg.lstsq(A[~ecl], f[~ecl], rcond=None)[0][3]*1e3); ak.append(-np.linalg.lstsq(A, f, rcond=None)[0][3]*1e3)
P_(f'in-phase P/2 amplitude per sector, eclipses masked: {np.round(am, 1).tolist()}, median {np.median(am):.1f} ppt')
P_(f'same with eclipses kept: median {np.median(ak):.1f} ppt (ellipsoidal.csv convention)')
open(os.path.join(HERE, 'ellipsoidal-313323494-output.txt'), 'w').write('\n'.join(OUT) + '\n')
