"""Primary-to-secondary eclipse interval of A151 and A47 in every TESS sector, from SPOC full-frame-image
cutouts (timing/ffi_times.py), so that 2025-26 sectors (FFI only) join the earlier ones on one homogeneous set of
times. Per sector and eclipse kind, a symmetric profile (shape shared by the sector's eclipses of that kind) is
fitted to each eclipse; O-C is taken against the CHECKCARD ephemeris (primary) and the same ephemeris shifted by
the secondary phase of timing/apsidal-measure-output.txt. For each sector with both kinds, (secondary O-C) -
(primary O-C) is the shift of the secondary within the orbit; a weighted linear fit against time, with a scatter
term added until reduced chi2 is 1, gives the drift (min per year) and P_sec - P_prim. Compared with the
apsidal forecast (timing/apsidal-forecast.csv: GR plus tides over 2019.5-2028.5) and with the light-curve
measurement in timing/apsidal-measure.csv. Run from the repository root (network; tess-point)."""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
import ffi_times as F
T = 'reviews/duet-findings/timing/'
# id: (P, T0 from CHECKCARD.csv, secondary phase, half-window d, sectors). A44's secondary (S/N 29) is too weak to time in FFIs;
# A151's 30-min sectors 10-11 are left out because its 1.5% grazing eclipse cannot be timed at that cadence.
SYS = {'A151': (3.9158631, 3200.00630, 0.5575, 0.25, [37, 38, 64, 99, 100]),
       'A47': (24.10512, 1357.74508, 0.3850, 0.8, [2, 29, 69, 96, 106])}
fc = pd.read_csv(T + 'apsidal-forecast.csv').set_index('review_id')
ms = pd.read_csv(T + 'apsidal-measure.csv').set_index('review_id')
coords = pd.read_csv('overview/systems.csv').set_index('review_id')
rows, out = [], []
from scipy.optimize import least_squares


def fit_fixed(ev, d, G, texp):
    """per-event t0, baseline and depth with the eclipse shape fixed (from the 200-s sectors), averaged over the exposure"""
    off = (np.arange(9) - 4) / 9 * texp
    def res(q):
        return np.concatenate([np.mean([F.prof(q[4 * i:4 * i + 4], t + o, d, G) for o in off], 0) - f for i, (t, f) in enumerate(ev)])
    q0 = [v for t, f in ev for v in (t[np.argmin(f)], 1.0, 0.0, 1 - f.min())]
    r = least_squares(res, q0, x_scale='jac'); s2 = np.sum(r.fun ** 2) / (len(r.fun) - len(q0))
    return np.r_[d, G, r.x], np.r_[0, 0, np.sqrt(np.diag(np.linalg.pinv(r.jac.T @ r.jac) * s2))], np.sqrt(s2)


def say(x):
    out.append(x); print(x, flush=True)


