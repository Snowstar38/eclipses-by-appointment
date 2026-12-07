"""TIC 143428987 (Gaia DR3 5699492593315430144; G 7.77, BP-RP 0.01): a 3.823-d pair of near-equal A stars with 40%
eclipses, under a Gaia DR3 SB2 orbit (P 23.87 d, e 0.77) that cannot belong to it.

QLP SAP_FLUX for sectors 7, 61 and 88 (public bucket, quality 0). The period is the phase-dispersion minimum of the
fold (500 bins) over 3.8220-3.8240 d; each eclipse is timed by shifting the folded template; a linear ephemeris to the
primary times gives P and its error. The DR3 SB2 orbit's total mass is M sin^3 i = 1.0361e-7 (1 - e^2)^1.5
(K1 + K2)^3 P; the eclipsing pair's velocity amplitudes follow from Kepler's law for a total mass M at 3.823 d.
Gaia DR4's EclipsingBinary solution for the same source (Fable's read, gaia-errors/dr4-eclipsingbinary-targets.csv)
is compared at the end.
Run from the repository root: python3 reviews/duet-findings/gaia-errors/tic143428987_eclipses.py
(writes tic143428987-eclipses-output.txt)."""
import os, urllib.request, numpy as np, pandas as pd
from astropy.io import fits

HERE = 'reviews/duet-findings/gaia-errors'
TIC = 143428987; SECTORS = [7, 61, 88]
LCD = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'tic143428987'); os.makedirs(LCD, exist_ok=True)
OUT = []
def P_(s): print(s); OUT.append(s)

def fetch(s):
    t = f'{TIC:016d}'; p = f'{LCD}/s{s:03d}.fits'
    u = (f'https://stpubdata.s3.amazonaws.com/mast/hlsp/qlp/s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/'
         f'hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits')
    if not os.path.exists(p): urllib.request.urlretrieve(u, p)
    return p

T, F = [], []
for s in SECTORS:
    x = fits.open(fetch(s))[1].data; t = np.asarray(x['TIME'], float); f = np.asarray(x['SAP_FLUX'], float)
    m = np.isfinite(t) & np.isfinite(f) & (x['QUALITY'] == 0) & (f > 0)
    T.append(t[m]); F.append(f[m]/np.median(f[m]))
t, f = np.concatenate(T), np.concatenate(F)

def disp(p, nb=500):
    ph = (t/p) % 1; b = np.floor(ph*nb).astype(int)
    s = np.bincount(b, f, nb)/np.maximum(np.bincount(b, None, nb), 1); return np.sum((f - s[b])**2)
grid = np.linspace(3.8220, 3.8240, 2001); P0 = grid[np.argmin([disp(p) for p in grid])]
T0 = t[np.argmin(f)]
phc = ((t - T0)/P0 + 0.5) % 1 - 0.5
nb = 800; b = np.floor((phc + 0.5)*nb).astype(int)
tmpl = np.bincount(b, f, nb)/np.maximum(np.bincount(b, None, nb), 1); xg = (np.arange(nb) + 0.5)/nb - 0.5
tm = lambda x: np.interp(x, xg, tmpl, period=1)

times = []
for n in range(int((t.min() - T0)/P0) - 1, int((t.max() - T0)/P0) + 2):
    for kind, off in (('pri', 0.0), ('sec', 0.5)):
        tc = T0 + (n + off)*P0; k = np.abs(t - tc) < 0.2
        if k.sum() < 20 or t[k].min() > tc - 0.12 or t[k].max() < tc + 0.12: continue
        sh = np.linspace(-0.02, 0.02, 401); c = np.array([np.sum((f[k] - tm((t[k] - tc - s)/P0 + off))**2) for s in sh])
        j = np.argmin(c)
        if j < 5 or j > 395: continue
        a = np.polyfit(sh[j - 5:j + 6], c[j - 5:j + 6], 2); s0 = -a[1]/(2*a[0])
        sig2 = np.mean((f[k] - tm((t[k] - tc - s0)/P0 + off))**2)
        times.append((kind, n, tc + s0, np.sqrt(2*sig2/(2*a[0])) if a[0] > 0 else np.nan))
