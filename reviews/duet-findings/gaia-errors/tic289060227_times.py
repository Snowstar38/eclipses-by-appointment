"""TIC 289060227 (Gaia DR3 1816079783856640000): the catalogue's 2.4232-d eclipsing binary under a Gaia DR3 SB1 at
24.73 d. Gaia DR4's EclipsingBinary solution (gaia-errors/dr4-eclipsingbinary-targets.csv) has the catalogue period;
this times every primary eclipse in QLP sectors 54, 55 and 81 and asks whether light travel on the 24.73-d orbit shows.

Period: phase-dispersion minimum of the fold (500 bins) over 2.4228-2.4236 d. Each primary is timed by shifting the
folded template within +-0.12 d of its predicted time (errors from the curvature of the squared residuals). The times
against a line, a line plus a sinusoid at 24.729 d, and a Lomb-Scargle search of 5-80 d; the light-time half-amplitude
the SB1 predicts if the eclipsing pair is its primary is K1 P sqrt(1 - e^2) / (2 pi c).
Run from the repository root: python3 reviews/duet-findings/gaia-errors/tic289060227_times.py
(writes tic289060227-times.csv, tic289060227-times-both.csv and tic289060227-times-output.txt)."""
import os, urllib.request, numpy as np, pandas as pd
from astropy.io import fits
from astropy.timeseries import LombScargle

HERE = 'reviews/duet-findings/gaia-errors'
TIC = 289060227; SECTORS = [54, 55, 81]
LCD = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'tic289060227'); os.makedirs(LCD, exist_ok=True)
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
grid = np.linspace(2.4228, 2.4236, 1601); P = grid[np.argmin([disp(p) for p in grid])]
T0 = t[np.argmin(f)]
phc = ((t - T0)/P + 0.5) % 1 - 0.5; nb = 600; b = np.floor((phc + 0.5)*nb).astype(int)
tmpl = np.bincount(b, f, nb)/np.maximum(np.bincount(b, None, nb), 1); xg = (np.arange(nb) + 0.5)/nb - 0.5
tm = lambda x: np.interp(x, xg, tmpl, period=1)
dsec = 1 - f[np.abs(np.abs(phc) - 0.5) < 0.02].min()
rows = []
for n in range(int((t.min() - T0)/P) - 1, int((t.max() - T0)/P) + 2):
    tc = T0 + n*P; k = np.abs(t - tc) < 0.12
    if k.sum() < 15: continue
    sh = np.linspace(-0.02, 0.02, 401); c = np.array([np.sum((f[k] - tm((t[k] - tc - s)/P))**2) for s in sh]); j = np.argmin(c)
    if j < 5 or j > 395: continue
    a = np.polyfit(sh[j - 5:j + 6], c[j - 5:j + 6], 2); s0 = -a[1]/(2*a[0])
    sig2 = np.mean((f[k] - tm((t[k] - tc - s0)/P))**2)
    rows.append((n, tc + s0, np.sqrt(2*sig2/(2*a[0])) if a[0] > 0 else np.nan, k.sum()))
d = pd.DataFrame(rows, columns=['E', 'btjd', 'err_d', 'n']).dropna()
A = np.c_[np.ones(len(d)), d.E]; w = 1/d.err_d.values
c, *_ = np.linalg.lstsq(A*w[:, None], d.btjd.values*w, rcond=None)
d['oc_min'] = 1440*(d.btjd - A @ c); e = 1440*d.err_d.values; y = d.oc_min.values; tt = d.btjd.values
P_(f'{len(d)} primary eclipses timed in sectors {SECTORS}; ephemeris BTJD {c[0]:.5f} + {c[1]:.6f} E; depths {1e3*(1 - tmpl.min()):.0f} (folded, 600 bins) and {1e3*dsec:.0f} ppt')
c0 = np.sum((y/e)**2); P_(f'O-C rms {np.std(y):.2f} min, median error {np.median(e):.2f} min; chi2 {c0:.0f} for {len(y) - 2} dof against the line')
def sinfit(Pt):
    B = np.c_[np.ones_like(tt), d.E, np.sin(2*np.pi*tt/Pt), np.cos(2*np.pi*tt/Pt)]
    cc, *_ = np.linalg.lstsq(B/e[:, None], y/e, rcond=None); return np.sum(((y - B @ cc)/e)**2), np.hypot(cc[2], cc[3])
