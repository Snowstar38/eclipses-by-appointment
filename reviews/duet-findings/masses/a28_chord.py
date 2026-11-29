"""A28: can Gaia's SB2 pair make the tabled eclipse and still hold the 8 Rsun giant that sets the system's light?

Inputs: Gaia's SB2 orbit (masses/sb2-masses.csv: a sin i, e; omega from sb2-eclipsing.csv), the paper's eclipse
(P 51.37333 d, primary 20.5%, secondary 5%, duration 34.1 h; Table A1c) and the TIC row (masses/tic-records.csv).
1. The chord: a 34.1-h eclipse on Gaia's separation fixes (R1 + R2)^2 - d^2 = half-chord^2 (sky speed at the faster
   conjunction, which allows the most room).
2. Over all pairs (R_E, R_C) with that chord (uniform disks; companion surface brightness 0.24 of the eclipsed star's,
   from the depth ratio; overlap x 1, and x 1.3 as a generous limb-darkening allowance): the brightest pair whose own
   light gives the 20.5% primary, and the most light the system can have, third light included (overlap / depth),
   each as the radius of one star at the eclipsed star's surface brightness; and whether any such pair holds a star
   of 7.5 Rsun or more.
3. The system's light from the parallax, and the duration an 8 Rsun star would give on Gaia's orbit.
Run from the repository root: python3 reviews/duet-findings/masses/a28_chord.py
Needs numpy and pandas. Writes a28-chord-output.txt here.
"""
import os, sys
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from sb2_chord_light import overlap

P, T14, D1, D2 = 51.37333, 34.1/24, 0.205, 0.05


def main():
    out = open(os.path.join(HERE, 'a28-chord-output.txt'), 'w'); say = lambda *x: print(*x, file=out)
    g = pd.read_csv(os.path.join(HERE, 'sb2-masses.csv')).set_index('review_id').loc['A28']
    w = np.radians(pd.read_csv(os.path.join(HERE, 'sb2-eclipsing.csv')).set_index('review_id').loc['A28', 'omega'])
    t = pd.read_csv(os.path.join(HERE, 'tic-records.csv'), dtype={'ID': str}).set_index('ID').loc['145034339']
    a = g.asini_Rsun; S = D2/D1
    say(f'A28: Gaia SB2 P {g.P:.3f} d, e {g.e:.3f}, K1 {g.K1:.1f} +- {g.K1_err:.1f}, K2 {g.K2:.1f} +- {g.K2_err:.1f} km/s, a sin i {a:.1f} Rsun, '
        f'M sin3i {g.M1sin3i:.2f} + {g.M2sin3i:.2f} Msun; eclipse P {P} d, depths {D1:.1%} and {D2:.1%}, T14 {T14*24:.1f} h')
    MG = t.GAIAmag + 5*np.log10(t.plx/100) - 2.7*t.ebv
    say(f'TIC: G {t.GAIAmag:.2f}, BP-RP {t.gaiabp - t.gaiarp:.2f}, parallax {t.plx:.3f} +- {t.e_plx:.3f} mas ({t.e_plx/t.plx:.1%}), '
        f'E(B-V) {t.ebv:.3f}: M_G = {MG:.2f}; Teff {t.Teff:.0f} K, R {t.rad:.2f} Rsun (single star)')
    v = max(1 + g.e*np.cos(np.pi/2 - w), 1 + g.e*np.cos(1.5*np.pi - w))/np.sqrt(1 - g.e**2)
    half = np.pi*T14/P*a*v
    say(f'\n1. half-chord {half:.2f} Rsun')
    RE, RC = np.meshgrid(np.linspace(0.05, 40, 1200), np.linspace(0.05, 40, 1200)); s = RE + RC; ok = s > half
    d = np.sqrt(np.where(ok, s**2 - half**2, 0)); L = RE**2 + S*RC**2
    for F in (1.0, 1.3):
        A = F*overlap(RE, RC, d)/np.pi; good = ok & (A/L >= D1)
        Lp = np.where(good, L, 0); i = np.unravel_index(Lp.argmax(), Lp.shape)
        T = np.where(good, A/D1, 0); j = np.unravel_index(T.argmax(), T.shape)
        big = good & ((RE >= 7.5) | (RC >= 7.5))
        say(f'2. limb-darkening allowance {F}: brightest pair on its own light {np.sqrt(Lp[i]):.2f} Rsun (R_E {RE[i]:.2f}, R_C {RC[i]:.2f}); '
            f'most system light with third light {np.sqrt(T[j]):.2f} Rsun (R_E {RE[j]:.2f}, R_C {RC[j]:.2f}, d {d[j]:.2f}, pair {L[j]/T[j]:.0%} of the light); '
            f'pairs with a star of 7.5 Rsun or more: {int(big.sum())}')
    say(f'3. the system: {t.rad:.2f} Rsun at {t.Teff:.0f} K; an {t.rad:.2f} Rsun star on Gaia\'s orbit eclipses for '
        f'{P/np.pi*np.arcsin((t.rad*(1 + np.sqrt(D1)))/a)/v*24:.0f} h centrally (companion at the smallest radius the depth allows)')
    out.close()


if __name__ == '__main__':
    main()