for rid in (sys.argv[1:] or SYS):
    P, T0, ph, hw, secs = SYS[rid]; ra, dec = coords.loc[rid, 'ra_deg'], coords.loc[rid, 'dec_deg']
    tp = F.t2p(0, ra, dec); pos = {int(s): (int(c), int(k), cp, rp) for s, c, k, cp, rp in zip(tp[3], tp[4], tp[5], tp[6], tp[7])}
    say(f'{rid}: P {P} d, secondary phase {ph}; sectors {secs}')
    per = []; shape = {}
    for sec in sorted(secs, key=lambda q: q < 56):      # 200-s sectors first: they fix the shape for the coarser ones
        if sec not in pos:
            say(f'   s{sec}: not on silicon'); continue
        cam, ccd, cp, rp = pos[sec]
        L = F.listing(sec, cam, ccd)
        if not L:
            say(f'   s{sec}: no FFIs on the bucket'); continue
        lo, hi = F.ftime(L[0]) - 1, F.ftime(L[-1]) + 1
        E = np.arange(np.floor((lo - T0) / P) - 1, np.ceil((hi - T0) / P) + 1)
        cen = {'pri': T0 + P * E, 'sec': T0 + P * (E + ph)}
        wins = [(c - hw, c + hw) for k in cen for c in cen[k] if lo < c < hi]
        d = F.cutout(rid, sec, cam, ccd, cp, rp, wins, H=7, ra=ra, dec=dec, tag='-aps')
        t, bc, fl = F.photometry(d); tsc = t - bc; tb = tsc + F.bary(tsc, ra, dec)
        cad = np.median(np.diff(tsc)) * 86400; need = 0.5 * 2 * hw * 86400 / cad
        res = {}
        for kind, cc in cen.items():
            ev, ce = [], []
            for e, c in zip(E, cc):
                m = np.abs(tb - c) < hw
                if m.sum() < need: continue
                ev.append((tb[m], fl[m])); ce.append(c)
            if not ev: continue
            for _ in range(3):
                if cad < 300:
                    p, pe, rms = F.fit_events(ev); shape.setdefault(kind, []).append((p[0], p[1]))
                else:
                    dG = np.median(np.array(shape[kind]), 0); p, pe, rms = fit_fixed(ev, dG[0], dG[1], cad / 86400)
                good = [i for i, (tt, _) in enumerate(ev) if np.sum((tt > p[2 + 4 * i] - 2 * p[0]) & (tt < p[2 + 4 * i])) >= 3
                        and np.sum((tt < p[2 + 4 * i] + 2 * p[0]) & (tt > p[2 + 4 * i])) >= 3 and pe[2 + 4 * i] < 5 * np.median(pe[2::4])
                        and abs(p[2 + 4 * i] - ce[i]) < 0.5 * hw and p[5 + 4 * i] > 0]
                if len(good) == len(ev) or not good: break
                ev = [ev[i] for i in good]; ce = [ce[i] for i in good]
            if not good: continue
            oc = np.array([(p[2 + 4 * i] - ce[i]) * 1440 for i in range(len(ev))]); er = np.array([pe[2 + 4 * i] * 1440 for i in range(len(ev))])
            w = 1 / er ** 2; mo = np.sum(w * oc) / w.sum(); me = 1 / np.sqrt(w.sum())
            if len(oc) > 1:
                me *= max(1, np.sqrt(np.sum(w * (oc - mo) ** 2) / (len(oc) - 1)))
            res[kind] = (mo, me, len(oc), np.mean([p[5 + 4 * i] for i in range(len(ev))]))
            for i in range(len(ev)):
                rows.append(dict(rid=rid, sector=sec, kind=kind, t_mid_btjd=round(p[2 + 4 * i], 6), err_s=round(pe[2 + 4 * i] * 86400, 1),
                                 oc_min=round(oc[i], 3), depth=round(p[5 + 4 * i], 4)))
        txt = '; '.join(f'{k} {v[2]} eclipses O-C {v[0]:+.2f} +- {v[1]:.2f} min, depth {v[3] * 1e3:.0f} ppt' for k, v in res.items())
        say(f'   s{sec} ({cad:.0f}-s frames): {txt}')
        if 'pri' in res and 'sec' in res:
            per.append((np.median(tb), res['sec'][0] - res['pri'][0], np.hypot(res['sec'][1], res['pri'][1]), sec))
    if len(per) < 3:
        say(f'   {len(per)} sectors with both eclipses: no drift fit'); continue
    per.sort(); t, dd, e, ss = map(np.array, zip(*per))
    say('   secondary minus primary by sector (min): ' + ', '.join(f's{s} {x:+.2f}±{y:.2f}' for s, x, y in zip(ss, dd, e)))

    def fit(j):
        w = 1 / (e ** 2 + j ** 2); A = np.vstack([np.ones_like(t), (t - t.mean()) / 365.25]).T
        C = np.linalg.inv(A.T @ (A * w[:, None])); c = C @ (A.T @ (w * dd)); return c, np.sqrt(np.diag(C)), float(np.sum(w * (dd - A @ c) ** 2))
    j = 0.0; c, ce, chi = fit(0)
    if chi > len(t) - 2:
        lo_, hi_ = 0.0, 60.0
        for _ in range(60):
            j = 0.5 * (lo_ + hi_); lo_, hi_ = (j, hi_) if fit(j)[2] > len(t) - 2 else (lo_, j)
        c, ce, chi = fit(j)
    f = fc.loc[rid]; lo_hi = [float(x) / 9 for x in str(f.range_k2_min).split('-')]
    prev = f'; light curves gave {ms.loc[rid, "drift_min_per_yr"]:+.3f} ± {ms.loc[rid, "drift_err"]:.3f}' if rid in ms.index else ''
    say(f'   drift {c[1]:+.3f} ± {ce[1]:.3f} min/yr (scatter term {j:.2f} min, chi2 without it {fit(0)[2]:.1f} for {len(t) - 2}; {len(t)} sectors over '
        f'{np.ptp(t) / 365.25:.1f} yr), {c[1] * 60 * P / 365.25:+.3f} ± {ce[1] * 60 * P / 365.25:.3f} s per cycle; forecast |{f.interval_change_2019_2028_min / 9:.2f}| '
        f'min/yr ({lo_hi[0]:.2f}-{lo_hi[1]:.2f}), GR alone {f.gr_only_min / 9:.2f}{prev}')
pd.DataFrame(rows).to_csv(T + 'ffi-apsidal-times.csv', index=False)
if not sys.argv[1:]:
    open(T + 'ffi-apsidal-output.txt', 'w').write('\n'.join(out) + '\n')
