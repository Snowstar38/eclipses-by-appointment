"""SPOC 2-min target pixel files for the probable rows no other check places.

Of the 28 probable rows with no outside placement (novelty/probable-checks.csv), the ones with SPOC 2-min target pixel
files on MAST's public bucket (sectors 1-110) are read here: A3, R692, R748, R855, R1539, R1560, R1836 (R755's one
file, sector 35, is from before its eclipses switched on). Per sector: quality-0 frames; the SPOC aperture's light
curve sets a time offset (+-0.04 P around the row's ephemeris, deepest box of 0.6 D); in-eclipse frames within 0.3 D
of the eclipse, out-of-eclipse frames 0.75-2.5 D from it. The difference image (out minus in) gives:
  aperture depth and z (per-pixel error from the out-of-eclipse scatter);
  the difference peak and its distance from the target (RA_OBJ/DEC_OBJ through the aperture extension's WCS);
  the 5x5 pixels around the target fitted as a x (out-of-eclipse image) + b: the depth a and the share of the
  difference image that the scaled star image leaves unexplained.
A row is on target when some sector has aperture z >= 5 with the difference peak within 1 px of the target and no
sector has a difference peak at z >= 5 more than 1 px away (the census's rule, `neighbour_census.py`).

Run from the repository root:  python3 reviews/duet-findings/ffi-pixels/tpf_place.py
R692's one eclipse in sector 3 falls mostly in frames SPOC flags (manual exclude, coarse point, desaturation), so it
is also read with those frames in; the verdict uses quality-0 frames only.
Writes ffi-pixels/tpf-place.csv and ffi-pixels/tpf-place-output.txt. Needs numpy, pandas, astropy; network."""
import os, re, urllib.request, tempfile, numpy as np, pandas as pd, warnings
from astropy.io import fits
from astropy.wcs import WCS
warnings.filterwarnings('ignore')
B = 'https://stpubdata.s3.amazonaws.com/'
D = 'reviews/duet-findings/ffi-pixels/'
TMP = os.path.join(tempfile.gettempdir(), 'tpf-place'); os.makedirs(TMP, exist_ok=True)
# row, TIC, P (d), T0 (BTJD), D (d), sectors with 2-min pixels, where the ephemeris comes from
ROWS = [('A3', 85379511, 9.474664, 2372.34929, 1.58/24, [25, 26, 52, 53], 'census-extension-epochs.csv'),
        ('R692', 184398115, 21.07564044, 2122.81975, 6.45/24, [3], 'triples/duration-drift-times.csv'),
        ('R748', 341688154, 58.157443, 1703.35043, 0.1346, [41, 48], 'period-free review, batch03/341688154'),
        ('R855', 271374363, 6.66028, 2235.121321, 0.051, [34], '2026-11-22 eclipse review host-stars.csv'),
        ('R1539', 209135578, 6.373747, 3497.41585, 4.41/24, [54, 80, 81], '2026-11-23 host-stars.csv'),
        ('R1560', 360019254, 2.276173, 2819.70631, 1.36/24, [73, 74, 75, 76, 78, 79, 82, 83], '2026-11-23 host-stars.csv'),
        ('R1836', 262335479, 3.343622, 4179.904383, 3.0/24, [104], '2026-11-24 expanded-search host-stars.csv (D assumed 3 h)')]


def tpfs(tic, sectors):
    t = f'{tic:016d}'; tp = f'{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/'; out = []
    for s in sectors:
        x = urllib.request.urlopen(B + f'?list-type=2&prefix=tess/public/tid/s{s:04d}/{tp}', timeout=40).read().decode()
        out += [k for k in re.findall(r'<Key>([^<]+)</Key>', x) if k.endswith('_tp.fits') and 'fast' not in k]
    return out