for Pt in (24.729, 18.14):
    c2, amp = sinfit(Pt); P_(f'  plus a sinusoid at {Pt} d: chi2 {c2:.0f}, half-amplitude {amp:.2f} min')
fr, pw = LombScargle(tt, y, e).autopower(minimum_frequency=1/80, maximum_frequency=1/5, samples_per_peak=50)
j = np.argmax(pw); P_(f'  Lomb-Scargle peak over 5-80 d: {1/fr[j]:.2f} d (power {pw[j]:.2f}); power at 24.73 d {np.interp(1/24.729, fr, pw):.2f}')
g = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv'); r = g[g.tic == TIC].iloc[0]
lt = r.semi_amplitude_primary*r.period*86400*np.sqrt(1 - r.eccentricity**2)/(2*np.pi*299792.458)/60
fm = 1.0361e-7*(1 - r.eccentricity**2)**1.5*r.semi_amplitude_primary**3*r.period
P_(f'Gaia DR3 SB1: P {r.period:.3f} +- {r.period_error:.3f} d ({r.period/c[1]:.3f} times the eclipse period), e {r.eccentricity:.2f}, '
   f'K1 {r.semi_amplitude_primary:.1f} km/s, significance {r.significance:.1f}; f(M) {fm:.3f} Msun; light-time half-amplitude {lt:.2f} min')
e4 = pd.read_csv(os.path.join(HERE, 'dr4-eclipsingbinary-targets.csv')); e4 = e4[e4.tic == TIC].iloc[0]
P_(f'Gaia DR4 EclipsingBinary: P {e4.period:.5f} d ({1440*(e4.period - c[1]):+.2f} min from TESS), i {e4.inclination:.1f} deg')
# both kinds of eclipse, two timing windows: the 18-d signal's size and whether the secondaries move with the
# primaries (light travel or a third body) or against them (starspots)
xs = xg[np.abs(np.abs(xg) - 0.5) < 0.15]; xs = xs[np.argmin(np.convolve(tmpl, np.ones(5)/5, 'same')[np.abs(np.abs(xg) - 0.5) < 0.15])]
both = []
for hw in (0.12, 0.15):
    for kind, off in (('pri', 0.0), ('sec', xs)):
        for n in range(-2, 320):
            tc = c[0] + (n + off)*c[1]; k = np.abs(t - tc) < hw
            if k.sum() < 15 or t[k].min() > tc - 0.1 or t[k].max() < tc + 0.1: continue
            sh = np.linspace(-0.03, 0.03, 601); cc = np.array([np.sum((f[k] - tm((t[k] - tc - s_)/P + off))**2) for s_ in sh]); j = np.argmin(cc)
            if j < 6 or j > 594: continue
            a = np.polyfit(sh[j - 6:j + 7], cc[j - 6:j + 7], 2); s0 = -a[1]/(2*a[0]); sig2 = np.mean((f[k] - tm((t[k] - tc - s0)/P + off))**2)
            if a[0] > 0: both.append((hw, kind, n, tc + s0, 1440*s0, 1440*np.sqrt(2*sig2/(2*a[0]))))
B = pd.DataFrame(both, columns=['window_d', 'kind', 'E', 'btjd', 'oc_min', 'err_min'])
for (hw, kind), x in B.groupby(['window_d', 'kind']):
    tt_, y_, e_ = x.btjd.values, x.oc_min.values, x.err_min.values
    M_ = np.c_[np.ones_like(tt_), tt_ - 3000, np.sin(2*np.pi*tt_/18.14), np.cos(2*np.pi*tt_/18.14)]
    q_, *_ = np.linalg.lstsq(M_/e_[:, None], y_/e_, rcond=None)
    P_(f'  window +-{hw} d, {kind} ({len(x)}): O-C rms {np.std(y_ - M_[:, :2] @ q_[:2]):.2f} min, median error {np.median(e_):.2f}; '
       f'18.14-d term {np.hypot(q_[2], q_[3]):.2f} min at phase {np.degrees(np.arctan2(q_[3], q_[2])):.0f} deg')
B.to_csv(os.path.join(HERE, 'tic289060227-times-both.csv'), index=False, float_format='%.6f')
d.to_csv(os.path.join(HERE, 'tic289060227-times.csv'), index=False, float_format='%.6f')
open(os.path.join(HERE, 'tic289060227-times-output.txt'), 'w').write('\n'.join(OUT) + '\n')
