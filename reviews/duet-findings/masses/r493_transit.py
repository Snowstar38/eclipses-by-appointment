"""R493 (TOI-7584.01) after the limb-darkened transit fit: where the companion's radius and mass stand.
Run from the repository root:  python3 reviews/duet-findings/masses/r493_transit.py
Writes r493-transit-output.txt here. Needs numpy.

Inputs typed in below, from errata's fit to seven TESS eclipses (quadratic limb darkening integrated over each
exposure, per-event polynomial baselines marginalised, depth de-diluted by the 1.253 from the difference images;
MCMC with 48 walkers, 12,000 steps): k = R2/R* and the host radius the transit's own density gives, circular and
with Gaia's e and omega (no flip: errata's test on 337 eclipsing SB1s). The parallax radius is FLAME's 0.943 Rsun
(TIC 0.939). A third star inside the Gaia source that gives the light the parallax radius needs to come down to the
transit's radius dilutes the eclipse too, so k grows by sqrt(1 + third/host). Old-star radii: Baraffe et al. (2015)
10 Gyr, as in r493_consistency.py; Gaia's K1 and mass draws are that script's.
"""
import os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
RJ = 9.731  # R_Jup per Rsun
k, k_lo, k_hi = 0.10868, 0.0015, 0.0019
hosts = {'parallax (FLAME)': (0.943, 0.0, 0.0), 'transit, circular': (0.784, 0.020, 0.055), "transit, Gaia's e and omega": (0.730, 0.018, 0.051)}
bhac = np.array([[0.072, 0.0836], [0.075, 0.0893], [0.08, 0.0971], [0.09, 0.1093], [0.10, 0.1206], [0.11, 0.1311]])
M2_gaia, K1, eK1 = 0.0659, 5.948, 0.99   # Gaia median M2 (69 M_Jup) and K1 from r493_consistency.py
MJ = 1047.6


def main():
    out = open(os.path.join(HERE, 'r493-transit-output.txt'), 'w')
    def p(*a): print(*a); print(*a, file=out)
    p(f'k = {k} (-{k_lo}/+{k_hi}); impact parameter 0.23 (-0.16/+0.20); the depth no longer limits R2')
    Rpar = hosts['parallax (FLAME)'][0]
    for lab, (R, lo, hi) in hosts.items():
        third = (Rpar / R) ** 2 - 1          # extra light (in host units) the parallax luminosity then holds
        for tl, kk in (('no third light', k), (f'third light {third:.2f} of the host', k * np.sqrt(1 + third))):
            if lab.startswith('parallax') and tl != 'no third light':
                continue
            R2 = kk * R
            m = np.interp(R2, bhac[:, 1], bhac[:, 0], left=np.nan)
            need = K1 * m / M2_gaia
            p(f'{lab:30s} R* {R:.3f} Rsun, {tl:30s}: R2 = {R2 * RJ:.2f} R_Jup ({R2:.4f} Rsun); old star of that radius '
              + (f'{m:.3f} Msun = {m * MJ:.0f} M_Jup, K1 needed {need:.1f} km/s ({(need - K1) / eK1:+.1f} sigma)' if m == m else 'below the 0.072 Msun track (a brown dwarf)'))
    p(f"\nGaia's SB1 alone: M2 {M2_gaia * MJ:.0f} M_Jup (16-84% 56-83); an old 69 M_Jup brown dwarf is about 0.85 R_Jup")
    out.close()


if __name__ == '__main__':
    main()
