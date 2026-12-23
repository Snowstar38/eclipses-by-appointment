"""Can each Gaia DR4 outer orbit in the catalogue be a third body circling its eclipsing pair?  The Mardling & Aarseth
(2001) stability limit, in periods: a hierarchical triple lasts only if
    P2/P1 > Y^1.5 / sqrt(1 + q),   Y = 2.8 (1 + q)^0.4 (1 + e2)^0.4 (1 - e2)^-1.2 (1 - 0.3 i_mut/180),   q = m3/(m1 + m2).
The masses and the mutual inclination are mostly unknown, so each row gets two limits: a lenient one (q 0.1, i_mut 180 deg,
the smallest the limit can be for a star of 0.1 times the pair's mass or more) and a strict one (q 1, coplanar prograde).
An orbit under the lenient limit cannot be a tertiary around the pair at any mass or tilt: its second period belongs to
something else (a second pair in a 2+2 system, or no real orbit).  For rows under it, the largest e2 that would pass is
given too.
Input: triples/dr4-additions-outer-orbits.csv and dr4-older-outer-orbits.csv (DR4 astrometric two-body orbits whose period
is not the eclipse period), dr4-sb-tertiary-orbits.csv (the second Keplerian of DR4's SB1SB1/SB2SB1 solutions) and
dr4-outer-ltte.csv (the house's census of new DR4 outer solutions).
Run from the repository root:  python3 reviews/duet-findings/triples/dr4_outer_stability.py > reviews/duet-findings/triples/dr4-outer-stability-output.txt
Writes dr4-outer-stability.csv next to this script."""
import os
import numpy as np, pandas as pd
from scipy.optimize import brentq
HERE = os.path.dirname(os.path.abspath(__file__))
R = lambda f: pd.read_csv(os.path.join(HERE, f))


def crit(e, q, imut):
    Y = 2.8*(1 + q)**0.4*(1 + e)**0.4*(1 - e)**-1.2*(1 - 0.3*imut/180); return Y**1.5/np.sqrt(1 + q)


rows = []
for f, src in (('dr4-additions-outer-orbits.csv', 'astrometric (additions)'), ('dr4-older-outer-orbits.csv', 'astrometric (older rows)')):
    for _, r in R(f).iterrows():
        rows.append(dict(row_id=r.row_id, source=src, solution_type=r.solution_type, P1=r.eclipse_period_d, P2=r.period,
                         e2=r.eccentricity, e2_err=r.eccentricity_error, significance=r.significance))
for _, r in R('dr4-sb-tertiary-orbits.csv').iterrows():
    rows.append(dict(row_id=r.row_id, source='spectroscopic second Keplerian', solution_type=r.solution_type, P1=r.eclipse_period_d,
                     P2=r.period2, e2=r.eccentricity2, e2_err=r.eccentricity2_error, significance=r.significance))
for _, r in R('dr4-outer-ltte.csv').iterrows():
    rows.append(dict(row_id=r.row_id, source='house census of new DR4 outer solutions', solution_type='', P1=r.P_ecl, P2=r.P_out,
                     e2=r.e, e2_err=np.nan, significance=r.significance))
d = pd.DataFrame(rows)
d['P2_P1'] = d.P2/d.P1
d['limit_lenient'] = crit(d.e2, 0.1, 180.0); d['limit_strict'] = crit(d.e2, 1.0, 0.0)
d['margin_lenient'] = d.P2_P1/d.limit_lenient; d['margin_strict'] = d.P2_P1/d.limit_strict


def emax(ratio):
    f = lambda e: crit(e, 0.1, 180.0) - ratio
    return np.nan if f(0.0) > 0 else (0.999 if f(0.999) < 0 else brentq(f, 0.0, 0.999))


d['e2_max_lenient'] = [emax(x) for x in d.P2_P1]
d = d.sort_values('margin_lenient').reset_index(drop=True)
d.to_csv(os.path.join(HERE, 'dr4-outer-stability.csv'), index=False, float_format='%.6g')
u = d.drop_duplicates(['row_id', 'P2'])
print(f'{len(d)} DR4 outer-orbit rows ({u.row_id.nunique()} catalogue rows); significance median {d.significance.median():.1f}')
print(f'under the lenient limit (no mass or tilt makes a stable triple): {int((d.margin_lenient < 1).sum())}; '
      f'under the strict one only: {int(((d.margin_strict < 1) & (d.margin_lenient >= 1)).sum())}; above both: {int((d.margin_strict >= 1).sum())}')
