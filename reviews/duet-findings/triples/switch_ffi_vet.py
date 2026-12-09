"""Where the dimming sits, for the rows switch_ffi_2026.py flags: a per-pixel depth map at the row's ephemeris.

Position: ffi_wcs.locate (each cube's own TAN-SIP WCS; 0.1-0.6 px on bright stars), not tess-point. Cutout 21 x 21
pixels; background per cadence the median of the cutout's faintest half; DQUALITY 0; 30-min bins per pixel. For each
predicted eclipse inside the data, every pixel's loss is the mean of the ring 1-2.5 T14 from mid-eclipse minus the mean
of the central half of T14 (mid-eclipse moved by the row's best shift from switch-ffi-2026.csv); losses are averaged
over the eclipses. Reported: the target's depth in a 1.6-px aperture at the WCS position (ppt), the loss-weighted
centroid of positive loss within 4 px of the brightest loss pixel and its offset from the target (px; 21"/px), and
the loss in a 1.6-px aperture at that centroid as a fraction of the light there (ppt).

Run from the repository root:
  python3 reviews/duet-findings/triples/switch_ffi_vet.py ROW:SECTOR [ROW:SECTOR ...]
Appends to switch-ffi-vet.csv and prints one line per row-sector. Needs numpy, pandas; network."""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'novelty')); sys.path.insert(0, os.path.join(HERE, '..', 'ffi-pixels'))
import tess_cube as TC, ffi_wcs as FW
H = 10; SZ = 2 * H + 1


def pixmap(s, ra, dec, P, T0, W, shift):
    loc = FW.locate(s, ra, dec)
    if not loc: return None
    cam, ccd, col, row = loc[0]
    url = f'{TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits'; L = TC.layout(url); T = TC.times(url, L)
    r0, c0 = int(round(row)) - H, int(round(col)) - H
    f, _ = TC.cutout(url, L, r0, c0, SZ)
    t = (T['TSTART'] + T['TSTOP']) / 2; q = T.get('DQUALITY', T.get('QUALITY'))
    ok = (q == 0) & np.isfinite(t) & np.all(np.isfinite(f), axis=(0, 1))
    f, t = f[:, :, ok], t[ok]
    med = np.nanmedian(f, axis=2); faint = med <= np.nanmedian(med)
    f = f - np.nanmedian(f[faint], axis=0)
    b = np.floor((t - t[0]) / (30 / 1440)).astype(int); n = np.bincount(b); k = n > 0
    tb = np.bincount(b, t)[k] / n[k]
    fb = np.stack([np.bincount(b, f[i, j])[k] / n[k] for i in range(SZ) for j in range(SZ)]).reshape(SZ, SZ, -1)
    mids = T0 + shift + P * np.arange(np.ceil((tb.min() - T0) / P), np.floor((tb.max() - T0) / P) + 1)
    loss = []
    for m in mids:
        dt = tb - m; inn = np.abs(dt) < 0.25 * W; ring = (np.abs(dt) > W) & (np.abs(dt) < 2.5 * W)
        if inn.sum() >= 2 and ring.sum() >= 6:
            loss.append(fb[:, :, ring].mean(2) - fb[:, :, inn].mean(2))
    if not loss: return None
    D = np.mean(loss, 0); M = np.median(fb, 2)
    yc, xc = H + (row - round(row)), H + (col - round(col))
    yy, xx = np.mgrid[:SZ, :SZ]
    ap = np.hypot(yy - yc, xx - xc) <= 1.6
    tgt = D[ap].sum() / M[ap].sum() * 1e3
    py, px = np.unravel_index(np.argmax(D), D.shape)
    w = np.where((np.hypot(yy - py, xx - px) <= 4) & (D > 0), D, 0)
    cy, cx = (w * yy).sum() / w.sum(), (w * xx).sum() / w.sum()
    ap2 = np.hypot(yy - cy, xx - cx) <= 1.6
    return dict(sector=s, cam=cam, ccd=ccd, n_ecl=len(loss), tgt_ppt=tgt, off_px=float(np.hypot(cy - yc, cx - xc)),
                dcol=float(cx - xc), drow=float(cy - yc), src_ppt=D[ap2].sum() / M[ap2].sum() * 1e3,
                tgt_flux=float(M[ap].sum()), src_flux=float(M[ap2].sum()))


def main(args):
    sw = pd.read_csv(os.path.join(HERE, 'switch-ffi-2026.csv'))
    cat = pd.read_csv('catalogue/systems-table.csv').set_index('row_id')
    out = os.path.join(HERE, 'switch-ffi-vet.csv')
    for a in args:
        rid, s = a.split(':'); s = int(s)
        x = sw[(sw.row_id == rid) & (sw.sector == s)]
        if len(x): x = x.iloc[0]; P, T0, W = x.P, x.T0, x.T14_h / 24; sh = (x.shift_wide_h if x.depth_wide > x.depth else x.shift_h) / 24
        else:
            x = sw[sw.row_id == rid].iloc[0]; P, T0, W, sh = x.P, x.T0, x.T14_h / 24, 0.
        c = cat.loc[rid]
        try: m = pixmap(s, c.ra_deg, c.dec_deg, P, T0, W, sh)
        except Exception as e: print(rid, s, 'fail', e); continue
        if m is None: print(rid, s, 'no data'); continue
        m = dict(row_id=rid, **m)
        print(f"{rid} s{s}: target {m['tgt_ppt']:.1f} ppt; loss centroid {m['off_px']:.2f} px off "
              f"({m['dcol']:+.2f}, {m['drow']:+.2f}), {m['src_ppt']:.1f} ppt there; {m['n_ecl']} eclipses", flush=True)
        pd.DataFrame([m]).to_csv(out, mode='a', header=not os.path.exists(out), index=False, float_format='%.5g')


if __name__ == '__main__':
    main(sys.argv[1:])
