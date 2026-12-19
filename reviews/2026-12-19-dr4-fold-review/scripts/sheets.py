"""Montage sheets of folded light curves (PIL only). sheets.py <outprefix> <tic> ..."""
import sys, json, math
sys.path.insert(0, '/home/user/work')
import numpy as np
from PIL import Image, ImageDraw, ImageFont
RES = '/home/user/data/res'
FONT = ImageFont.load_default()
PW, PH = 390, 150


def sub(d, x0, y0, w, h, ys, col=(20, 20, 20), ylim=None, vline=None, extra=None):
    d.rectangle([x0, y0, x0 + w, y0 + h], outline=(150, 150, 150))
    v = np.array([np.nan if q is None else q for q in ys], float)
    if not np.isfinite(v).any(): return
    lo, hi = ylim if ylim else (np.nanmin(v), np.nanmax(v))
    if hi - lo < 1e-6: hi = lo + 1e-6
    pad = 0.06 * (hi - lo); lo -= pad; hi += pad
    if lo < 1 < hi:
        yy = y0 + h - (1 - lo) / (hi - lo) * h; d.line([x0, yy, x0 + w, yy], fill=(200, 200, 230))
    if vline is not None:
        xx = x0 + vline * w; d.line([xx, y0, xx, y0 + h], fill=(230, 200, 200))
    if extra is not None:
        e = np.array([np.nan if q is None else q for q in extra], float)
        for i, q in enumerate(e):
            if np.isfinite(q):
                xx = x0 + (i + 0.5) / len(e) * w; yy = y0 + h - (min(max(q, lo), hi) - lo) / (hi - lo) * h
                d.point([xx, yy], fill=(120, 170, 255)); d.point([xx + 1, yy], fill=(120, 170, 255))
    for i, q in enumerate(v):
        if np.isfinite(q):
            xx = x0 + (i + 0.5) / len(v) * w; yy = y0 + h - (q - lo) / (hi - lo) * h
            d.ellipse([xx - 1, yy - 1, xx + 1, yy + 1], fill=col)
    d.text((x0 + 2, y0 + h - 11), f'{(1 - lo) * 1e3:.1f}' if lo < 1 else '', fill=(150, 0, 0), font=FONT)


def panel(d, x, y, r, label=''):
    tic = r['tic']
    if r['status'] != 'ok':
        d.text((x + 3, y + 2), f"{label} TIC {tic}  {r['status']}  Plist {r.get('P_list')}", fill=(160, 0, 0), font=FONT)
        if r.get('fold_raw'): sub(d, x + 3, y + 28, 180, PH - 34, r['fold_raw'], col=(0, 90, 200))
        if r.get('fold_full'): sub(d, x + 190, y + 28, 190, PH - 34, r['fold_full'])
        return
    g = r['gaia']; oe = r['odd_even']['sigma']
    sf = r.get('secondary_fit')
    l1 = f"{label} {tic} P{r['P']:.5f} d{r['depth_ppt']:.1f}ppt T{r['T14_h']:.1f}h ev{r['good_events']}/{r['covered_events']} s{len(r['sectors_with_eclipse'])}"
    l2 = f"dP{g.get('dP_sigma', float('nan')):+.1f}s dph{g.get('dphi_' + g.get('conj', 'A'), float('nan')):+.3f}{g.get('conj', '?')} z{g.get('z_est', float('nan')):.1f} rms{r['timing_rms_min']:.1f}m oe{(oe if oe is not None else float('nan')):+.1f}" + (f" sec{sf['depth_ppt']:.1f}@{sf['phase']:.3f}" if sf else '')
    d.text((x + 3, y + 1), l1, fill=(0, 0, 0), font=FONT); d.text((x + 3, y + 13), l2, fill=(0, 0, 120), font=FONT)
    sub(d, x + 3, y + 28, 150, PH - 34, r['fold_full'], extra=None)
    sub(d, x + 158, y + 28, 110, PH - 34, r['fold_prim'], vline=0.5)
    sub(d, x + 273, y + 28, 110, PH - 34, r['fold_sec'], vline=0.5, col=(0, 110, 0))


def sheet(tics, out, ncol=4, nrow=6, labels=None):
    im = Image.new('RGB', (ncol * PW, nrow * PH), (255, 255, 255)); d = ImageDraw.Draw(im)
    for i, t in enumerate(tics[:ncol * nrow]):
        r = json.load(open(f'{RES}/{t}.json'))
        panel(d, (i % ncol) * PW, (i // ncol) * PH, r, labels[i] if labels else str(i + 1))
    im.save(out)


if __name__ == '__main__':
    sheet(sys.argv[2:], sys.argv[1])
