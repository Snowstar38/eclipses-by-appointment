"""Which orbit Gaia's arg_periastron belongs to, tested on the eclipses' own signed e cos w and e sin w.
Run from the repository root:  python3 reviews/duet-findings/gaia-geometry/omega_convention.py
Needs numpy and pandas. Reads secondary-compare.csv (secondary_compare.py): e cos w from each secure secondary's
free-centre phase, e sin w from the two eclipses' shapes, both signed with the deeper eclipse (the observed star's)
as the primary. Writes omega-convention-output.txt here.

If omega is the observed star's own, the signs match as given; if it is the companion's relative orbit, both flip.
Gaia errors are scaled by 1.37 (Gaia errors entry).
"""
import os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
SCALE_G = 1.37


def main():
    out = open(os.path.join(HERE, 'omega-convention-output.txt'), 'w')
    def p(*a): print(*a); print(*a, file=out)
    t = pd.read_csv(os.path.join(HERE, 'secondary-compare.csv'))
    for lab, s in (('clean on both eclipses', t[t.clean]), ('all secure secondaries', t)):
        es = np.hypot(s.esinw_gaia_err, s.esinw_ecl_err)   # esinw_gaia_err already carries the 1.37
        ec = s.ecosw_gaia_err
        chi = lambda sg: (((s.esinw_ecl - sg * s.esinw_gaia) / es) ** 2).sum() + (((s.ecosw_ecl - sg * s.ecosw_gaia) / ec) ** 2).sum()
        big = s.ecosw_ecl.abs() > 0.05
        agree = int((np.sign(s.ecosw_ecl) == np.sign(s.ecosw_gaia))[big].sum())
        p(f'{lab} ({len(s)}): chi2 (e sin w and e cos w, {2 * len(s)} terms) {chi(1):.1f} as given against {chi(-1):.1f} with omega + 180 deg; '
          f'e cos w has the same sign in {agree} of {int(big.sum())} with |e cos w| > 0.05 ({", ".join(s.review_id[big])})')
    out.close()


if __name__ == '__main__':
    main()
