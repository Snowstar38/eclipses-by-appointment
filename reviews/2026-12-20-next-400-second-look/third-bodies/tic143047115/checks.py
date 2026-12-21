"""TIC 143047115: two checks on measure.py.
(1) On the star: per eclipse, the difference image (out-of-eclipse minus in-eclipse mean of the cutout) and its centroid
    against the star and the equal-brightness neighbour 74 arcsec (3.5 px) away; and the same dip fit on the neighbour's
    own 3x3 aperture (should be zero).
(2) Second method for times and depths: Astra's packed QLP curve (reviews/2026-12-20-next-400/curves/17.npz, clock
    corrected, QLP's own aperture and background) fitted with the same raised-cosine dip (quadratic baseline, +-1.0 d),
    against the cube values in events.csv.
Run from the repository root: python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic143047115/checks.py
Writes checks.json."""
import os, sys, csv, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import measure as M
ev = list(csv.DictReader(open(os.path.join(HERE, 'events.csv')))); out = dict(on_star=[], qlp=[])
for s in (36, 63, 100):
    z = M.cutout(s); c = z['flux'].astype(float); t = z['t']; ok = (z['q'] == 0) & np.isfinite(c).all(axis=(0, 1))
    med = np.median(c[:, :, ok], axis=2); faint = med <= np.percentile(med, 25); cb = c - np.median(c[faint], axis=0)[None, None, :]
    cu = M.curves(s); fit = cu['fit']
    for r in ev:
        if int(r['sector']) != s: continue
        tc = float(r['t_mid']); T = float(r['T14_h']) / 24
        i_in = ok & (np.abs(t - tc) < 0.2 * T); i_out = ok & (np.abs(t - tc) > 0.6 * T) & (np.abs(t - tc) < 0.6 * T + 0.5)
        D = (cb[:, :, i_out & (t < tc)].mean(axis=2) + cb[:, :, i_out & (t > tc)].mean(axis=2)) / 2 - cb[:, :, i_in].mean(axis=2)
        noise = cb[:, :, i_out].std(axis=2) * np.sqrt(1 / i_in.sum() + 1 / i_out.sum())
        yy, xx = np.mgrid[0:25, 0:25]
        def flux_at(x0, y0):
            m = (np.abs(xx - round(x0)) <= 1) & (np.abs(yy - round(y0)) <= 1); return D[m].sum(), np.sqrt((noise[m] ** 2).sum())
        ft, et = flux_at(fit['x_t'], fit['y_t']); fn, en = flux_at(fit['x_n'], fit['y_n'])
        m = (np.abs(xx - fit['x_t']) <= 2.5) & (np.abs(yy - fit['y_t']) <= 2.5) & (D > 0)
        cx, cy = (D[m] * xx[m]).sum() / D[m].sum(), (D[m] * yy[m]).sum() / D[m].sum()
        w = np.abs(cu['t'] - tc) < 1.0
        rn = M.fit_event(cu['t'][w], cu['fn'][w] / cu['mfn'], tc, 2, None, tcs=np.array([tc]), fixT=T)
        out['on_star'].append(dict(sector=s, cycle=int(r['cycle']), missing_light_3x3_on_star_e_per_s=round(float(ft), 1), err=round(float(et), 1), on_neighbour=round(float(fn), 1), err_n=round(float(en), 1),
                                   centroid_offset_from_star_px=[round(float(cx - fit['x_t']), 2), round(float(cy - fit['y_t']), 2)], neighbour_offset_px=[round(fit['x_n'] - fit['x_t'], 2), round(fit['y_n'] - fit['y_t'], 2)],
                                   dip_on_neighbour_aperture_ppt=round(float(rn['D'] * 1e3), 2), dip_err=round(float(rn['D_err'] * 1e3), 2)))
        print(out['on_star'][-1], flush=True)
zq = np.load(os.path.join(HERE, '..', '..', '..', '2026-12-20-next-400', 'curves', '17.npz'), allow_pickle=True)
t, f, sec = zq['143047115_t'], zq['143047115_f'], zq['143047115_s']
for r in ev:
    tc = float(r['t_mid']); w = (np.abs(t - tc) < 1.0) & np.isfinite(f)
    if w.sum() < 100 or (np.abs(t[w] - tc) < 0.1).sum() < 10:
        out['qlp'].append(dict(sector=int(r['sector']), cycle=int(r['cycle']), note='not in the packed QLP curve')); continue
    tt, ff = t[w], f[w]
    if np.median(np.diff(tt)) * 1440 < 5:
        k = np.floor((tt - tt[0]) / (600 / 86400)).astype(int); u, inv, cnt = np.unique(k, return_inverse=True, return_counts=True); tt = np.bincount(inv, tt) / cnt; ff = np.bincount(inv, ff) / cnt
    q = M.fit_event(tt, ff / np.median(ff), tc, 2)
    out['qlp'].append(dict(sector=int(r['sector']), cycle=int(r['cycle']), qlp_t_mid=round(float(q['tc']), 5), qlp_minus_cube_min=round(float((q['tc'] - tc) * 1440), 1), qlp_t_err_min=round(float(q['tc_err'] * 1440), 1),
                           qlp_depth_ppt=round(float(q['D'] * 1e3), 2), cube_depth_ppt=float(r['depth_ppt']), qlp_over_cube=round(float(q['D'] * 1e3 / float(r['depth_ppt'])), 2), qlp_T14_h=round(float(q['T14'] * 24), 2), cube_T14_h=float(r['T14_h'])))
    print(out['qlp'][-1], flush=True)
json.dump(out, open(os.path.join(HERE, 'checks.json'), 'w'), indent=1)
