"""Can Gaia DR4's outer orbit drive the measured duration drift? For R114 and R969 (DR4 outer orbits in dr4-orbits.csv,
R969's masses in dr4-masses.csv) and R952 (DR4 Orbital solution from the house's pull, given below), the quadrupole nodal precession of the inner orbit about the outer,
  dOmega/dt = (3/4) (2 pi / P_in) (m3 / M) (P_in / P_out)^2 (1 - e_out^2)^(-3/2) cos i_m,
moves the sky inclination of the eclipsing pair by at most dOmega/dt sin i_m sin I_out per unit time (I_out = DR4's
inclination). The impact parameter b = (a/R1) cos i then changes at (a/R1) di/dt, and the eclipse duration, with
T14 proportional to sqrt((1 + k)^2 - b^2), at dT/T = b db / ((1 + k)^2 - b^2). Printed: the largest dT/T per year
over i_m (cos i_m sin i_m = 1/2 at most) for a grid of b / (1 + k), against the measured drift
(duration-drift.csv). Masses and radii are round values, given below; the point is the order of magnitude.
Run from the repository root: python3 reviews/duet-findings/triples/duration_drift_tertiary.py
"""
import os, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
G_AU = 4 * np.pi**2   # au^3 / (Msun yr^2)
RSUN_AU = 0.00465047

# row: P_in (d), pair mass M12, tertiary m3 (Msun), primary radius R1 (Rsun), radius ratio k, assumption note
SYS = {'R114': dict(P_in=5.28744, M12=2.1, m3=0.4, R1=1.6, k=0.7,
                    note='pair mass from Gaia SB1 K1 61.6 km/s and a 1.2 Msun primary; m3 from the photocentre 0.352 au (1.144 mas at 3.25 mas) taken as a dark tertiary'),
       'R969': dict(P_in=1.61272, M12=1.45, m3=0.95, R1=0.85, k=0.9,
                    note="DR4's own masses (spectroscopic star 0.95 Msun = tertiary, companion 1.45 Msun = the pair)"),
       'R952': dict(P_in=6.359076, M12=2.2, m3=0.4, R1=1.6, k=0.7,
                    note='round masses; m3 from the DR3 photocentre 0.283 au (0.658 mas at 2.32 mas) taken as a dark tertiary')}
# outer orbits not in dr4-orbits.csv: Gaia DR4 Orbital solution from the house's pull (reviews/2026-12-08-errata-run98-asks/dr4-orbits.csv)
EXTRA = {'R952': dict(period_d=656.745874, eccentricity=0.534455, inclination_deg=80.561843)}


def main():
    orb = pd.read_csv(os.path.join(HERE, 'dr4-orbits.csv')).set_index('review_id')
    dd = pd.concat([pd.read_csv(os.path.join(HERE, 'duration-drift.csv')), pd.read_csv(os.path.join(HERE, 'duration-drift-two.csv'))]).set_index('row_id')
    for rid, s in SYS.items():
        o = pd.Series(EXTRA[rid]) if rid in EXTRA else orb.loc[rid]; P_out, e, I = o.period_d, o.eccentricity, np.radians(o.inclination_deg)
        M = s['M12'] + s['m3']
        rate = 0.75 * (2 * np.pi / s['P_in'] * 365.25) * (s['m3'] / M) * (s['P_in'] / P_out)**2 * (1 - e**2)**-1.5   # rad/yr per cos i_m
        di = rate * 0.5 * np.sin(I)
        a = (G_AU * s['M12'] * (s['P_in'] / 365.25)**2 / (4 * np.pi**2))**(1 / 3) / RSUN_AU
        db = a / s['R1'] * di
        m = dd.loc[rid]
        print(f"{rid}: DR4 outer P {P_out:.1f} d, e {e:.3f}, I {np.degrees(I):.1f} deg; {s['note']}")
        print(f"   precession period at i_m = 0: {2*np.pi/rate:.0f} yr; largest di/dt {np.degrees(di)*1e3:.1f} mdeg/yr; a/R1 {a/s['R1']:.1f}; largest db/dt {db:.4f} per yr")
        print(f"   measured T14 drift {m.drift_pct_yr:+.3f} % per yr ({m.drift_min_yr:+.2f} +- {m.drift_err:.2f} min/yr)")
        for x in (0.3, 0.5, 0.7, 0.8, 0.9, 0.95):
            b = x * (1 + s['k']); dT = b * db / ((1 + s['k'])**2 - b**2)
            print(f"   b/(1+k) = {x:.2f}: largest |dT/T| {100*dT:.3f} % per yr")


if __name__ == '__main__':
    main()
