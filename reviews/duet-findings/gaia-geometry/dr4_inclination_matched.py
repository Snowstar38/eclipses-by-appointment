r"""The catalogue's DR4 inclinations against a control matched in solution kind
and period, with one orbit row per source.

The control in reviews/2026-12-08-errata-run98-asks/ is 87% EclipsingBinary
solutions, whose inclinations come from fitting eclipse light curves and are
edge-on by construction, while 92% of the catalogue's rows are astrometric
(Orbital, OrbitalAlternative, OrbitalPoorlyConstrained, AstroSpectroSB1/2).
Here both sides keep only astrometric rows, the catalogue keeps one row per
source (the row whose period is nearest the eclipse period, then the most
significant), and the control's i >= 85 deg rate is taken in log-period bins
and weighted by the catalogue's periods. Magnitude is not matched: the control
file carries no G.

    python reviews/duet-findings/gaia-geometry/dr4_inclination_matched.py
"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', '..', '2026-12-08-errata-run98-asks')
ASTRO = {'Orbital', 'OrbitalAlternative', 'OrbitalPoorlyConstrained',
         'AstroSpectroSB1', 'AstroSpectroSB2'}

cat = pd.read_csv(os.path.join(D, 'dr4-orbits.csv'))
ctl = pd.read_csv(os.path.join(D, 'dr4-inclination-control.csv'))
for d in (cat, ctl):
    d['i'] = np.minimum(d.inclination, 180 - d.inclination)
cat = cat[cat.i.notna()].copy()
ctl = ctl[ctl.i.notna()].copy()
print('rows: catalogue %d (%d sources), control %d' % (len(cat), cat.row_id.nunique(), len(ctl)))
print('EclipsingBinary-kind share: catalogue %.0f%%, control %.0f%%' % (
    100 * cat.nss_solution_type.str.startswith('Eclipsing').mean(),
    100 * ctl.nss_solution_type.str.startswith('Eclipsing').mean()))
print('i >= 85 by kind, control:')
for k, g in ctl.groupby('nss_solution_type'):
    print('  %-22s n %4d  %5.1f%%' % (k, len(g), 100 * (g.i >= 85).mean()))

cat['lr'] = np.abs(np.log(cat.period / cat.eclipse_period_d))
ca = cat[cat.nss_solution_type.isin(ASTRO)]
ca = ca.sort_values(['row_id', 'lr', 'significance'], ascending=[True, True, False]).drop_duplicates('row_id')
cn = ctl[ctl.nss_solution_type.isin(ASTRO)]
cn = cn.drop_duplicates('source_id')
print('\nastrometric only, one row per source: catalogue %d, control %d' % (len(ca), len(cn)))


def matched(a, b, label, edges):
    a = a[(a.period >= edges[0]) & (a.period < edges[-1])]
    ka = np.digitize(a.period, edges)
    kb = np.digitize(b.period, edges)
    obs = exp = var = n = 0
    print('\n' + label)
    print('  bin (d)        cat n  cat i>=85   ctl n  ctl rate')
    for k in np.unique(ka):
        sa, sb = a[ka == k], b[kb == k]
        if len(sb) < 5:
            print('  %6.2f-%-7.2f  %4d  (control %d rows, bin dropped)' % (edges[k-1], edges[k], len(sa), len(sb)))
            continue
        r = (sb.i >= 85).mean()
        o = int((sa.i >= 85).sum())
        obs += o; exp += len(sa) * r; n += len(sa)
        # binomial variance of the expectation from the control's own count
        var += len(sa) * r * (1 - r) + (len(sa) ** 2) * r * (1 - r) / len(sb)
        print('  %6.2f-%-7.2f  %4d  %4d       %5d  %5.1f%%' % (edges[k-1], edges[k], len(sa), o, len(sb), 100 * r))
    print('  total: %d of %d at i >= 85 (%.0f%%) against %.1f +- %.1f expected (%.0f%%); ratio %.1f'
          % (obs, n, 100 * obs / n, exp, var ** 0.5, 100 * exp / n, obs / exp))
    return obs, exp, n


edges = np.array([5, 10, 20, 40, 100.0])
matched(ca, cn, 'astrometric, period-matched (5-100 d; few astrometric control orbits below 5 d)', edges)
cam = ca[ca.lr < np.log(1.02)]
matched(cam, cn, 'same, only catalogue rows at the eclipse period (within 2%)', edges)
cao = ca[ca.lr >= np.log(1.02)]
matched(cao, cn, 'same, catalogue rows at another period (outer orbits or wrong period)', edges)
print('\nisotropic poles: i >= 85 deg is 8.7%')
