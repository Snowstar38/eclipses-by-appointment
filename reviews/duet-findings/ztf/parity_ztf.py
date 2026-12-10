"""P or 2P for the nine host rows whose TESS eclipses all fall on one parity (host-table/half_period_check.py: R1022,
R1030, R1034, R1090, R1703, R1723, R1727, R1735, R1757). If the tabled period P is right, the eclipse comes every P; if
the true period is 2P with one eclipse per orbit, half the predicted eclipses are missing.

TESS's one-parity eclipses do not carry the period across ZTF's 2018-2025 span to the eclipse duration, so ZTF finds
its own ephemeris. For each row: ZTF DR23 light of the target (ztf_unseen_epoch.ztf_target: g and r, season-normalised;
None when no ZTF source within 2" has 20 points, as for stars ZTF saturates or does not reach), D the review sheet's
primary duration (catalogue/systems-table.csv). A box of width 0.8 D is scanned over periods within +-0.5% of 2P
(steps that move the last cycle by D/4) and phases (steps of D/4); the statistic is the mean drop of the points in the
box against the median of all points, over its error from the light's robust scatter, with at least 4 points in the box
(the free scan). Its box is checked against the TESS eclipse times (half-period-epochs.csv), and the verdict comes from
the locked scan: box 1 held on the first TESS eclipse, periods that keep every TESS eclipse within D/4 of a box-1 time,
the one with box 1 deepest in sigma (at least 3 points); the box half an orbit later is read at that period. Verdict: P when the second box drops by
at least half the first at 3 sigma or more and under 1% of the random-phase boxes drop as far; 2P when the first is at 8 sigma or more with 4 or more points in each box
and the second drops by under a quarter of the first; untested otherwise.
The 2026 full-frame images (ffi-pixels/ffi-events.csv, the cube census at the review ephemerides) are read the same
way: each 2026 event's cycle count from the first TESS eclipse, and its depth and z.
Run from the repository root: python3 reviews/duet-findings/ztf/parity_ztf.py > reviews/duet-findings/ztf/parity-ztf-output.txt
Writes reviews/duet-findings/ztf/parity-ztf.csv."""
import importlib.util, sys, math
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location('ue', 'reviews/duet-findings/ztf/ztf_unseen_epoch.py')
ue = importlib.util.module_from_spec(spec); a = sys.argv; sys.argv = ['x']; spec.loader.exec_module(ue); sys.argv = a

ROWS = ['R1022', 'R1030', 'R1034', 'R1090', 'R1703', 'R1723', 'R1727', 'R1735', 'R1757']


def boxes(t, y, P, w, step):
    """Mean drop and point count of a box of width w centred at every phase step, for period P."""
    ph = np.mod(t, P); o = np.argsort(ph); ph, yy = ph[o], y[o]
    ph3 = np.concatenate([ph - P, ph, ph + P]); y3 = np.concatenate([yy, yy, yy]); cs = np.concatenate([[0], np.cumsum(y3)])
    c = np.arange(0, P, step)
    lo = np.searchsorted(ph3, c - w / 2); hi = np.searchsorted(ph3, c + w / 2)
    n = hi - lo; s = cs[hi] - cs[lo]
    with np.errstate(invalid='ignore', divide='ignore'): m = -s / n
    return c, m, n


def at(t, y, P, c, w):
    x = np.abs(np.mod(t - c + P / 2, P) - P / 2) < w / 2
    return (-float(y[x].mean()) if x.sum() else np.nan), int(x.sum()), len({int(round(v)) for v in t[x]})


