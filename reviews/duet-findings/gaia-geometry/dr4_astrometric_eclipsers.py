"""Gaia DR4's astrometric orbits of six eclipsing giants against their eclipses: is the inclination one that
eclipses, and is the photocentre orbit the size that the spectroscopic orbit, the parallax and the companion's
light give?

Run from the repository root: python3 reviews/duet-findings/gaia-geometry/dr4_astrometric_eclipsers.py
(writes dr4-astrometric-eclipsers-output.txt).

DR4 values are quoted from the house's reads of ESA's archive (Fable 5.1, Duet\\from-house-run92-94\\README.md and
README-run94.md; reviews/2026-12-04-fable51-dec4-asks/ for TIC 220635855): the astrometric inclination, a0/a1
(photocentre over the giant's orbit from K1, P, e and DR4's parallax) and the parallaxes of DR4 and DR3.
Eclipse constraints come from the catalogue's entries: fitted inclinations where a model exists, otherwise the
inclination below which no eclipse happens, from the central duration, cos i_min ~ pi T14 / P (a generous bound).
Expected a0/a1 for a companion of light share beta (from the occultation depth, which for a total occultation is
the companion's share in the TESS band) and mass fraction B = M2/(M1 + M2) (mass function at the measured i with
M1 = 1.3 Msun): 1 - beta/B."""
import math, os
OUT = []
def P_(s): print(s); OUT.append(s)
# tic: i_astro, err, a0/a1, err, plx DR4, plx DR3, f(M), P (d), occultation depth (ppt), eclipse inclination
# (value, err) or (None, i_min from T14)
S = {
    '236899970': (88.94, 1.97, 0.943, 0.035, 1.9881, 2.021, 0.2110, 42.791, 21.0, (88.5, 1.5)),   # Earthshine: b 0-0.25 at R1/a 0.205
    '220635855': (88.7, 4.2, 0.98, 0.07, 0.5722, 0.6195, 0.1954, 55.503, 16.0, (86.92, 0.42)),   # batman fit
    '143328896': (80.2, 3.8, 0.96, 0.06, 3.4487, None, 0.0196, 21.693, 1.4, (87.5, 2.0)),        # 27-h transit, b ~ 0.3
    '231922372': (82.5, 5.7, 1.06, 0.12, 0.6465, None, 0.0949, 38.885, 5.3, (None, 56.5)),
    '126448292': (85.4, 6.4, 0.96, 0.12, 0.5283, 0.5936, 0.1273, 58.270, 9.0, (None, 79.9)),
    '283695353': (94.4, 5.1, 1.07, 0.10, 1.1067, 1.1767, 0.0792, 27.238, 13.0, (None, 35.4)),
}
def m2(fm, m1, i):
    s = math.sin(math.radians(i)); lo, hi = 0.001, 10
    for _ in range(80):
        m = (lo + hi)/2
        if (m*s)**3/(m1 + m)**2 > fm: hi = m
        else: lo = m
    return m
P_('TIC        i_astro       eclipse i            pull  | a0/a1 (DR4 plx)  expected  pull | at DR3 plx')
zs, num, den, num3, den3 = [], 0, 0, 0, 0
for t, (ia, ei, r, er, p4, p3, fm, P, occ, ie) in S.items():
    i_f = 180 - ia if ia > 90 else ia
    if ie[0] is not None:
        z = (i_f - ie[0])/math.hypot(ei, ie[1]); etxt = f'{ie[0]:.1f} +- {ie[1]:.1f}'
    else:
        imin = math.degrees(math.acos(min(1, math.pi*ie[1]/24/P))); etxt = f'>= {imin:.1f} (T14 {ie[1]} h)'
        z = min(0, (i_f - imin)/ei)
    zs.append(z)
    M2 = m2(fm, 1.3, ie[0] if ie[0] else 88); B = M2/(1.3 + M2); exp = 1 - occ/1e3/B
    zr = (r - exp)/er; num += r/er**2; den += 1/er**2
    t3 = ''
    if p3:
        r3 = r*p4/p3; num3 += r3/er**2; den3 += 1/er**2; t3 = f'{r3:.3f} (DR3 parallax {(p3/p4 - 1)*100:+.1f}% larger)'
    P_(f'{t}  {ia:5.1f} +- {ei:3.1f}   {etxt:20s}  {z:+.1f}  | {r:.3f} +- {er:.3f}    {exp:.3f}   {zr:+.1f} | {t3}')
P_(f'inclination pulls: rms {math.sqrt(sum(z*z for z in zs)/len(zs)):.2f}, largest {min(zs):+.1f} (one-sided against the eclipse bound where no fit exists)')
P_(f'a0/a1 weighted mean {num/den:.3f} +- {den**-0.5:.3f} at DR4 parallaxes; the four with DR3 parallaxes give {num3/den3:.3f} at DR3\'s '
   f'(expected 0.95-0.99 from the companions\' light)')
open(os.path.join('reviews/duet-findings/gaia-geometry', 'dr4-astrometric-eclipsers-output.txt'), 'w').write('\n'.join(OUT) + '\n')
