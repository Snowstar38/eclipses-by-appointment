"""R167 (TIC 259853508, 9.283 d; DR4 sky-plane acceleration, entry under Triples): the primary eclipse of sector 111
(2026 December 1, BTJD 4375.24) against the 2019-2026 eclipse times' line, parabola and cubic.
Light: 15 x 15 cutouts of sector 111's single calibrated frames within +-0.8 d of the eclipse (timing/ffi_times.py's
range reads), aperture 1.6 px at tess-point's position refined by a centroid of the pixels within 1.5 px of it (held
at tess-point's position if that moves more than 1.2 px), background the median of pixels 5 px or more away;
barycentric times. Time: ffi_times.py's symmetric profile; also with 1.2- and 2.2-px apertures.
Fits: triples/r069_r167_accel_timing.py's (cycle count, secondary offset, powers of time about J2017.5, errors
above 5 min dropped, its 261-s jitter added in quadrature) on timing/ffi-ltt-2026.csv; each fit's prediction for
this eclipse with its error. Run from the repository root (network; numpy, scipy, pandas, astropy, tess-point).
Writes r167-s111-output.txt."""
import sys, numpy as np, pandas as pd
sys.argv = sys.argv[:1]; sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_times as F
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
t = pd.read_csv('catalogue/systems-table.csv').set_index('row_id').loc['R167']; RA, DEC = t.ra_deg, t.dec_deg
E = pd.read_csv('reviews/duet-findings/timing/ffi-ltt-2026.csv'); d = E[(E.review_id == 'R167') & (E.err_min < 5)].reset_index(drop=True)
T0J = 936.875; YR = 365.25; JIT = 261 / 86400
pri = d[d.kind == 'primary']; P0 = np.polyfit(pri.cycle, pri.t_mid_btjd, 1)[0]
cyc = pri.cycle.values[np.argmax(pri.t_mid_btjd.values)] + round((4375.25 - pri.t_mid_btjd.max()) / P0)
tp = F.t2p([0], [RA], [DEC], trySector=111); cam, ccd, col, row = int(tp[4][0]), int(tp[5][0]), tp[6][0], tp[7][0]
c = F.cutout('R167', 111, cam, ccd, col, row, [(4374.45, 4376.05)], ra=RA, dec=DEC, tag='r167')
tt, bc, im = c['t'], c['bc'], c['im']; o = np.argsort(tt); tt, bc, im = tt[o], bc[o], im[o]
tb = tt - bc + F.bary(tt - bc, RA, DEC)
yy, xx = np.mgrid[:im.shape[1], :im.shape[2]]; med = np.nanmedian(im, 0); x0, y0 = float(c['x']), float(c['y'])
w = np.clip(med - np.median(med), 0, None) * (np.hypot(xx - x0, yy - y0) < 1.5); x, y = (w * xx).sum() / w.sum(), (w * yy).sum() / w.sum()
if np.hypot(x - x0, y - y0) > 1.2: x, y = x0, y0
r = np.hypot(xx - x, yy - y); sub = im - np.median(im[:, r > 5], axis=1)[:, None, None]
P_(f'R167 sector 111 camera {cam} CCD {ccd}: {len(tb)} frames BTJD {tb.min():.3f}-{tb.max():.3f}; aperture {np.hypot(x - x0, y - y0):.2f} px from tess-point; cycle {cyc:.0f}')
meas = {}
for R in (1.2, 1.6, 2.2):
    fl = sub[:, r <= R].sum(1); fl = fl / np.median(fl); ok = np.isfinite(fl)
    p, pe, rms = F.fit_events([(tb[ok], fl[ok])]); meas[R] = (p[2], pe[2])
    P_(f'  aperture {R} px: mid-eclipse BTJD {p[2]:.5f} +- {pe[2] * 1440:.2f} min, depth {p[5] * 1e3:.1f} ppt, rms {rms * 1e3:.2f} ppt')
tm, em = meas[1.6]; spread = np.ptp([v[0] for v in meas.values()]) / 2
em = np.hypot(em, spread)
P_(f'adopted: BTJD {tm:.5f} +- {em * 1440:.2f} min (1.6 px; error with half the aperture spread)')
def fit(dd, s, deg):
    tt_ = dd.t_mid_btjd.values; x_ = (tt_ - T0J) / YR
    cols = [np.ones(len(dd)), dd.cycle.values - d.cycle.values.mean(), (dd.kind == 'secondary').values * 1.0] + [x_ ** k for k in range(2, deg + 1)]
    B = np.column_stack(cols); A = B / s[:, None]; cc, *_ = np.linalg.lstsq(A, tt_ / s, rcond=None); cov = np.linalg.inv(A.T @ A)
    rr = (tt_ - B @ cc) / s; return cc, cov, float(rr @ rr), len(dd) - B.shape[1]
s = np.hypot(d.err_min.values / 1440, JIT)
xs = (tm - T0J) / YR
for deg in (1, 2, 3):
    cc, cov, chi, dof = fit(d, s, deg)
    b = np.array([1, cyc - d.cycle.values.mean(), 0] + [xs ** k for k in range(2, deg + 1)])
    pr = b @ cc; pe_ = np.sqrt(b @ cov @ b); z = (tm - pr) / np.sqrt(pe_ ** 2 + em ** 2 + JIT ** 2)
    P_(f'degree {deg}: chi2 {chi:.1f} for {dof}; predicts {pr:.5f} +- {pe_ * 1440:.1f} min; observed minus predicted {(tm - pr) * 1440:+.1f} min '
       f'({z:+.1f} sigma with the jitter)')
dn = pd.concat([d, pd.DataFrame([dict(review_id='R167', kind='primary', sector=111, cycle=cyc, t_mid_btjd=tm, err_min=em * 1440)])], ignore_index=True)
sn = np.hypot(dn.err_min.values / 1440, JIT)
for deg in (1, 2):
    cc, cov, chi, dof = fit(dn, sn, deg)
    P_(f'with sector 111, degree {deg}: chi2 {chi:.1f} for {dof}' + (f'; curvature {2 * cc[3] * 1440:+.2f} min/yr^2 (+- {2 * np.sqrt(cov[3, 3]) * 1440:.2f})' if deg == 2 else ''))
open('reviews/duet-findings/triples/r167-s111-output.txt', 'w').write('\n'.join(OUT) + '\n')
