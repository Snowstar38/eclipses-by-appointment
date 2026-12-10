"""Periods of the single-sector rows from their faint Gaia DR4 G transits (2014-2020) and the TESS sector epoch.
For each row in reviews/2026-12-10-fable51-run116-asks/eph.csv (sector epoch T0, sector period P +- eP, duration),
the G transits fainter than the median by more than 5 scaled MADs are taken as eclipse points. Periods are stepped
over +-60 eP around P (step 1e-7 d); at each the transits within half the TESS duration of a primary are counted.
The period interval where every faint transit sits inside the eclipse is reported, with its midpoint and half-width
over sqrt(3) as the error (a flat interval), and the 2026-12-10 primary on it. Rows whose newly resolved DR4
neighbour (R1534, R1559) makes the G series bimodal are skipped, as is R1027 (one transit).
Run from the repository root: python3 reviews/duet-findings/timing/gaia_period_intervals.py
Writes reviews/duet-findings/timing/gaia-period-intervals.csv and gaia-period-intervals-output.txt."""
import os, numpy as np, pandas as pd
D = 'reviews/2026-12-10-fable51-run116-asks/'; HERE = 'reviews/duet-findings/timing/'
SID = {'R1563': 2573697721211302656, 'R1033': 3130976290580998784, 'R1527': 4270530482574245632, 'R996': 2707573982131355264,
       'R1536': 3453638732349062144, 'R1623': 1156832196884895744, 'R1526': 4286548094953484416, 'R986': 6249365436466642048,
       'R993': 2852001775108800000, 'R1001': 6254679582327548288, 'R1028': 6231348976371695616, 'R1016': 6853808690977539712}
T26 = 4192.5  # 2026-12-10 00:00 UTC in BTJD (JD 2461384.5 - 2457000)
E = pd.read_csv(D + 'eph.csv').set_index('review_id'); OUT = []; rows = []
def P_(s): print(s); OUT.append(s)
P_('row  n_G n_faint | P_sector +- eP | all-faint interval [lo, hi] | P_gaia +- err (sigma from sector, from tabled) | 2026-12-10 primary shift vs sector period (h)')
for rid, sid in SID.items():
    e = pd.read_csv(f'{D}ep/{sid}.csv'); e = e[np.isfinite(e.g_mag)]
    t = e.g_obs_time.values - 1802.5; m = e.g_mag.values
    med = np.median(m); mad = max(1.4826 * np.median(np.abs(m - med)), 1e-3); fi = (m - med) > 5 * mad
    r = E.loc[rid]; T0, P, eP, dur = r.T0, r.P, r.eP, r.dur_h / 24
    nf = int(fi.sum())
    if nf < 2:
        P_(f'{rid:6s} {len(m):3d} {nf:2d} | {P:.6f} +- {eP:.6f} | fewer than two faint transits'); rows.append(dict(review_id=rid, n_faint=nf)); continue
    Ps = np.arange(P - 60 * eP, P + 60 * eP, 1e-7); hits = np.zeros(len(Ps), int)
    for ti in t[fi]:
        n = np.round((ti - T0) / Ps); hits += np.abs(ti - T0 - n * Ps) < dur / 2
    ok = Ps[hits == nf]
    if not len(ok):
        k = hits.max(); P_(f'{rid:6s} {len(m):3d} {nf:2d} | {P:.6f} +- {eP:.6f} | no period holds all; best {k} of {nf}')
        rows.append(dict(review_id=rid, n_faint=nf, best_hits=int(k))); continue
    # contiguous pieces
    br = np.where(np.diff(ok) > 1.5e-7)[0]; pieces = np.split(ok, br + 1)
    big = max(pieces, key=len); lo, hi = big.min(), big.max(); pg = (lo + hi) / 2; er = max((hi - lo) / 2 / np.sqrt(3), 1e-7)
    n26 = np.round((T26 - T0) / P); sh = (n26 * (pg - P)) * 24
    note = '' if len(pieces) == 1 else f' ({len(pieces)} separate intervals; widest kept)'
    P_(f'{rid:6s} {len(m):3d} {nf:2d} | {P:.6f} +- {eP:.6f} | [{lo:.7f}, {hi:.7f}] | {pg:.7f} +- {er:.7f} ({(pg-P)/eP:+.1f}, {(pg-r.P_tab)/eP:+.1f}) | {sh:+.1f} +- {n26*er*24:.1f}{note}')
    rows.append(dict(review_id=rid, n_G=len(m), n_faint=nf, P_sector=P, eP_sector=eP, P_lo=lo, P_hi=hi, P_gaia=pg, eP_gaia=er,
                     sig_from_sector=(pg - P) / eP, sig_from_tab=(pg - r.P_tab) / eP, n_intervals=len(pieces), T0=T0,
                     shift_2026_h=sh, next_primary_btjd=T0 + np.ceil((T26 - T0) / pg) * pg))
pd.DataFrame(rows).to_csv(HERE + 'gaia-period-intervals.csv', index=False, float_format='%.9g')
open(HERE + 'gaia-period-intervals-output.txt', 'w').write('\n'.join(OUT) + '\n')
