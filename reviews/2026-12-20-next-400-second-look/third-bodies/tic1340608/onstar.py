"""TIC 1340608: are the eclipses on the star? Per eclipse of sectors 89 and 99 with data on both sides: the mean cube
image 0.10-0.25 d before and after mid-eclipse minus the mean image within 0.03 d of it, fitted over 7 x 7 pixels as
A x (star image) + (dx, dy) . gradient(star image): A is the fractional loss if the missing light has the star's own
image, (dx, dy)/A is how far the missing light sits from the star. The same fit on the bright star about 7 px away
(3 x 3 pixels) measures the pointing change between the two sets of frames and any dip of its own.
Neighbours (reviews/2026-12-20-next-400/placement/field-members.csv): the only Gaia source within 17 arcsec is
G = 17.5 at 2.0 arcsec (0.64 % of the star's light, so at most 6.4 ppt even if it vanished).
Run from the repository root:  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic1340608/onstar.py
Writes onstar-output.txt (print) beside this script."""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cube_lc as C
OUT = []


def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)


ev = pd.read_csv(os.path.join(HERE, 'events.csv')); ev = ev[ev.kind == 'P']
say('sector, mid-time: loss A (ppt, mean over +-0.03 d), offset of the missing light from the star (arcsec, 21 arcsec per pixel), residual rms / noise (e/s);')
say('  comparison star: dip (ppt), pointing change (milli-pixels)')
for s in (89, 99):
    d = C.load(s, pixels=True); g = d['good']; t = d['t']; cb = d['cube']
    for tc in ev[ev.sector == s].t_mid:
        inn = g & (np.abs(t - tc) < 0.03); o1 = g & (t - tc > -0.25) & (t - tc < -0.10); o2 = g & (t - tc > 0.10) & (t - tc < 0.25)
        if o1.sum() < 20 or o2.sum() < 20:
            say(f's{s} {tc:.3f}: data on one side only, not used'); continue
        img = 0.5*(cb[:, :, o1].mean(axis=2) + cb[:, :, o2].mean(axis=2)); dif = img - cb[:, :, inn].mean(axis=2)
        gy, gx = np.gradient(img); res = {}
        for nm, (x0, y0, h) in dict(target=(d['px'], d['py'], 3), comp=(d['qx'], d['qy'], 1)).items():
            sl = (slice(max(y0 - h, 0), y0 + h + 1), slice(max(x0 - h, 0), min(x0 + h + 1, C.SIZE)))
            A = np.c_[img[sl].ravel(), gx[sl].ravel(), gy[sl].ravel()]
            co, *_ = np.linalg.lstsq(A, dif[sl].ravel(), rcond=None); r = dif[sl].ravel() - A @ co
            noise = np.sqrt(cb[:, :, inn].var(axis=2)[sl]/inn.sum()).ravel()
            cv = np.linalg.inv(A.T @ A)*np.mean(noise**2)*1.5
            res[nm] = (co, np.sqrt(np.diag(cv)), np.sqrt(np.mean(r**2)), np.mean(noise))
        a, b = res['target'], res['comp']
        off = 21*np.hypot(a[0][1] - b[0][1], a[0][2] - b[0][2])/a[0][0]; eoff = 21*np.hypot(np.hypot(a[1][1], b[1][1]), np.hypot(a[1][2], b[1][2]))/a[0][0]
        say(f's{s} {tc:.3f}: loss {a[0][0]*1e3:.1f} +- {a[1][0]*1e3:.1f} ppt; missing light {off:.1f} +- {eoff:.1f} arcsec from the star (pointing change removed); residual {a[2]:.2f} / {a[3]:.2f}; '
            f'comparison dip {b[0][0]*1e3:+.2f} +- {b[1][0]*1e3:.2f} ppt, pointing ({b[0][1]*1e3:+.1f}, {b[0][2]*1e3:+.1f}) +- ({b[1][1]*1e3:.1f}, {b[1][2]*1e3:.1f}) mpx')
open(os.path.join(HERE, 'onstar-output.txt'), 'w').write('\n'.join(OUT) + '\n')
