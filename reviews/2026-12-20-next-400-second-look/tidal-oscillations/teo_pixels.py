"""Where on the sky is the oscillation?  Per-pixel amplitude at N/P from the FFI cube, one sector per star.

For the named sector an 11 x 11 pixel cutout is read from the cube (teo_data.cube_lc); the sky (per-frame median of the
faintest third of the cutout) is subtracted; each pixel's series is fitted with a Legendre polynomial per contiguous piece
plus a sinusoid at N / P (adopted period of results.csv). The pixel amplitudes are projected on the phase of
the 3 x 3 aperture's own sinusoid (signed, e/s). Reported: the amplitude-weighted centroid over the 5 x 5 pixels round the
star against the flux-weighted centroid of the median image over the same pixels (offset in arcsec at 21 arcsec/pixel;
error from each pixel's residual amplitude spectrum; where neighbours add flux inside the 5 x 5 the flux centroid is
pulled toward them, so the amplitude centroid is also given against the star's catalogue (WCS) position, good to about
half a pixel, and the 3 x 3 share of the amplitude is compared with the 0.8-0.9 a single star has), the fractional amplitude of the 3 x 3 aperture (ppt, undiluted by
any light-curve pipeline), and the Gaia neighbours of reviews/2026-12-20-next-400/placement/field-members.csv within
63 arcsec with their flux relative to the target (a neighbour of relative flux r must itself vary by A/r to fake an
amplitude A).
Run from the repository root (after teo_fit.py):
  python3 reviews/2026-12-20-next-400-second-look/tidal-oscillations/teo_pixels.py  -> pixels.csv, pixels-output.txt"""
import os, sys, math
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import teo_data as D, teo_fit as F
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SECTOR = {267288588: 100, 302048865: 83, 455246424: 88, 35652883: 110, 348833346: 99, 419196489: 80, 289113974: 109, 85290851: 73}