print('rows under the strict limit:')
for _, r in d[d.margin_strict < 1].iterrows():
    em = f"; passes the lenient limit only for e2 <= {r.e2_max_lenient:.2f}" if np.isfinite(r.e2_max_lenient) else '; no e2 passes'
    print(f"  {r.row_id} [{r.source}, {r.solution_type}] P1 {r.P1:.3f} d, P2 {r.P2:.1f} d (P2/P1 {r.P2_P1:.2f}), e2 {r.e2:.3f} +- {r.e2_err:.3f}, "
          f"significance {r.significance:.1f}: limits {r.limit_lenient:.1f} (lenient) and {r.limit_strict:.1f} (strict), "
          f"margins {r.margin_lenient:.2f} / {r.margin_strict:.2f}{em}")
sig = d.loc[d.source.str.startswith('astrometric'), 'significance']
print(f'astrometric rows: significance 10th percentile {sig.quantile(0.1):.1f}, median {sig.median():.1f}')

# Rows close to the limit, integrated (rebound WHFast + MEGNO, 3,000 outer orbits; pair 1.0 + 1.0 Msun, circular, the
# third star at q 0.1-0.5 on DR4's P2 at e2 of DR4's value and one sigma either side; i_mut 0, 60, 120 and 180 deg).
import rebound, math
G = 2.959122082855911e-4
def megno(P1, P2, e2, q, imut, n_out=3000):
    s = rebound.Simulation(); s.G = G; s.add(m=1.0); s.add(m=1.0, P=P1); s.add(m=2*q, P=P2, e=e2, inc=math.radians(imut), omega=1.0, l=2.0)
    s.move_to_com(); s.integrator = 'whfast'; s.dt = P1/60; s.init_megno()
    try: s.integrate(n_out*P2, exact_finish_time=0); return s.megno()
    except Exception: return float('inf')
print('numerical check of the rows within 25% of the strict limit that the lenient limit lets through or nearly (MEGNO; ~2 regular):')
for _, r in d[(d.margin_strict < 1) & (d.margin_lenient > 0.5)].iterrows():
    es = [r.e2] + ([max(r.e2 - r.e2_err, 0), min(r.e2 + r.e2_err, 0.95)] if np.isfinite(r.e2_err) else [])
    for e in es:
        rp = (r.P2/r.P1)**(2/3)*(1 + 0.1)**(1/3)*(1 - e)   # outer periastron over a1, at q 0.1
        if rp < 2.5:
            print(f"  {r.row_id} e2 {e:.3f}: outer periastron {rp:.2f} a1, inside 2.5 a1, so close encounters a fixed-step "
                  f"WHFast run cannot follow; not integrated (the orbit is not a lasting triple there)"); continue
        out = [f"q {q:.1f}: " + ' '.join(f"{megno(r.P1, r.P2, e, q, i):.1f}" for i in (0, 60, 120, 180)) for q in (0.1, 0.3, 0.5)]
        print(f"  {r.row_id} e2 {e:.3f} (i_mut 0/60/120/180): " + '; '.join(out), flush=True)
# R1222 again with IAS15 (adaptive step, so close encounters are resolved): 1,500 outer orbits, pair 1 + 1 Msun circular.
print('R1222 with IAS15 (1,500 outer orbits; MEGNO, then the pair\'s a1 in au from 0.0809 and e1 from 0 at the end):')
for e, q, i in ((0.647, 0.1, 0), (0.647, 0.3, 0), (0.538, 0.3, 0), (0.647, 0.3, 180)):
    s = rebound.Simulation(); s.G = G; s.add(m=1.0); s.add(m=1.0, P=5.942154); s.add(m=2*q, P=121.522, e=e, inc=math.radians(i), omega=1.0, l=2.0)
    s.move_to_com(); s.integrator = 'ias15'; s.init_megno(); s.integrate(1500*121.522); o = s.particles[1].orbit(primary=s.particles[0])
    print(f'  e2 {e:.3f}, q {q:.1f}, i_mut {i:3d}: MEGNO {s.megno():.2f}, a1 {o.a:.4f}, e1 {o.e:.3f}', flush=True)
