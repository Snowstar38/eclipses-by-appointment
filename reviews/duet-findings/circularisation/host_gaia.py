"""The host rows whose TIC star cannot be the eclipsed star, checked with Gaia DR3's own radii.

Run from the repository root:
    python3 reviews/duet-findings/circularisation/host_gaia.py
Needs numpy and pandas. Writes host-gaia-output.txt here.

host-gaia.csv holds Gaia DR3 RUWE, parallax and the FLAME and GSP-Phot radii for the eight rows
host_edge.py flags (errata's query). For each Gaia radius this gives R1/R_L with the same lobes as
host_edge.py: nominal (TIC mass, or 1.4 Msun, q = 0.5) and generous (M1 = 3 Msun where TIC gives no
mass, 1.3 x TIC mass otherwise, q = 0.05), and the primary mass the star would need to fit inside the
generous lobe (q = 0.05). For eccentric rows (Earthshine's real secondary, |e cos w| > 0.05, a lower bound on e)
the lobe at periastron is smaller by (1 - e), so the periastron columns divide the generous filling by (1 - |e cos w|) and the
fitting mass grows by (1 - |e cos w|)^-3; the true e can only be larger. R1539's pixel test (Sol, three TESScut sectors) is summarised in the output.
"""
import os
import numpy as np, pandas as pd
from host_edge import fill

HERE = os.path.dirname(os.path.abspath(__file__))


def mass_to_fit(R, P):
    # R/R_L scales as M1^(-1/3) at fixed q, so the fitting mass follows from any one evaluation
    f, _ = fill(R, 1.0, 0.05, P)
    return f ** 3


def main():
    out = open(os.path.join(HERE, 'host-gaia-output.txt'), 'w')
    def p(*a): print(*a); print(*a, file=out)
    he = pd.read_csv(os.path.join(HERE, 'host-edge.csv')).set_index('review_id')
    g = pd.read_csv(os.path.join(HERE, 'host-gaia.csv')).set_index('review_id')
    p('Gaia DR3 radii against the Roche lobe at the eclipse period (lobes as in host_edge.py)\n')
    p('id      P (d)   RUWE   TIC R   FLAME   GSP-Phot   R/R_L nominal (TIC|FLAME|GSP)   generous (TIC|FLAME|GSP)   at periastron (TIC|FLAME|GSP)   M1 to fit at periastron (TIC|FLAME|GSP)  |e cos w|')
    for rid, r in g.iterrows():
        h = he.loc[rid]
        M1 = 1.4 if np.isnan(h.mass) else h.mass
        Mg = 3.0 if np.isnan(h.mass) else 1.3 * h.mass
        cols = []
        for R in (h.rad, r.radius_flame, r.radius_gspphot):
            cols.append((fill(R, M1, 0.5, h.P_d)[0], fill(R, Mg, 0.05, h.P_d)[0], mass_to_fit(R, h.P_d)) if R == R else (np.nan,) * 3)
        ew = abs(h.ecosw) if (h.sec_real and abs(h.ecosw) > 0.05) else 0.0
        f = lambda x: '   -  ' if np.isnan(x) else '%6.2f' % x
        m = lambda x: '    -  ' if np.isnan(x) else '%7.1f' % x
        p('%-6s %6.3f  %5.2f  %6.1f  %6s  %8s   %s %s %s        %s %s %s        %s %s %s        %s %s %s    %s' % (
            rid, h.P_d, r.ruwe, h.rad, f(r.radius_flame), f(r.radius_gspphot),
            f(cols[0][0]), f(cols[1][0]), f(cols[2][0]), f(cols[0][1]), f(cols[1][1]), f(cols[2][1]),
            f(cols[0][1] / (1 - ew)), f(cols[1][1] / (1 - ew)), f(cols[2][1] / (1 - ew)),
            m(cols[0][2] / (1 - ew) ** 3), m(cols[1][2] / (1 - ew) ** 3), m(cols[2][2] / (1 - ew) ** 3),
            '%.2f' % ew if ew else 'circular or no secondary'))
    p('\nRUWE above 1.4 marks a poor single-star astrometric fit; R1136 at 7.22 also has FLAME and GSP-Phot radii a factor 4 apart.')
    p("R1539 (Sol, TESScut 25x25 px, sectors 54, 80, 81): the primary's summed loss over the whole cutout is 7.22, 7.10 and 7.60 ppt "
      "(light curve 7.21); 95% of the deficit within 6 px lies on the saturated footprint; the compact-fit position moves 44-53 arcsec "
      "between CCD 3 (s54, s81; 7-8 arcsec apart) and CCD 4 (s80); all TIC stars within 40 arcsec together can remove 4.2 ppt of the "
      "target's flux. The offset free fits are the saturation trail, and the eclipse is inside the target's footprint.")
    out.close()


if __name__ == '__main__':
    main()