def main():
    cat = pd.read_csv('catalogue/systems-table.csv').set_index('row_id')
    ep = pd.read_csv('reviews/duet-findings/host-table/half-period-epochs.csv')
    out = []
    print('Row     P_tab (d)   D (h)  ZTF pts  best period near 2P        box 1: drop ppt (pts, nights) sigma   half an orbit later: drop ppt (pts, nights) sigma   ratio  verdict')
    for rid in ROWS:
        c = cat.loc[rid]; P0 = float(ep[ep.review_id == rid].P.iloc[0]); D = float(c.primary_duration_h) / 24
        try: zt, zy = ue.ztf_target(c.ra_deg, c.dec_deg)
        except KeyError: zt = None                         # no ZTF partition (south of about -31 deg)
        if zt is None:
            print(f'{rid:6s} {P0:10.5f}  {24*D:5.2f}  no ZTF light on the target'); out.append(dict(row_id=rid, P_tab=P0, verdict='no ZTF light')); continue
        y = zy - np.median(zy); sd = 1.4826 * np.median(np.abs(y)); w = 0.8 * D
        span = zt.max() - zt.min(); P2 = 2 * P0
        T = np.sort(ep[(ep.review_id == rid) & (ep.status == 'present')].t_pred.values)
        grid = np.arange(P2 * 0.995, P2 * 1.005, D * P2 / (4 * span))
        # free scan: ZTF alone
        best = None
        for P in grid:
            cc, m, n = boxes(zt, y, P, w, D / 4)
            z = np.where(n >= 4, m / (sd / np.sqrt(np.maximum(n, 1))), -np.inf)
            k = int(np.argmax(z))
            if best is None or z[k] > best[0]: best = (z[k], P, cc[k])
        Pf, cf = best[1], best[2]
        off = min(abs(((t - cf) / Pf + 0.5) % 1 - 0.5) * Pf for t in T) / D     # TESS eclipse to the free box, in D
        # locked scan: box 1 on the first TESS eclipse, every TESS eclipse kept within D/4 of a box-1 time
        best = None
        for P in grid:
            k = (T - T[0]) / P
            if np.max(np.abs(k - np.round(k))) * P > 0.25 * D: continue
            m, n, _ = at(zt, y, P, T[0], w)
            if n >= 3 and (best is None or m / (sd / math.sqrt(n)) > best[0]): best = (m / (sd / math.sqrt(n)), P)
        if best is None:
            print(f'{rid:6s} {P0:10.5f}  {24*D:5.2f}  {len(zt):6d}  no period keeps 3 ZTF points in the TESS eclipse box; free scan {Pf:.5f}, {off:.1f} D from TESS')
            out.append(dict(row_id=rid, P_tab=P0, ztf_points=len(zt), box2_fap=round(fap, 4) if np.isfinite(fap) else '', free_P=round(Pf, 6), free_off_D=round(off, 2), verdict='untested')); continue
        P, c1 = best[1], T[0]
        m1, n1, k1 = at(zt, y, P, c1, w); m2, n2, k2 = at(zt, y, P, c1 + P / 2, w)
        z1 = m1 / (sd / math.sqrt(n1)); z2 = m2 / (sd / math.sqrt(n2)) if n2 else np.nan
        r = m2 / m1 if m1 > 0 else np.nan
        # false-alarm share of the second box: boxes at 600 random phases away from both eclipses, same period
        rng = np.random.default_rng(0); rd = []
        for ph in np.concatenate([rng.uniform(0.1, 0.4, 300), rng.uniform(0.6, 0.9, 300)]):
            mm, nn, _ = at(zt, y, P, c1 + ph * P, w)
            if nn >= max(3, n2): rd.append(mm)
        fap = float(np.mean(np.array(rd) >= m2)) if rd and n2 else np.nan
        if n2 >= 3 and m2 >= 0.5 * m1 and z2 >= 3 and fap < 0.01: v = 'P'
        elif z1 >= 8 and n1 >= 4 and n2 >= 4 and m2 < 0.25 * m1: v = '2P'
        else: v = 'untested'
        print(f'{rid:6s} {P0:10.5f}  {24*D:5.2f}  {len(zt):6d}  {P:12.5f} ({P/P2:.5f} x 2P)   {1e3*m1:6.1f} ({n1:3d}, {k1:3d}) {z1:5.1f}        '
              f'{1e3*m2:6.1f} ({n2:3d}, {k2:3d}) {z2:5.1f}       {r:5.2f}  random-box FAP {fap:.3f}  {v};  free scan {Pf:.5f}, {off:.1f} D from TESS')
        out.append(dict(row_id=rid, P_tab=P0, D_h=round(24 * D, 3), ztf_points=len(zt), ztf_scatter_ppt=round(1e3 * sd, 2), P_scan=round(P, 6),
                        box1_btjd=round(c1, 4), box1_drop_ppt=round(1e3 * m1, 2), box1_pts=n1, box1_nights=k1, box1_sigma=round(z1, 2),
                        box2_drop_ppt=round(1e3 * m2, 2) if n2 else '', box2_pts=n2, box2_nights=k2, box2_sigma=round(z2, 2) if n2 else '',
                        ratio=round(r, 3) if np.isfinite(r) else '', box2_fap=round(fap, 4) if np.isfinite(fap) else '', free_P=round(Pf, 6), free_off_D=round(off, 2), verdict=v))
    pd.DataFrame(out).to_csv('reviews/duet-findings/ztf/parity-ztf.csv', index=False)
    fe = pd.read_csv('reviews/duet-findings/ffi-pixels/ffi-events.csv')
    print('\n2026 full-frame-image events (ffi-pixels/ffi-events.csv), cycles counted from the first TESS eclipse at the tabled P')
    for rid in ROWS:
        e = fe[(fe.review_id == rid) & (fe['sample'] == '2026')]
        T0 = ep[(ep.review_id == rid) & (ep.status == 'present')].t_pred.min(); P0 = float(ep[ep.review_id == rid].P.iloc[0])
        for _, x in e.iterrows():
            n = (x.t_pred - T0) / P0
            print(f'  {rid:6s} sector {int(x.sector):3d}  BTJD {x.t_pred:.3f}  cycle {n:7.2f} ({"other parity" if round(n) % 2 else "TESS parity"})  '
                  f'depth {1e3*x.depth:6.1f} ppt  z {x.z:6.1f}  offset of the best box {24*x.best_off:+.2f} h')
        if not len(e): print(f'  {rid:6s} no 2026 event')


if __name__ == '__main__':
    main()