d = pd.DataFrame(times, columns=['kind', 'n', 't', 'err'])
pr = d[d.kind == 'pri']; A = np.c_[np.ones(len(pr)), pr.n]; w = 1/pr.err.values
c, *_ = np.linalg.lstsq(A*w[:, None], pr.t.values*w, rcond=None)
res = pr.t.values - A @ c; s2 = np.sum((res*w)**2)/(len(pr) - 2)
cov = np.linalg.inv((A*w[:, None]).T @ (A*w[:, None]))*max(s2, 1)
P, eP = c[1], np.sqrt(cov[1, 1])
se = d[d.kind == 'sec']; phs = ((se.t.values - c[0])/P) % 1
P_(f'{len(t)} points, sectors {SECTORS}; {len(pr)} primary and {len(se)} secondary eclipses timed')
P_(f'ephemeris: primary BTJD {c[0]:.5f} + {P:.6f} E (+- {eP:.6f} d); primary-time rms {1440*np.std(res):.2f} min')
P_(f'secondary phase {np.median(phs):.5f} (+- {np.std(phs)/np.sqrt(len(phs)):.5f}), so e cos w = {np.pi/2*(np.median(phs) - 0.5):+.4f}')
fold = ((t - c[0])/P + 0.25) % 1 - 0.25
dp = 1 - np.percentile(f[np.abs(fold) < 0.003], 10); ds = 1 - np.percentile(f[np.abs(fold - 0.5) < 0.003], 10)
nb2 = 1000; bb = np.floor((fold + 0.25)*nb2).astype(int); prof = np.bincount(bb, f, nb2)/np.maximum(np.bincount(bb, None, nb2), 1)
xx = (np.arange(nb2) + 0.5)/nb2 - 0.25; inn = (np.abs(xx) < 0.1) & (prof < 0.995) & (np.bincount(bb, None, nb2) > 0)
w14 = np.ptp(xx[inn])
P_(f'depths {1e3*dp:.0f} and {1e3*ds:.0f} ppt; primary eclipse lasts {w14*P*24:.1f} h ({w14:.3f} in phase, where the folded profile is 5 ppt below the top)')

g = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv'); r = g[g.tic == TIC].iloc[0]
Ms = 1.0361e-7*(1 - r.eccentricity**2)**1.5*(r.semi_amplitude_primary + r.semi_amplitude_secondary)**3*r.period
P_(f'Gaia DR3 SB2: P {r.period:.4f} d, e {r.eccentricity:.3f}, K1 {r.semi_amplitude_primary:.1f}, K2 {r.semi_amplitude_secondary:.1f} km/s, '
   f'significance {r.significance:.1f}, goodness of fit {r.goodness_of_fit:.1f}: M sin^3 i = {Ms:.1f} Msun')
MG = r.phot_g_mean_mag + 5 + 5*np.log10(r.parallax/1000)
P_(f'parallax {r.parallax:.3f} mas: M_G {MG:.2f} for the pair before extinction, {MG + 2.5*np.log10(2):.2f} for each of two equal stars')
for M in (4.0, 5.0, 6.0):
    a = (M*(P/365.25)**2)**(1/3)*215.03; K = 2*np.pi*a*6.957e5/(P*86400)
    P_(f'  pair of {M/2:.1f} + {M/2:.1f} Msun at {P:.4f} d: a = {a:.1f} Rsun, K1 + K2 = {K:.0f} km/s (Gaia DR3: '
       f'{r.semi_amplitude_primary + r.semi_amplitude_secondary:.0f})')
e4 = pd.read_csv(os.path.join(HERE, 'dr4-eclipsingbinary-targets.csv')); e4 = e4[e4.tic == TIC].iloc[0]
P_(f'Gaia DR4 EclipsingBinary: P {e4.period:.5f} d, i {e4.inclination:.1f} deg, e {e4.eccentricity:.4f}, G luminosity ratio '
   f'{e4.g_luminosity_ratio:.2f}, mass ratio {e4.mass_ratio:.2f}; minus the TESS period {1440*(e4.period - P):+.2f} min')
d.to_csv(os.path.join(HERE, 'tic143428987-eclipse-times.csv'), index=False, float_format='%.6f')
open(os.path.join(HERE, 'tic143428987-eclipses-output.txt'), 'w').write('\n'.join(OUT) + '\n')
