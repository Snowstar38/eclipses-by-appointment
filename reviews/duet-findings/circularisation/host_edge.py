"""The giant circularisation edge in the host table (R946-R1802), and rows whose TIC host cannot be the eclipsed star.

Run from the repository root:
    python3 reviews/duet-findings/circularisation/host_edge.py
Needs numpy and pandas. Writes host-edge.csv and host-edge-output.txt here.

Evolved hosts are the 855-row Earthshine table's rows with TIC radius above 2.5 Rsun. Roche-lobe
filling R1/R_L uses the TIC radius, TIC mass (1.4 Msun where TIC gives none), q = M2/M1 = 0.5 and
the mean separation, as in giant_edge.py; 'generous' takes M1 = 3 Msun where TIC gives no mass
(1.3 x TIC mass otherwise) and q = 0.05, which gives the primary the largest lobe any companion
allows. Eccentric means Earthshine measured a real secondary (sec_real) with |e cos w| > 0.05, a
lower bound on e. Temperatures are TIC's; 6,250 K is the Kraft break used in temperature_split.py.
The edge, R1/R_L = 0.265, is the one Gaia's giant orbits show (giant_edge.py).
"""
import math, os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
E = 'reviews/duet-findings/host-table/earthshine-pop-results-855.csv'
HT = 'reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv'
G, MSUN, RSUN, DAY = 6.674e-11, 1.989e30, 6.957e8, 86400.0
EDGE, KRAFT = 0.265, 6250.0


def eggleton(q1):
    x = q1 ** (2 / 3)
    return 0.49 * x / (0.6 * x + np.log(1 + q1 ** (1 / 3)))


def fill(R, M1, q, P):
    a = ((G * M1 * (1 + q) * MSUN * (P * DAY) ** 2) / (4 * np.pi ** 2)) ** (1 / 3) / RSUN
    return R / (a * eggleton(1 / q)), a


def fisher_greater(a, n1, c, n2):
    lnC = lambda n, k: math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
    K, N = a + c, n1 + n2
    return sum(math.exp(lnC(n1, x) + lnC(n2, K - x) - lnC(N, K)) for x in range(a, min(n1, K) + 1))


def main():
    out = open(os.path.join(HERE, 'host-edge-output.txt'), 'w')
    def p(*a): print(*a); print(*a, file=out)
    e = pd.read_csv(E)
    h = pd.read_csv(HT).set_index('review_id')
    e['fill'], e['a_Rsun'] = fill(e.rad, e.mass.fillna(1.4), 0.5, e.P_d)
    e['fill_generous'], _ = fill(e.rad, np.where(e.mass.isna(), 3.0, 1.3 * e.mass), 0.05, e.P_d)
    e['R1_over_a'] = e.rad / e.a_Rsun
    e['ecc'] = (e.ecosw.abs() > 0.05) & (e.sec_real == True)
    e['tier'] = h.loc[e.review_id, 'physical_tier'].values
    ev = e[e.rad > 2.5].copy()
    p('evolved host rows (TIC radius > 2.5 Rsun): %d; with a real secondary: %d' % (len(ev), (ev.sec_real == True).sum()))
    s = ev[ev.sec_real == True]
    res = {}
    p('\n                 below the edge      edge to R_L        overfilling (nominal)')
    for lab, m in (('cool < 6250 K', s.teff < KRAFT), ('hot >= 6250 K', s.teff >= KRAFT)):
        g = s[m]; cells = []
        for lo, hi in ((0, EDGE), (EDGE, 1), (1, np.inf)):
            t = g[(g.fill >= lo) & (g.fill < hi)]
            res[(lab, lo)] = (t.ecc.sum(), len(t))
            cells.append('%2d of %2d eccentric' % (t.ecc.sum(), len(t)))
        p('%-15s  %s' % (lab, '   '.join(cells)))
    (hc, hn), (cc, cn) = res[('hot >= 6250 K', EDGE)], res[('cool < 6250 K', EDGE)]
    p('beyond the edge, hot against cool: one-sided Fisher p = %.4f' % fisher_greater(hc, hn, cc, cn))
    p('  (Gaia giants beyond the edge, cool by construction: 13% with e > 0.05 at 5 sigma; giant_edge.py)')
    p('  cool eccentric beyond the edge: %s' % ', '.join(
        '%s (fill %.2f, e cos w %+.2f, %.0f K)' % (r.review_id, r.fill, r.ecosw, r.teff) for r in s[(s.teff < KRAFT) & (s.fill >= EDGE) & s.ecc].itertuples()))
    imp = ev[ev.fill_generous > 1].sort_values('fill_generous')
    p('\nrows whose TIC host overfills its Roche lobe at the eclipse period even with the generous lobe: %d' % len(imp))
    for r in imp.itertuples():
        kind = 'eccentric (|e cos w| %.2f): not even semi-detached' % abs(r.ecosw) if r.ecc else (
            'TIC star larger than the orbit' if r.R1_over_a > 1 else 'circular')
        p('  %-6s %-9s P %6.3f d  TIC R %5.1f Rsun  %5.0f K  a %4.1f Rsun  R/a %.2f  fill %.2f (generous %.2f)  depth %5.1f ppt  T14 %.1f h  %s' % (
            r.review_id, r.tier, r.P_d, r.rad, r.teff, r.a_Rsun, r.R1_over_a, r.fill, r.fill_generous, r.depth_fit_ppt, r.T14_fit_h, kind))
    p('  every one is attributed on_target in the host table; its limitation text allows companions within about 10 arcsec')
    t = pd.read_csv('reviews/duet-findings/circularisation/duet-teff-secondaries.csv').set_index('review_id')
    p('\nTIC against Gaia for these rows (Fable 5 temperature join) and the host-table attribution:')
    for rid in list(imp.review_id) + ['R1154', 'R1394']:
        x = t.loc[rid]
        p('  %-6s TIC %5.0f K, GSP-Phot %s, BP-RP %.2f, G %.2f | %s' % (rid, x.teff_tic, '%5.0f K' % x.teff_gspphot if x.teff_gspphot == x.teff_gspphot else '   -   ',
          x.bp_rp, x.g_mag, str(h.loc[rid, 'attribution'])[:150]))
    cols = ['review_id', 'tier', 'P_d', 'rad', 'mass', 'teff', 'logg', 'a_Rsun', 'R1_over_a', 'fill', 'fill_generous',
            'sec_real', 'sec_phase', 'ecosw', 'ecc', 'depth_fit_ppt', 'T14_fit_h']
    ev[cols].sort_values('fill').round(4).to_csv(os.path.join(HERE, 'host-edge.csv'), index=False)


if __name__ == '__main__':
    main()
