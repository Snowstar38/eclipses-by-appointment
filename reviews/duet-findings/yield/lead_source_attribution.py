"""Short-period eclipses at four G 11.5-12 review leads (E024, RS004 and RS020, which the review held on source attribution,
and Z127, which plausible_lead_periodicity.py flags):
the period of the eclipses in QLP, then the star on the pixels that carries them.

1. Period: QLP SAP flux (quality 0) of every sector on the public bucket, detrended with a running median several eclipse
   durations long, points beyond 8 MAD + 4 ppt dropped (ramps and resets; a sector losing a fifth of its points is left out); a box least-squares search for 0.3-15 d on all sectors together (dy = the scatter), then a linear
   ephemeris through the per-sector box times. Odd and even eclipse depths are compared at the best period.
2. Pixels (all three leads): the share of the dip in the target's own 3 x 3 pixels and the offset of the dip's centre.
   PSF attribution (E024 only; the other two sit in fields with a saturated star or a V 9.5 star 1.7 px away, which a
   Gaussian PSF sum does not model): 17 x 17-pixel cutouts of the SPOC FFI cubes (novelty/tess_cube.py) in two sectors, sky removed per cadence
   (20th percentile of the cutout), each pixel detrended as in 1; the depth map is the out-of-eclipse mean minus the
   in-eclipse mean per pixel, with its error from the out-of-eclipse scatter. Every Gaia DR3 neighbour from the review's
   own neighbour list brighter than G 16 (or G 17.5, see BRIGHT) is put on the pixels with tess-point, all shifted by one
   offset within 0.75 px of (0, -1) (tess-point's rows sit one pixel above the cube's on the E024 stars), which with one Gaussian width is fitted to the median image (non-negative PSF amplitudes for every such star and a
   flat sky, grid then refined). The depth map is then fitted
   as a non-negative sum of Gaussian PSFs (the target's fitted width) at those positions; the star that takes the dip is
   the source, and its eclipse depth is its share of the dip over its share of the light (G-band flux ratio to the target,
   scaled by the target's fitted amplitude on the median image).
Run from the repository root: python3 reviews/duet-findings/yield/lead_source_attribution.py
Needs numpy, scipy, pandas, astropy, tess-point; network (QLP files and FFI cube byte ranges from MAST's public bucket).
Writes lead-source-attribution-output.txt here."""
import os, sys, json, glob, urllib.request, numpy as np, pandas as pd
from astropy.io import fits
from astropy.timeseries import BoxLeastSquares
from scipy.ndimage import median_filter
from scipy.optimize import least_squares, nnls
from tess_stars2px import tess_stars2px_function_entry as t2p
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = []
sys.path.insert(0, os.path.join(HERE, '..', 'novelty')); import tess_cube as TC
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)
CACHE = os.path.expanduser('~/.cache/eba-tess/qlp-attrib'); os.makedirs(CACHE, exist_ok=True)
FN = 'reviews/2026-11-05-final-night/'
LEADS = [  # lead, TIC, G, neighbour list, detrend window (d), box durations (d), bright limit for the PSF fit
    ('E024', 433082845, 11.957566, FN + 'fresh500/batch03/433082845/lead-gaia-neighbors.csv', 1.0, [0.06, 0.08, 0.1, 0.12, 0.15], 16.0),
    ('RS004', 97279198, 11.886518, FN + 'reserve500/batch01/97279198/helper-independent-gaia-neighbors.csv', 3.0, [0.3, 0.45, 0.6, 0.75], 17.5),  # sectors 6, 7, 33: the review's ramp-free ones
    ('Z127', 457228352, None, None, 1.0, [0.06, 0.1, 0.15, 0.2], 16.0),  # found by plausible_lead_periodicity.py; no neighbour list
    ('RS020', 467460090, 11.807783, FN + 'reserve500/batch03/467460090/lead-gaia-neighbors.csv', 1.0, [0.06, 0.1, 0.15, 0.2, 0.3], 16.0)]

POPG = {}
for f in glob.glob('reviews/2026-11-05-*/**/population.json', recursive=True):
    for k, v in json.load(open(f))['targets'].items(): POPG.setdefault(k, v['gaia']['phot_g_mean_mag'])

def pos(tic):
    for f in glob.glob('reviews/2026-11-05-*/**/population.json', recursive=True):
        d = json.load(open(f))['targets'].get(str(tic))
        if d: return float(d['gaia']['ra']), float(d['gaia']['dec'])

