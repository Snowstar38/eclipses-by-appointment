"""Independent look at the staged difference images. NumPy only.

For every imaged sector: fit a round Gaussian to the missing-light image and to the
direct image in a 5 x 5 window (Gauss-Newton), and give the distance of the missing
light from the star's expected position and from the star's own image.

    python placement_look.py <staged-folder> <out.json>
"""
import gzip, json, sys, math
from pathlib import Path
import numpy as np
ROOT = Path(sys.argv[1])
PX = 21.0


def gfit(img, x0, y0):
    ny, nx = img.shape
    ix, iy = int(round(x0)), int(round(y0))
    xs = np.arange(max(ix - 2, 0), min(ix + 3, nx)); ys = np.arange(max(iy - 2, 0), min(iy + 3, ny))
    X, Y = np.meshgrid(xs, ys); Z = img[np.ix_(ys, xs)]
    p = np.array([float(ix), float(iy), float(Z.max()), 0.75, float(np.median(img))])

    def model(p):
        return p[4] + p[2] * np.exp(-((X - p[0]) ** 2 + (Y - p[1]) ** 2) / (2 * p[3] ** 2))
    lam = 1e-2
    chi = ((Z - model(p)) ** 2).sum()
    for _ in range(60):
        J = np.empty((Z.size, 5)); m0 = model(p).ravel()
        for k in range(5):
            h = 1e-4 * max(abs(p[k]), 1); q = p.copy(); q[k] += h
            J[:, k] = (model(q).ravel() - m0) / h
        r = (Z.ravel() - m0)
        A = J.T @ J; g = J.T @ r
        try:
            step = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-12), g)
        except np.linalg.LinAlgError:
            break
        q = p + step; q[3] = float(np.clip(abs(q[3]), 0.35, 2.5))
        c2 = ((Z - model(q)) ** 2).sum()
        if c2 < chi:
            p, chi, lam = q, c2, lam / 3
            if np.abs(step[:2]).max() < 1e-4:
                break
        else:
            lam *= 5
            if lam > 1e6:
                break
    return p


out = {}
with gzip.open(ROOT / 'placement' / 'images.jsonl.gz', 'rt') as f:
    for line in f:
        d = json.loads(line); rows = []
        for s in d['sectors']:
            try:
                diff = np.array(s['diff'], float); direct = np.array(s['direct'], float); noise = np.array(s['noise'], float)
                ex, ey = s['expected_xy']
                # peak of the missing light anywhere in the cutout, by significance
                sn = diff / np.where(noise > 0, noise, np.inf)
                sn[~np.isfinite(sn)] = 0
                py, px = np.unravel_index(np.argmax(sn), sn.shape)
                # significance at the star's own pixel
                tx, ty = int(round(ex)), int(round(ey))
                tsn = float(sn[ty, tx]) if 0 <= ty < sn.shape[0] and 0 <= tx < sn.shape[1] else None
                pd = gfit(diff, px, py)
                pt = gfit(direct, ex, ey)
                off_exp = math.hypot(pd[0] - ex, pd[1] - ey) * PX
                off_dir = math.hypot(pd[0] - pt[0], pd[1] - pt[1]) * PX
                star_exp = math.hypot(pt[0] - ex, pt[1] - ey) * PX
                if max(off_exp, off_dir, star_exp) > 120:
                    raise ValueError('Gaussian fit left the cutout')
                rows.append(dict(sector=s['sector'], clipped=bool(s.get('clipped', False)), n_events=s.get('n_events_imaged'), peak_sn=float(sn[py, px]), star_pixel_sn=tsn,
                                 peak_px_from_star=float(math.hypot(px - ex, py - ey)), off_expected_as=off_exp, off_image_as=off_dir, star_image_from_expected_as=star_exp,
                                 ap_depth_ppt=s.get('ap_depth_ppt'), ap_edepth_ppt=s.get('ap_edepth_ppt'), flux_frac=float(pd[2] / pt[2]) if pt[2] > 0 else None))
            except Exception as ex_:
                rows.append(dict(sector=s.get('sector'), error=repr(ex_)))
        out[d['tic']] = rows
json.dump(out, open(sys.argv[2], 'w'))
print(len(out), sum(len(v) for v in out.values()), sum('error' in r for v in out.values() for r in v))
