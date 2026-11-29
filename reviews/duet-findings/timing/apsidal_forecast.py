"""Which eccentric A systems will show apsidal motion in their eclipse timing, and how soon.
For every A system whose eclipse period matches a Gaia DR3 SB1 or SB2 orbit (gaia-errors/a-epoch-test.csv), the
GR + tidal apsidal rate of apsidal_rates.py with Gaia's e and omega, masses from the SB2 M sin^3 i (sin i ~ 1)
or, for SB1s, the TIC mass and the mass function at i = 90 deg, the TIC radius for star 1 (an overestimate for
near-twins, whose combined light it fits) and R2 = M2^0.8 (M2 < 1) or M2^0.57 for star 2, k2 = 0.004 (0.002-0.006),
or 0.001 (0.0003-0.002) where star 1 is larger than 3 Rsun (evolved stars are more centrally condensed).
Only orbits whose eccentricity is real are kept: the eclipse and Gaia periods agree within 1%, e >= 0.1 and
e / sigma_e >= 5 (Gaia's small eccentricities on short orbits mostly are not; see circularisation/).
Reported: the change in the primary-to-secondary interval from 2019.5 to 2028.5 (TESS's next pass over much of
this sky), and its 0.002-0.006 k2 range. A change above about 2 min is measurable with TESS timing of both eclipses.
Run from the repository root: python3 reviews/duet-findings/timing/apsidal_forecast.py
"""
import sys, numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
from apsidal_rates import dw_gr, dw_tide, dinterval_dw, a_rsun
D = 'reviews/duet-findings/'
ep = pd.read_csv(D + 'gaia-errors/a-epoch-test.csv')
nss = pd.read_csv(D + 'gaia-errors/fable51-nss-appointments.csv').drop_duplicates('review_id').set_index('review_id')
sb2 = pd.read_csv(D + 'masses/sb2-masses.csv').drop_duplicates('review_id').set_index('review_id')
tic = pd.read_csv(D + 'masses/tic-records.csv').drop_duplicates('ID').set_index('ID')
sysc = pd.read_csv('overview/systems.csv').drop_duplicates('review_id').set_index('review_id')
def r_ms(m): return m ** 0.8 if m < 1 else m ** 0.57
def m2_sb1(f, M1):
    m = 0.3
    for _ in range(60): m = (f * (M1 + m) ** 2) ** (1 / 3)
    return m
rows = []
for r in ep.itertuples():
    lab = r.review_id
    if lab not in nss.index or r.sol not in ('SB1', 'SB2'): continue
    n = nss.loc[lab]; e = float(n.eccentricity); w = np.radians(float(n.arg_periastron)); P = float(r.P_ecl)
    if not np.isfinite(e) or e < 0.1 or e / float(n.eccentricity_error) < 5 or abs(r.P_ratio - 1) > 0.01: continue
    t = int(sysc.loc[lab, 'tic']) if lab in sysc.index else None
    trow = tic.loc[t] if t in tic.index else None
    R1 = float(trow.rad) if trow is not None and np.isfinite(trow.rad) else np.nan
    if r.sol == 'SB2' and lab in sb2.index:
        M1, M2 = float(sb2.loc[lab, 'M1sin3i']), float(sb2.loc[lab, 'M2sin3i']); src = 'SB2'
        if not np.isfinite(R1): R1 = r_ms(M1)
        # Gaia's star 1 is the one with K1; the TIC radius belongs to the brighter (usually heavier) star
    else:
        M1 = float(trow.mass) if trow is not None and np.isfinite(trow.mass) else 1.0
        K = float(n.semi_amplitude_primary); f = 1.0361e-7 * K ** 3 * P * (1 - e ** 2) ** 1.5
        M2 = m2_sb1(f, M1); src = 'SB1'
        if not np.isfinite(R1): R1 = r_ms(M1)
    R2 = r_ms(M2)
    ncyc = 9 * 365.25 / P
    gr = dw_gr(P, M1, M2, e)
    ks = (0.0003, 0.001, 0.002) if R1 > 3 else (0.002, 0.004, 0.006)
    tides = {k: dw_tide(P, M1, M2, R1, R2, e, k) for k in ks}
    dI = abs(dinterval_dw(e, w, P, 'A'))
    ch = [dI * (gr + tides[k]) * ncyc * 1440 for k in ks]
    rows.append(dict(review_id=lab, P_d=round(P, 5), gaia_e=round(e, 3), gaia_omega=round(np.degrees(w), 1), masses=src, M1=round(M1, 2), M2=round(M2, 2),
                     R1=round(R1, 2), R2=round(R2, 2), a_Rsun=round(a_rsun(P, M1 + M2), 1), gr_deg_per_yr=round(np.degrees(gr) * 365.25 / P, 4),
                     evolved=R1 > 3, tide_over_gr=round(tides[ks[1]] / gr, 2), interval_change_2019_2028_min=round(ch[1], 2),
                     range_k2_min=f'{ch[0]:.2f}-{ch[2]:.2f}', gr_only_min=round(dI * gr * ncyc * 1440, 2)))
o = pd.DataFrame(rows).sort_values('interval_change_2019_2028_min', ascending=False)
o.to_csv(D + 'timing/apsidal-forecast.csv', index=False)
print(f'{len(o)} A systems with a same-period Gaia orbit, e >= 0.1 and e/sigma >= 5')
for lim in (1, 2, 5):
    print(f'  interval change over 2019.5-2028.5 above {lim} min: {(o.interval_change_2019_2028_min > lim).sum()}')
pd.set_option('display.width', 250)
print(o.head(25).to_string(index=False))
print('\nGR alone above 2 min:', ', '.join(o[o.gr_only_min > 2].sort_values('gr_only_min', ascending=False).review_id))
