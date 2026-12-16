"""R1873 (TIC 242412119): size of the template-centre error in its published epoch, on the vetting
agent's own TESScut cutouts. Builds the folded template on the published ephemeris and reports the
mirror-symmetry centre (r2lib.template_centre), which is the offset an uncentred template passes on to
the fitted epoch; then refits the per-event times with the centred template."""
import glob, os, re, sys
import numpy as np
sys.path.insert(0, 'C:/Home/Opus 5.5/made/dr4-pervet-dec13/kit')
import r2lib
from astropy.io import fits
from astropy.wcs import WCS
D = 'C:/Home/sky/data/dr4-chunk2-pervet/242412119'
RA, DEC = None, None
import csv
for r in csv.DictReader(open('C:/Home/tmp/eba-clone/reviews/2026-12-06-dr4-orbit-fold/host-stars.csv', encoding='utf-8')):
    if r['tic'] == '242412119':
        P, T0, RA, DEC = float(r['period_days']), float(r['epoch_btjd']), float(r['ra_deg']), float(r['dec_deg'])

def load_cut_local(tic, s):
    h = fits.open(f'{D}/tc_{tic}_s{s:03d}.fits'); d = h[1].data
    t = np.array(d['TIME'], float); fl = np.array(d['FLUX'], float); q = np.array(d['QUALITY'])
    ok = np.isfinite(t) & (q == 0) & np.all(np.isfinite(fl.reshape(len(t), -1)), axis=1)
    return t[ok], fl[ok], WCS(h[2].header)
r2lib.load_cut = load_cut_local
secs = sorted(int(re.search(r'_s(\d+)\.fits', f).group(1)) for f in glob.glob(f'{D}/tc_242412119_s*.fits'))
T, F, S = [], [], []
for s in secs:
    t, f, nap = r2lib.sector_lc('242412119', s, RA, DEC)
    T.append(t); F.append(f); S.append(np.full(len(t), s)); print(f's{s}: {len(t)} pts, {nap} px')
T, F, S = np.concatenate(T), np.concatenate(F), np.concatenate(S)
dur = 1.015; hw = dur / 2
for win in (3.0, 4.0, 6.0):
    mask = np.abs(r2lib.phase(T, T0, P) * P) < 0.75 * dur
    FD = np.concatenate([r2lib.detrend(T[S == s], F[S == s], mask[S == s], win=win) for s in secs])
    c, y = r2lib.template(T, FD, T0, P, hw, recentre=False)
    off = r2lib.template_centre(c, y, hw)
    tc, ty = r2lib.template(T, FD, T0, P, hw, recentre=True)
    ev = r2lib.event_times(T, FD, T0, P, hw, tc, ty)
    n = np.array([e['n'] for e in ev]); t = np.array([e['t'] for e in ev])
    A = np.vstack([np.ones_like(n), n]).T
    sol, *_ = np.linalg.lstsq(A, t, rcond=None)
    oc = (t - A @ sol) * 1440
    print(f'win {win}: template centre {off*1440:+.1f} min; {len(ev)} events, refit T0 {sol[0]:.5f} ({(sol[0]-T0)*1440:+.1f} min), '
          f'P {sol[1]:.6f}, O-C rms {oc.std():.1f} min; per event ' + ' '.join(f'{int(a)}:{b:+.0f}' for a, b in zip(n, oc)))

# Second method: symmetric trapezoid with a free centre (as recheck.py), per season, on the win-3 light curve.
from scipy.optimize import least_squares
def model(p, dt):
    Dp, t14, t23, t0, L, s = p
    a = np.abs(dt - t0); ramp = max(1e-6, (t14 - t23) / 2)
    yy = np.where(a < t23 / 2, Dp, np.where(a < t14 / 2, Dp * (t14 / 2 - a) / ramp, 0))
    return (L + s * dt) * (1 - yy)
mask = np.abs(r2lib.phase(T, T0, P) * P) < 0.75 * dur
FD = np.concatenate([r2lib.detrend(T[S == s], F[S == s], mask[S == s], win=3.0) for s in secs])
cyc = np.round((T - T0) / P); dt = T - T0 - cyc * P
for lab, sel in (('s11+s38', S < 60), ('s101+s102', S > 60), ('all', S > 0)):
    k = sel & (np.abs(dt) < 1.5 * dur)
    best = None
    for t0 in (-0.03, 0.0, 0.03):
        r = least_squares(lambda p: model(p, dt[k]) - FD[k], [0.05, dur, 0.3 * dur, t0, 1, 0],
                          bounds=([0, 0.3 * dur, 0, -0.3 * dur, 0.8, -1], [0.9, 3 * dur, 3 * dur, 0.3 * dur, 1.2, 1]))
        if best is None or r.cost < best.cost: best = r
    print(f'trapezoid {lab:10s}: centre {best.x[3]*1440:+.1f} min, depth {best.x[0]*1e3:.1f} ppt, T14 {best.x[1]*24:.1f} h, T23 {best.x[2]*24:.1f} h')

# Corrected ephemeris: centred-template event times (win 3, the window whose O-C rms is lowest),
# weighted linear fit with errors scaled by sqrt(chi2r).
mask = np.abs(r2lib.phase(T, T0, P) * P) < 0.75 * dur
FD = np.concatenate([r2lib.detrend(T[S == s], F[S == s], mask[S == s], win=3.0) for s in secs])
tc, ty = r2lib.template(T, FD, T0, P, hw, recentre=True)
ev = r2lib.event_times(T, FD, T0, P, hw, tc, ty)
n = np.array([e['n'] for e in ev], float); t = np.array([e['t'] for e in ev]); s = np.array([e['et'] for e in ev])
A = np.vstack([np.ones_like(n), n]).T; w = 1 / s ** 2
cov = np.linalg.inv(A.T @ (A * w[:, None])); sol = cov @ (A.T @ (w * t))
chi2r = float(np.sum(w * (t - A @ sol) ** 2) / (len(t) - 2)); cov *= max(1, chi2r)
e0, ep = np.sqrt(np.diag(cov))
print(f'corrected: T0 BTJD {sol[0]:.5f} +- {e0:.5f} ({(sol[0]-T0)*1440:+.1f} +- {e0*1440:.1f} min), P {sol[1]:.6f} +- {ep:.6f} d, chi2r {chi2r:.1f}, n {len(t)}')
