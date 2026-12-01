"""Common and differential eclipse-timing motion for R1608, R1259, R1125 (timing/ltt-candidates-sectors.csv) and
R1257, R1533, R364, R269, R253, R186, R478 (timing/sec-pri-drift-sectors.csv), against the out-of-eclipse variability of each light curve.
Per sector with both eclipses timed: common = (pri + sec)/2 and differential = (sec - pri)/2 (minutes, about each
system's linear ephemeris). Light travel and dynamical delays move the two eclipses together (common motion,
differential flat); apsidal motion moves them apart steadily; starspots crossing the eclipsed areas move them apart
and back (anticorrelated, changing sign between seasons; Tran et al. 2013, ApJ 774, 81). For each: chi2 of common
and differential about a straight line, the Pearson correlation of the two eclipses' residuals about their own lines,
the largest primary-time difference between light-curve products in one sector, and the
out-of-eclipse variability: per sector, the 5-95 percentile range of the best product's flux (QLP SAP when
QLP is best) with both eclipses masked (1.2 times the host table's duration, or the timing box
for rows without one), binned to 0.1 d, median over sectors (ppt).
Prints to timing/sec-pri-drift-output.txt. Run from the repository root after ltt_candidates_events.py and
sec_pri_drift_events.py (needs their cached light curves; numpy, pandas, astropy)."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
import ruwe_all_sectors as R

OUT = 'reviews/duet-findings/timing/'
L = []
def say(s=''):
    print(s); L.append(s)


def line_chi2(t, y, e):
    X = np.vstack([np.ones_like(t), (t - t.mean()) / 1000]).T; W = 1 / e
    c, *_ = np.linalg.lstsq(X * W[:, None], y * W, rcond=None); r = y - X @ c
    return np.sum((r / e) ** 2), r


def variability(rid, tic, ev):
    P, t0, ph2 = ev.P.iloc[0], ev.t0.iloc[0], ev.sec_phase.iloc[0]
    best = ev[ev.best].groupby('sector')['product'].first()
    ks = {(R.sector(k), R.product(k)): k for k in R.keys(tic)}
    amps = []
    for sec, prod in best.items():
        k = ks.get((sec, prod))
        if k is None:
            continue
        r = R.load(k, raw=(prod == 'qlp'))
        if r is None:
            continue
        t, f = r; ph = ((t - t0) / P) % 1
        box = 0.6 * W_BOX[rid] / P
        m = (np.minimum(ph, 1 - ph) > box) & (np.abs(ph - ph2) > box)
        t, f = t[m], f[m]
        if len(t) < 100:
            continue
        b = np.floor((t - t.min()) / 0.1); fb = pd.Series(f).groupby(b).median().values
        amps.append((np.percentile(fb, 95) - np.percentile(fb, 5)) * 1000)
    return np.median(amps) if amps else np.nan, len(amps)


W_BOX = {}
if __name__ == '__main__':
    S = pd.concat([pd.read_csv(OUT + 'ltt-candidates-sectors.csv'), pd.read_csv(OUT + 'sec-pri-drift-sectors.csv')])
    E = pd.concat([pd.read_csv(OUT + 'ltt-candidates-events.csv'), pd.read_csv(OUT + 'sec-pri-drift-events.csv')])
    hs = pd.read_csv('reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv').set_index('review_id')
    for rid in ('R1608', 'R1259', 'R1125', 'R1257', 'R1533', 'R364', 'R269', 'R253', 'R186', 'R478'):
        if rid not in set(S.review_id):
            continue
        s = S[S.review_id == rid]; p = s[s.kind == 'pri'].set_index('sector'); q = s[s.kind == 'sec'].set_index('sector')
        both = p.index.intersection(q.index)
        ev = E[E.review_id == rid]
        if len(both) < 3:
            say(f"{rid} (P {ev.P.iloc[0]:.4f} d): secondary timed in {len(both)} sectors, too few"); continue
        t = p.loc[both, 'btjd'].values; a = p.loc[both, 'oc_min'].values; b = q.loc[both, 'oc_min'].values
        ea = p.loc[both, 'err_min'].values; eb = q.loc[both, 'err_min'].values
        com, dif, ec = (a + b) / 2, (b - a) / 2, np.hypot(ea, eb) / 2
        cc, _ = line_chi2(t, com, ec); cd, _ = line_chi2(t, dif, ec)
        _, ra = line_chi2(t, a, ea); _, rb = line_chi2(t, b, eb); r = np.corrcoef(ra, rb)[0, 1]
        W_BOX[rid] = float(hs.loc[rid, 'duration_h']) / 24 * 1.2 if rid in hs.index else 1.2 * float(ev.D.iloc[0])
        amp, ns = variability(rid, int(ev.tic.iloc[0]), ev)
        n = len(both)
        g = ev[ev.kind == 'pri'].groupby(['sector', 'product']).oc_min.median().unstack()
        if g.shape[1] > 1:
            g = g[g.notna().sum(axis=1) >= 2]; d = g.max(axis=1) - g.min(axis=1)
            if len(d):
                say(f"{rid}: products in the same sector differ by at most {d.max():.1f} min in primary median time "
                    f"({len(d)} sectors with two or more)")
        pp = p.sort_values('btjd'); cp, _ = line_chi2(pp.btjd.values, pp.oc_min.values, pp.err_min.values)
        X = np.vstack([np.ones(len(pp)), (pp.btjd - pp.btjd.mean()) / 1000, ((pp.btjd - pp.btjd.mean()) / 1000) ** 2]).T
        Wp = 1 / pp.err_min.values; cq = np.linalg.lstsq(X * Wp[:, None], pp.oc_min.values * Wp, rcond=None)[0]
        cpq = np.sum(((pp.oc_min.values - X @ cq) * Wp) ** 2)
        say(f"{rid}: primaries alone ({len(pp)} sectors, errors {pp.err_min.median():.2f} min, secondaries "
            f"{q.err_min.median():.2f}): chi2 {cp:.0f} about a line, {cpq:.0f} about a parabola")
        say(f"{rid} (P {ev.P.iloc[0]:.4f} d, {n} sectors): common motion range {np.ptp(com):.1f} min, chi2 about a line "
            f"{cc:.0f} for {n - 2}; differential range {np.ptp(dif):.1f} min, chi2 {cd:.0f} for {n - 2}; "
            f"residual correlation pri-sec {r:+.2f}; out-of-eclipse variability {amp:.1f} ppt ({ns} sectors)")
    open(OUT + 'sec-pri-drift-output.txt', 'w').write('\n'.join(L) + '\n')