def qlp(tic, s):
    t = f'{tic:016d}'; k = f'qlp/s{s:04d}/{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/hlsp_qlp_tess_ffi_s{s:04d}-{t}_tess_v01_llc.fits'
    p = os.path.join(CACHE, k.split('/')[-1])
    if not os.path.exists(p):
        try: urllib.request.urlretrieve('https://stpubdata.s3.amazonaws.com/mast/hlsp/' + k, p + '.part'); os.replace(p + '.part', p)
        except Exception: return None
    d = fits.open(p)[1].data
    m = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0) & (d['SAP_FLUX'] > 0)
    t, y = np.array(d['TIME'][m], float), np.array(d['SAP_FLUX'][m], float)
    o = np.argsort(t); return t[o], y[o]/np.median(y) - 1

def detrend(t, y, win):
    k = max(3, int(win/np.median(np.diff(t))) | 1); return y - median_filter(y, k, mode='nearest')

for L, tic, G0, nbf, win, durs, BRIGHT in LEADS:
    ra0, de0 = pos(tic); r = t2p(tic, ra0, de0)
    secs = sorted(set(int(s) for s in r[3]))
    if G0 is None: G0 = float(POPG[str(tic)])
    T, Y, per = [], [], []
    if L == 'RS004': secs = [6, 7, 33]
    for s in secs:
        lc = qlp(tic, s)
        if lc is None or len(lc[0]) < 200: continue
        t, y = lc; yd = detrend(t, y, win)
        mad = 1.4826*np.median(np.abs(yd)); ok = np.abs(yd) < 8*mad + 0.004   # ramps and resets, not eclipses of a few ppt
        if ok.mean() < 0.8: continue                                           # a sector dominated by them is left out
        T.append(t[ok]); Y.append(yd[ok]); per.append(s)
    t = np.concatenate(T); y = np.concatenate(Y); sd = 1.4826*np.median(np.abs(y - np.median(y)))
    b = BoxLeastSquares(t, y, dy=np.full_like(t, sd))
    base = t.max() - t.min()
    Pg = np.exp(np.arange(np.log(max(0.3, 2.5*max(durs))), np.log(15), min(durs)/base/4))
    rr = b.power(Pg, durs, objective='snr'); j = np.argmax(rr.power); P0 = rr.period[j]
    # refine on a fine grid round the peak
    Pf = np.linspace(P0*(1 - 2e-4), P0*(1 + 2e-4), 4001); rf = b.power(Pf, durs, objective='snr'); j = np.argmax(rf.power)
    P, Tc, dur = rf.period[j], rf.transit_time[j], rf.duration[j]
    st = b.compute_stats(P, dur, Tc)
    P_(f'\n{L} TIC {tic} (G {G0:.2f}; Gaia orbit in the review): QLP sectors {per}')
    P_(f'  BLS: P {P:.6f} d, duration {dur*24:.1f} h, depth {1e3*rf.depth[j]:.2f} +- {1e3*rf.depth_err[j]:.2f} ppt, SNR {rf.depth_snr[j]:.0f}; '
       f'odd {1e3*st["depth_odd"][0]:.2f} +- {1e3*st["depth_odd"][1]:.2f}, even {1e3*st["depth_even"][0]:.2f} +- {1e3*st["depth_even"][1]:.2f}, '
       f'half-period {1e3*st["depth_half"][0]:.2f} +- {1e3*st["depth_half"][1]:.2f} ppt')
    # per-sector box times on the fixed period, then a linear ephemeris
    mids = []
    for s, ts, ys in zip(per, T, Y):
        bs = BoxLeastSquares(ts, ys, dy=np.full_like(ts, sd)); n0 = np.round((np.median(ts) - Tc)/P)
        grid = np.linspace(-0.1*P, 0.1*P, 401)
        def dd(d):
            try: return bs.compute_stats(P, dur, Tc + n0*P + d)['depth'][0]
            except ValueError: return -np.inf
        best = max(grid, key=dd)
        if not np.isfinite(dd(best)): continue
        mids.append((s, Tc + n0*P + best, n0))
    n = np.array([m[2] for m in mids]); tt = np.array([m[1] for m in mids])
    A = np.vstack([np.ones_like(n), n]).T; cf, *_ = np.linalg.lstsq(A, tt, rcond=None)
    P_(f'  ephemeris on {len(mids)} sector times: T0 {cf[0]:.4f} BTJD, P {cf[1]:.6f} d over {n.max() - n.min():.0f} cycles; '
       f'residuals {", ".join(f"s{m[0]} {24*(tt[i] - A[i]@cf):+.2f} h" for i, m in enumerate(mids))}')
    Pe, Te = cf[1], cf[0]
    # pixels
    if nbf is None:
        nb = pd.DataFrame(dict(source_id=[0], ra=[ra0], dec=[de0], phot_g_mean_mag=[G0]))
    else: nb = pd.read_csv(nbf); nb = nb[np.isfinite(nb.phot_g_mean_mag)].reset_index(drop=True)
    nb['sep'] = 3600*np.hypot((nb.ra - ra0)*np.cos(np.radians(de0)), nb.dec - de0)
    br = nb[nb.phot_g_mean_mag < BRIGHT]; rb = t2p(br.index.values, br.ra.values, br.dec.values)
    P_(f'  neighbour list: {len(nb)} Gaia DR3 sources to {nb.sep.max():.0f}"; {len(br)} brighter than G {BRIGHT}')
    yy, xx = np.mgrid[:17, :17]; g = lambda p, s: p[0]*np.exp(-((xx - p[1])**2 + (yy - p[2])**2)/(2*s*s))
    votes = {}
    for s in per[:2]:
        i = list(r[3]).index(s); cam, ccd, col, row = int(r[4][i]), int(r[5][i]), float(r[6][i]), float(r[7][i])
        r0, c0 = int(round(row)) - 8, int(round(col)) - 8
        if r0 + 17 > 2048 or r0 < 0 or c0 < 44 or c0 + 17 > 2092:
            P_(f'  s{s}: the star sits at the CCD edge (tess-point row {row:.0f}, column {col:.0f}); its pixels are not used'); continue
        d = TC.cached_cutout(s, cam, ccd, r0, c0, 17, f'attrib{tic}')
        fl = d['flux'].astype(float); tm = (d['TSTART'] + d['TSTOP'])/2
        ok = (d['DQUALITY'] == 0) & np.all(np.isfinite(fl), axis=(0, 1)); fl, tm = fl[:, :, ok], tm[ok]
        fl = fl - np.percentile(fl.reshape(-1, fl.shape[2]), 20, axis=0)
        inb = np.abs((((tm - Te)/Pe + 0.5) % 1 - 0.5)*Pe) < dur/2*0.8
        dep = np.zeros((17, 17)); err = dep.copy()
        for a in range(17):
            for c in range(17):
                yd = detrend(tm, fl[a, c], win); dep[a, c] = yd[~inb].mean() - yd[inb].mean(); err[a, c] = yd[~inb].std()/np.sqrt(inb.sum())
        med = np.median(fl, axis=2); tx, ty = col - c0, row - r0
        # model-free check: the share of the dip (pixels at SNR > 5) inside the 3 x 3 pixels round the brightest pixel within
        # 2 px of the target's position, and how far the dip's flux-weighted centre lies from that pixel
        near = np.hypot(xx - tx, yy - ty) <= 2; ib = np.argmax(np.where(near, med, -np.inf)); py, px = divmod(ib, 17)
        sig5 = (dep/err > 5); dpos = np.where(sig5, dep, 0); core = (np.abs(yy - py) <= 1) & (np.abs(xx - px) <= 1)
        cx_, cy_ = (dpos*xx).sum()/dpos.sum(), (dpos*yy).sum()/dpos.sum()
        P_(f'  s{s}: {sig5.sum()} pixels carry the dip at SNR > 5; the target 3 x 3 core holds {100*dpos[core].sum()/dpos.sum():.0f}% of it; '
           f'its centre is {np.hypot(cx_ - px, cy_ - py):.1f} px ({21*np.hypot(cx_ - px, cy_ - py):.0f}") from the target brightest pixel; '
           f'in-dip loss of the core light {1e3*dep[core].sum()/med[core].sum():.1f} ppt; brightest pixel {med[py, px]:.0f} e/s')
        if L == 'RS020':  # GL Car from the review's own VSX receipt
            rc = json.load(open(FN + 'reserve500/batch03/467460090/lead-central-catalogue-receipts.json'))
            v = next(m for m in rc['receipts']['target-results.json'][0]['catalogues']['vsx']['matches'] if m['Name'] == 'GL Car')
            rg = t2p(1, float(v['RAJ2000']), float(v['DEJ2000'])); ig = list(rg[3]).index(s); gx, gy = rg[6][ig] - c0, rg[7][ig] - r0
            P_(f'    GL Car (VSX {v["Type"]}, P {float(v["Period"]):.6f} d, V {v["max"]}-{v["min"]}, {v["_r"]}" away) falls {np.hypot(gx - tx, gy - ty):.1f} px from the target '
               f'on the pixels; the brightest pixel near the target is {np.hypot(px - gx, py - gy):.1f} px from GL Car and {np.hypot(px - tx, py - ty):.1f} px from the target; '
               f'its median flux {med[py, px]:.0f} e/s')
            if s == per[0]: P_(f'    twice the BLS period, {2*Pe:.6f} d, against VSX {float(v["Period"]):.6f} d')
        if L != 'E024': continue
        # one shift and one PSF width for the whole cutout: the median image fitted as non-negative PSFs at every bright
        # star's tess-point position plus a flat sky, on a grid of shifts (a bright neighbour drags a one-star fit)
        sel = rb[3] == s; ids0 = rb[0][sel]; X0 = rb[6][sel] - c0; Y0 = rb[7][sel] - r0
        inn = (X0 > -3) & (X0 < 19) & (Y0 > -3) & (Y0 < 19); ids0, X0, Y0 = ids0[inn], X0[inn], Y0[inn]
        def medfit(dx, dy, sg):
            B = np.array([np.exp(-((xx - x - dx)**2 + (yy - y_ - dy)**2)/(2*sg*sg)).ravel() for x, y_ in zip(X0, Y0)] + [np.ones(289)]).T
            a, rn = nnls(B, med.ravel()); return rn, a
        best = min(((medfit(dx, dy, sg)[0], dx, dy, sg) for sg in (0.7, 0.85, 1.0, 1.2, 1.4) for dx in np.arange(-0.75, 0.76, 0.25)
                    for dy in np.arange(-1.75, -0.24, 0.25)), key=lambda z: z[0])
        _, dx, dy, sig = best
        for step in (0.1, 0.05):  # refine
            best = min(((medfit(dx + ex, dy + ey, sig + es)[0], dx + ex, dy + ey, sig + es) for ex in (-step, 0, step) for ey in (-step, 0, step)
                        for es in (-step, 0, step)), key=lambda z: z[0]); _, dx, dy, sig = best
        light = medfit(dx, dy, sig)[1][:-1]
        it0 = int(np.argmin(nb.sep.values[ids0])); pt = [light[it0]]
        ids, X, Y_ = ids0, X0 + dx, Y0 + dy
        M = np.array([np.exp(-((xx - x)**2 + (yy - y_)**2)/(2*sig*sig)).ravel()/err.ravel() for x, y_ in zip(X, Y_)]).T
        amp, rn = nnls(M, (dep/err).ravel()); tot = amp.sum()
        it = int(np.argmin(nb.sep.values[ids]))  # the target itself
        at, rt = nnls(M[:, [it]], (dep/err).ravel())
        P_(f'  s{s}: dip map peak SNR {np.max(dep/err):.0f}; target PSF sigma {sig:.2f} px, offset ({dx:+.2f}, {dy:+.2f}) px; '
           f'PSF fit on {len(ids)} stars chi2 {rn**2:.0f}, the target alone {rt**2:.0f} (289 pixels)')
        for k in np.argsort(amp)[::-1][:3]:
            q = nb.loc[ids[k]]; sid = int(nb.source_id.values[ids[k]]); fr = 10**(-0.4*(q.phot_g_mean_mag - G0)); ak, rk = nnls(M[:, [k]], (dep/err).ravel())
            P_(f'    Gaia DR3 {sid} G {q.phot_g_mean_mag:.2f}, {q.sep:.1f}" from the target: {100*amp[k]/tot:.0f}% of the dip, '
               f'an eclipse of {100*amp[k]/pt[0]/fr:.1f}% of its own light; chi2 alone {rk**2:.0f}')
            votes.setdefault(sid, []).append(amp[k]/tot)
    if not votes: continue
    top = max(votes, key=lambda k: sum(votes[k]))
    P_(f'  source: Gaia DR3 {top} ({", ".join(f"{100*v:.0f}%" for v in votes[top])} of the dip in the two sectors)')

open(os.path.join(HERE, 'lead-source-attribution-output.txt'), 'w').write('\n'.join(OUT) + '\n')