def sector_test(k, P, T0, Dd, allow=0):
    p = os.path.join(TMP, k.split('/')[-1])
    if not os.path.exists(p): urllib.request.urlretrieve(B + k, p)
    h = fits.open(p); d = h[1].data; s = h[0].header['SECTOR']
    q = ((d['QUALITY'] & ~allow) == 0) & np.isfinite(d['TIME']); t = d['TIME'][q]; F = d['FLUX'][q]
    ok = np.all(np.isfinite(F), axis=(1, 2)); t, F = t[ok], F[ok]; ap = (h[2].data & 2) > 0
    lc = F[:, ap].sum(1); lc = lc/np.median(lc)
    ph = lambda off: np.abs(((t - T0 - off)/P + 0.5) % 1 - 0.5)*P
    best = (-np.inf, 0.0)
    for off in np.linspace(-0.04*P, 0.04*P, 161):
        x = ph(off); ib = x < 0.3*Dd; ob = (x > 0.75*Dd) & (x < 2.5*Dd)
        if ib.sum() > 10 and ob.sum() > 20:
            dep = np.median(lc[ob]) - np.mean(lc[ib])
            if dep > best[0]: best = (dep, off)
    x = ph(best[1]); ib = x < 0.3*Dd; ob = (x > 0.75*Dd) & (x < 2.5*Dd)
    if ib.sum() <= 10: return dict(sector=s, n_in=int(ib.sum()))
    Fo = F[ob].mean(0); diff = Fo - F[ib].mean(0); sig = F[ob].std(0)*np.sqrt(1/ib.sum() + 1/ob.sum())
    w = WCS(h[2].header); tx, ty = w.all_world2pix([[h[0].header['RA_OBJ'], h[0].header['DEC_OBJ']]], 0)[0]
    yy, xx = np.mgrid[0:F.shape[1], 0:F.shape[2]]
    z = np.where(np.isfinite(diff/sig), diff/sig, -np.inf); pk = np.unravel_index(np.argmax(np.where(np.isfinite(diff), diff, -np.inf)), diff.shape)
    m = (np.abs(yy - round(ty)) <= 2) & (np.abs(xx - round(tx)) <= 2)
    A = np.vstack([Fo[m], np.ones(m.sum())]).T; c, *_ = np.linalg.lstsq(A, diff[m], rcond=None); r = diff[m] - A@c
    return dict(sector=s, n_in=int(ib.sum()), n_ecl=len(np.unique(np.round((t[ib] - T0 - best[1])/P))), offset_h=round(best[1]*24, 2),
                ap_ppt=diff[ap].sum()/Fo[ap].sum()*1e3, ap_z=diff[ap].sum()/np.sqrt((sig[ap]**2).sum()),
                peak_z=float(z[pk]), peak_dist_px=float(np.hypot(pk[1] - tx, pk[0] - ty)),
                local_ppt=c[0]*1e3, local_unexpl=float(np.sqrt((r**2).sum()/(diff[m]**2).sum())))


def main():
    rows, L = [], []
    for rid, tic, P, T0, Dd, secs, src in ROWS:
        for k in tpfs(tic, secs):
            r = sector_test(k, P, T0, Dd); r.update(review_id=rid, tic=tic, frames='quality 0'); rows.append(r)
            if rid == 'R692':   # its eclipse lies in frames flagged manual exclude (128), coarse point (4), desaturation (16)
                r = sector_test(k, P, T0, Dd, allow=128 | 4 | 16); r.update(review_id=rid, tic=tic, frames='quality 0, 4, 16, 128'); rows.append(r)
    df = pd.DataFrame(rows)
    df.to_csv(D + 'tpf-place.csv', index=False, float_format='%.3f')
    for rid, g in df.groupby('review_id', sort=False):
        g = g[g.n_in > 10]; gl = g[g.frames != 'quality 0']; g = g[g.frames == 'quality 0']
        on = ((g.ap_z >= 5) & (g.peak_dist_px <= 1)).any(); off = ((g.peak_z >= 5) & (g.peak_dist_px > 1)).any()
        v = 'on target' if on and not off else ('not placed: a significant difference peak off the target' if off else 'not placed: no sector at z >= 5 on the target')
        L.append(f'{rid}: {v}')
        for r in g.itertuples():
            L.append(f'   s{r.sector}: {r.n_in} frames in {r.n_ecl} eclipses (offset {r.offset_h:+.2f} h); aperture {r.ap_ppt:.2f} ppt (z {r.ap_z:.1f}); '
                     f'difference peak z {r.peak_z:.1f} at {r.peak_dist_px:.2f} px from the target; 5x5: {r.local_ppt:.2f} ppt x the star image, {r.local_unexpl*100:.0f}% unexplained')
        for r in gl.itertuples():
            L.append(f'   s{r.sector} with frames of {r.frames}: {r.n_in} frames (offset {r.offset_h:+.2f} h); aperture {r.ap_ppt:.1f} ppt (z {r.ap_z:.1f}); '
                     f'difference peak at {r.peak_dist_px:.2f} px; 5x5: {r.local_ppt:.1f} ppt x the star image, {r.local_unexpl*100:.0f}% unexplained')
    open(D + 'tpf-place-output.txt', 'w').write('\n'.join(L) + '\n'); print('\n'.join(L))


if __name__ == '__main__':
    main()
