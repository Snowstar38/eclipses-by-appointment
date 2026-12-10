"""A40 (TIC 165541068) in the sector-79 full-frame-image cube, and Gaia DR4's epochs on the DR4 orbit's clock.

QLP has no light curve for A40 to sector 98; tess-point puts it in sector 79 only (camera 1, CCD 4, about 7 px from the
CCD's lower edge) before 2027. An 11 x 11 cube cutout (ffi_wcs position), frames with no quality flag but stray light (bit 2048, which covers the primary's day and the secondary), a 1.6-px aperture less the
median of pixels beyond 4 px, gives the light curve. Each eclipse's difference image (mean of frames up to 0.6 d outside
its half-depth span minus mean of frames inside) is compared with the out-of-eclipse star image: peak and flux-weighted
centroid offsets from the target, and the best scale of the star image. Then Gaia DR4's G/BP/RP epochs of the target
(reviews/2026-12-10-earthshine-run115-asks/ep/4540690625639510528.csv) are put on DR4's AstroSpectroSB1 period
(24.748775 +- 0.000795 d, reviews/2026-12-08-errata-run98-asks/dr4-orbits.csv) from the two TESS eclipses.
Run from the repo root. Writes ffi-pixels/a40-s79-output.txt and ffi-pixels/single-events-a40.csv (the census's
columns, read by novelty/probable_checks.py). Needs numpy, pandas."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/ffi-pixels'); sys.path.insert(0, 'reviews/duet-findings/novelty')
import ffi_wcs as W, tess_cube as TC
D = 'reviews/duet-findings/ffi-pixels/'
RA, DEC = 259.797216, 12.497561
L = []
def p_(s=''): L.append(s); print(s)

(cam, ccd, col, row), = W.locate(79, RA, DEC)
r0, c0 = max(0, int(round(row)) - 5), int(round(col)) - 5
d = TC.cached_cutout(79, cam, ccd, r0, c0, 11, 'A40')
t = 0.5*(d['TSTART'] + d['TSTOP']); q = d.get('DQUALITY', d.get('QUALITY'))
F = d['flux'].astype(float); q = q.astype(int)
ok = ((q & ~2048) == 0) & np.isfinite(F).all(axis=(0, 1))   # bit 2048 (stray light) kept: it flags both eclipses' days
sl = ((q & 2048) > 0)[ok]; t, F = t[ok], F[:, :, ok]
rc = (row - r0, col - c0); yy, xx = np.mgrid[:11, :11]; rr = np.hypot(yy - rc[0], xx - rc[1])
bg = np.median(F[rr >= 4], axis=0); Fb = F - bg
lc = Fb[rr <= 1.6].sum(axis=0); lc = lc/np.median(lc)
p_(f'sector 79 camera {cam} CCD {ccd}: target at column {col:.2f}, row {row:.2f} (0-based); {len(t)} frames with no quality bit but stray light (2048; set on {sl.sum()} of them), BTJD {t.min():.2f}-{t.max():.2f}')

def event(lo, hi, base):
    k = (t > lo) & (t < hi); kb = np.zeros_like(k)
    for a, b in base: kb |= (t > a) & (t < b)
    bl = np.median(lc[kb]); x = t[k]; y = (lc[k]/bl - 1)*1e3
    nb = np.floor((x - x.min())/(0.5/24)).astype(int); xb = np.array([x[nb == i].mean() for i in np.unique(nb)])
    yb = np.array([np.median(y[nb == i]) for i in np.unique(nb)]); dep = np.median(np.sort(yb)[:5])
    ins = xb[yb < dep/2]; a, b = ins.min(), ins.max(); mid = (a + b)/2
    inn = (t > a + 0.05) & (t < b - 0.05); out = kb
    img_o = Fb[:, :, out].mean(axis=2); dimg = img_o - Fb[:, :, inn].mean(axis=2)
    j = np.unravel_index(np.argmax(dimg), dimg.shape)
    w_ = np.clip(dimg, 0, None)*(rr <= 3); cen = ((yy*w_).sum()/w_.sum() - rc[0], (xx*w_).sum()/w_.sum() - rc[1])
    wo = np.clip(img_o, 0, None)*(rr <= 3); ceno = ((yy*wo).sum()/wo.sum() - rc[0], (xx*wo).sum()/wo.sum() - rc[1])
    m3 = rr <= 3; k_ = np.sum(dimg[m3]*img_o[m3])/np.sum(img_o[m3]**2); un = np.sum((dimg[m3] - k_*img_o[m3])**2)/np.sum(dimg[m3]**2)
    noise = np.std(lc[kb])*1e3/np.sqrt(inn.sum())
    fl = sl[k].mean()
    return dict(sl=fl, mid=mid, width_d=b - a, depth_ppt=-dep, z=-dep/noise, peak=(j[0] - rc[0], j[1] - rc[1]), cen=cen, ceno=ceno, scale_ppt=k_*1e3, unexpl=un)

E1 = event(3463.0, 3464.2, [(3462.6, 3463.2), (3463.95, 3464.6)])
E2 = event(3475.6, 3476.8, [(3475.3, 3475.85), (3476.55, 3477.2)])
for nm, e in (('primary', E1), ('secondary', E2)):
    p_(f'{nm}: mid BTJD {e["mid"]:.3f}, half-depth width {e["width_d"]*24:.1f} h, {e["depth_ppt"]:.1f} ppt (z {e["z"]:.0f}); '
       f'difference peak at ({e["peak"][0]:+.2f}, {e["peak"][1]:+.2f}) px (row, col) from the target, centroid ({e["cen"][0]:+.2f}, {e["cen"][1]:+.2f}) '
       f'against the star image\'s ({e["ceno"][0]:+.2f}, {e["ceno"][1]:+.2f}); difference = star image x {e["scale_ppt"]:.1f} ppt, {100*e["unexpl"]:.0f}% unexplained; {100*e["sl"]:.0f}% of its frames carry the stray-light bit')
sep = E2['mid'] - E1['mid']
dr4 = pd.read_csv('reviews/2026-12-08-errata-run98-asks/dr4-orbits.csv', dtype={'dr3_source_id': str}).set_index('row_id').loc['A40']
P, eP, e_dr4 = float(dr4.period), float(dr4.period_error), float(dr4.eccentricity)
p_(f'secondary {sep:.3f} d after primary: phase {sep/P:.4f} on DR4 period, e cos w ~ {np.pi/2*(sep/P - 0.5):.4f} (DR4 e {e_dr4:.4f}, inclination {float(dr4.inclination):.1f} +- {float(dr4.inclination_error):.1f})')
g = pd.read_csv('reviews/2026-12-10-earthshine-run115-asks/ep/4540690625639510528.csv'); g = g[g.g_flux > 0]
tg = g.g_obs_time.values - 1802.5
mm = lambda x: (-2.5*np.log10(x) - np.nanmedian(-2.5*np.log10(x)))*1e3
G, BP, RP = mm(g.g_flux.values), mm(g.bp_flux.values), mm(g.rp_flux.values)
p_(f'Gaia DR4 epochs: {len(tg)}, robust scatter G {1.4826*np.nanmedian(np.abs(G - np.nanmedian(G))):.1f} mmag (photon noise ~0.5); on P = {P:.6f} +- {eP:.6f} d:')
for nm, e in (('primary', E1), ('secondary', E2)):
    dt = (((tg - e['mid'])/P + 0.5) % 1 - 0.5)*P; n = np.round((tg - e['mid'])/P)
    for i in np.where(np.abs(dt) < 0.6)[0]:
        p_(f'   {nm}: BTJD {tg[i]:8.3f}, {dt[i]:+.3f} d from mid (+-{abs(n[i])*eP:.3f}; half-width {e["width_d"]/2:.3f}): G {G[i]:+6.1f}, BP {BP[i]:+6.1f}, RP {RP[i]:+6.1f} mmag')
rows = [dict(sample='cube', review_id='A40', tier='probable', sector=79, eclipse=nm, t_mid=round(e['mid'], 4), D_d=round(e['width_d'], 4),
             tgt_ppt=round(e['depth_ppt'], 2), tgt_err=round(e['depth_ppt']/e['z'], 3), peak_r=round(e['peak'][0], 2),
             peak_c=round(e['peak'][1], 2), peak_dist=round(float(np.hypot(*e['peak'])), 2), star_scale_ppt=round(e['scale_ppt'], 1),
             unexplained=round(e['unexpl'], 3), pix='wcs') for nm, e in (('primary', E1), ('secondary', E2))]
pd.DataFrame(rows).to_csv(D + 'single-events-a40.csv', index=False)
open(D + 'a40-s79-output.txt', 'w').write('\n'.join(L) + '\n')
