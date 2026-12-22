"""Gaia DR4's velocity-orbit periods against the TESS eclipse clocks for the catalogue's DR4 additions.

dr4_period_pulls.py tests the host rows. The additions (December 19 adjudication and December 20 orbit recheck) carry
their own pulls in the house's physical.csv files: dP_sigma = (TESS refit P - DR4 P)/sqrt(sigma_DR4^2 + sigma_TESS^2).
Only confirmed rows are summarised, because the house's tiering demoted rows whose clock fails DR4's period, so the
probable tier is selected on this pull. For each group: count, median, robust width (1.4826 MAD), and the number
beyond 3 and 5 sigma, for rows in catalogue/systems-table.csv, against a unit Gaussian's 0.27% and 6e-7. Groups: DR4 solution type, DR4 eccentricity
(orbit-inputs.csv), Gaia G, and whether the TESS times depart from a line (timing/additions-etv-sweep.csv, p_line
< 1e-3), the signature of a third body.
Run from the repository root:  python3 reviews/duet-findings/gaia-errors/dr4_period_pulls_additions.py > reviews/duet-findings/gaia-errors/dr4-period-pulls-additions-output.txt
Needs numpy, pandas."""
import os
import numpy as np, pandas as pd
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
DIRS = ['2026-12-19-dr4-adjudication', '2026-12-20-orbit-recheck']


def load():
    phys = pd.concat([pd.read_csv(os.path.join(ROOT, d, 'orbits', 'physical.csv')) for d in DIRS])
    orb = pd.concat([pd.read_csv(os.path.join(ROOT, d, 'orbits', 'orbit-inputs.csv')) for d in DIRS]).drop_duplicates('tic')
    host = pd.concat([pd.read_csv(os.path.join(ROOT, d, 'host-stars.csv')) for d in DIRS]).drop_duplicates('tic')
    etv = pd.read_csv(os.path.join(ROOT, 'duet-findings', 'timing', 'additions-etv-sweep.csv'))
    cat = pd.read_csv(os.path.join(ROOT, '..', 'catalogue', 'systems-table.csv'))
    m = phys.dropna(subset=['dP_sigma']).drop_duplicates('tic')
    m = m[m.tic.isin(cat.tic)]
    m = m.merge(orb[['tic', 'eccentricity']], on='tic', how='left').merge(host[['tic', 'gaia_g_mag', 'review_id']], on='tic', how='left')
    m = m.merge(etv[['tic', 'p_line']], on='tic', how='left')
    return m


def summ(z):
    z = np.asarray(z)
    return (f'n {len(z):5d}  median {np.median(z):+.2f}  width {1.4826*np.median(np.abs(z - np.median(z))):.2f}  '
            f'>3 sigma {np.sum(np.abs(z) > 3):3d} (Gaussian {0.0027*len(z):.1f})  >5 sigma {np.sum(np.abs(z) > 5)}')


def main():
    m = load()
    print('Gaia DR4 velocity-orbit periods against the TESS clocks, DR4 additions (house physical.csv dP_sigma)')
    for t in ('confirmed', 'probable'):
        print(f'  {t:10s} {summ(m[m.tier == t].dP_sigma)}')
    c = m[m.tier == 'confirmed'].copy()
    print('\nConfirmed rows by group:')
    for lab, key, bins in (('DR4 solution', 'solution', None), ('DR4 e', 'eccentricity', [-1, 0.05, 0.2, 1]),
                           ('Gaia G', 'gaia_g_mag', [0, 11, 12, 13, 20])):
        g = c.groupby(c[key] if bins is None else pd.cut(c[key], bins), observed=True)
        for k, s in g: print(f'  {lab} {str(k):22s} {summ(s.dP_sigma)}')
    t = c.dropna(subset=['p_line'])
    for lab, s in (('timing departs from a line', t[t.p_line < 1e-3]), ('timing on a line', t[t.p_line >= 1e-3])):
        print(f'  {lab:31s} {summ(s.dP_sigma)}')
    out = c[c.dP_sigma.abs() > 3].sort_values('dP_sigma')
    print('\nConfirmed rows beyond 3 sigma:')
    for _, r in out.iterrows():
        pl = '' if pd.isna(r.p_line) else f'  timing p_line {r.p_line:.1e}'
        rid = r.review_id if isinstance(r.review_id, str) else '(no review id)'
        print(f'  {rid}  TIC {int(r.tic):10d}  {r.solution:16s} DR4 P {r.gaia_P:.6f} +- {r.gaia_eP:.6f}  e {r.eccentricity:.2f}  pull {r.dP_sigma:+.1f}{pl}')


if __name__ == '__main__':
    main()