if __name__ == '__main__':
    res = pd.read_csv(os.path.join(HERE, 'results.csv')).set_index('tic')
    fm = pd.read_csv(os.path.join(ROOT, 'reviews', '2026-12-20-next-400', 'placement', 'field-members.csv'))
    rows = []; out = []
    for tic, s in SECTOR.items():
        N = D.NCLAIM[tic]; f = N/float(res.loc[tic, 'P_adopted'])
        try: c = D.cube_lc(tic, s, pixels=True)
        except Exception as e:
            out.append(f'TIC {tic} s{s}: cube failed {str(e)[:80]}'); continue
        g = c['good']; t = c['t'][g]; cube = c['cube'][:, :, g]; px, py = int(c['px']), int(c['py'])
        if tic in F.ECL:
            e = F.ECL[tic]; ph = ((t - e['T0'])/e['P'] + 0.5) % 1 - 0.5; ph2 = ((t - e['T0'])/e['P'] - e['sec'] + 0.5) % 1 - 0.5
            m = (np.abs(ph)*e['P'] > e['half']) & (np.abs(ph2)*e['P'] > e['half']); t, cube = t[m], cube[:, :, m]
        # drop the first 0.25 d after long gaps and 5-sigma outliers of the aperture series
        ap = cube[py - 1:py + 2, px - 1:px + 2].sum(axis=(0, 1)); m = np.ones(len(t), bool)
        for idx in F.pieces(t, 0.8): m[idx[t[idx] < t[idx[0]] + 0.25]] = False
        t, cube, ap = t[m], cube[:, :, m], ap[m]
        tref = t.mean(); M = np.hstack([F.polycols(t), F.sincols(t, [f], tref)]); npol = M.shape[1] - 2
        ca, r = F.lsq(M, ap); m = np.abs(r) < 5*1.4826*np.median(np.abs(r)); t, cube, ap, M = t[m], cube[:, :, m], ap[m], M[m]
        ca, r = F.lsq(M, ap); A0 = math.hypot(ca[npol], ca[npol + 1]); ph0 = math.atan2(ca[npol + 1], ca[npol]); sA0 = F.noise_amp(t, r, f)
        size = cube.shape[0]; amp = np.zeros((size, size)); quad = np.zeros((size, size)); sig = np.zeros((size, size))
        for j in range(size):
            for i in range(size):
                cc, rr = F.lsq(M, cube[j, i]); a, b = cc[npol], cc[npol + 1]
                amp[j, i] = a*math.cos(ph0) + b*math.sin(ph0); quad[j, i] = -a*math.sin(ph0) + b*math.cos(ph0); sig[j, i] = F.noise_amp(t, rr, f)
        med = np.median(cube, axis=2); yy, xx = np.mgrid[0:size, 0:size]
        w = (abs(xx - px) <= 2) & (abs(yy - py) <= 2)
        ax, ay = (amp*xx)[w].sum()/amp[w].sum(), (amp*yy)[w].sum()/amp[w].sum()
        fx, fy = (med*xx)[w].sum()/med[w].sum(), (med*yy)[w].sum()/med[w].sum()
        ex = math.sqrt((sig[w]**2*(xx[w] - ax)**2).sum())/abs(amp[w].sum()); ey = math.sqrt((sig[w]**2*(yy[w] - ay)**2).sum())/abs(amp[w].sum())
        off = 21*math.hypot(ax - fx, ay - fy); off_e = 21*math.hypot(ex, ey); wx, wy = c['wcs_xy']; offw = 21*math.hypot(ax - wx, ay - wy)
        jmax = np.unravel_index(np.argmax(amp), amp.shape)
        nb = fm[(fm.tic == tic) & (fm.dist_arcsec > 1.0) & (fm.dist_arcsec < 63)].sort_values('relative_g', ascending=False)
        n1 = int((nb.relative_g > 0.01).sum()); top = nb.iloc[0] if len(nb) else None
        frac = 1e3*A0/np.median(ap)
        rows.append(dict(tic=tic, sector=s, f_cd=f, n_frames=len(t), aperture_amp_ppt=frac, aperture_amp_err_ppt=1e3*sA0/np.median(ap),
                         amp_in_3x3_over_5x5=amp[py - 1:py + 2, px - 1:px + 2].sum()/amp[w].sum(), flux_in_3x3_over_5x5=med[py - 1:py + 2, px - 1:px + 2].sum()/med[w].sum(),
                         offset_arcsec=off, offset_err_arcsec=off_e, offset_from_catalogue_position_arcsec=offw, dx_px=ax - fx, dy_px=ay - fy, peak_pixel_is_star=bool(abs(jmax[0] - py) <= 1 and abs(jmax[1] - px) <= 1),
                         quadrature_rms_over_noise=float(np.sqrt(np.mean((quad[w]/sig[w])**2))), neighbours_63as=len(nb), neighbours_over_1pct=n1,
                         brightest_neighbour_sep=float(top.dist_arcsec) if top is not None else np.nan, brightest_neighbour_relflux=float(top.relative_g) if top is not None else np.nan,
                         required_neighbour_amp_ppt=frac/float(top.relative_g) if top is not None and top.relative_g > 0 else np.nan))
        out.append(f"TIC {tic} s{s}: 3x3 amplitude {frac:.2f} +- {1e3*sA0/np.median(ap):.2f} ppt at {f:.5f} c/d; amplitude centroid - flux centroid = ({ax - fx:+.3f}, {ay - fy:+.3f}) px = {off:.1f} +- {off_e:.1f} arcsec ({offw:.1f} arcsec from the star's catalogue position); "
                   f"3x3/5x5 share: amplitude {rows[-1]['amp_in_3x3_over_5x5']:.2f}, flux {rows[-1]['flux_in_3x3_over_5x5']:.2f}; {len(nb)} Gaia neighbours within 63 arcsec, {n1} above 1% of the target"
                   + (f"; brightest at {top.dist_arcsec:.1f} arcsec with {top.relative_g:.3f} of the target's flux (would need {frac/top.relative_g:.0f} ppt itself)" if top is not None else ''))
        out.append('   amplitude map (e/s, 5x5 round the star; rows = CCD rows):')
        for j in range(py - 2, py + 3): out.append('     ' + ' '.join(f'{amp[j, i]:8.2f}' for i in range(px - 2, px + 3)))
        out.append('   median flux (e/s):')
        for j in range(py - 2, py + 3): out.append('     ' + ' '.join(f'{med[j, i]:8.0f}' for i in range(px - 2, px + 3)))
        print('\n'.join(out[-13:]), flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(HERE, 'pixels.csv'), index=False, float_format='%.5g')
    open(os.path.join(HERE, 'pixels-output.txt'), 'w').write('\n'.join(out) + '\n')
