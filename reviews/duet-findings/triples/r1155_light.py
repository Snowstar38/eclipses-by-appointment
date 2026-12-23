"""R1155: the third star's share of the light from DR4's photocentre orbit, for each r1155_gaia.py solution.
The photocentre's orbit about the system's centre has a0 = a |f - B| (a the outer relative orbit, B = m3/M the third
star's mass share, f its light share in Gaia's G band), so f = B +- a0/a; a dark third body (f = 0) would show a0 = a B.
Against it, main-sequence light L ~ M^4 for the three stars (no extinction, same band).
Run from the repository root:  python3 reviews/duet-findings/triples/r1155_light.py > reviews/duet-findings/triples/r1155-light-output.txt"""
import os, json
HERE = os.path.dirname(os.path.abspath(__file__))
A0, PLX, F = 0.38261, 2.15825, 0.9935    # DR4 a0 (mas), parallax (mas); mean/osculating period (r1155_mean_period.py)
S = json.load(open(os.path.join(HERE, 'r1155-gaia.json')))
for k, s in S.items():
    sc, fl = (float(v) for v in k.split('_'))
    m1, m2, m3 = 1.3*sc, 1.2*sc, s['m3']; M = m1 + m2 + m3; P = s['P']*F/365.25
    a = (M*P**2)**(1/3); a0 = A0/PLX; B = m3/M
    ms = m3**4/(m1**4 + m2**4 + m3**4)
    print(f'pair {m1:.2f} + {m2:.2f}, m3 {m3:.2f} Msun (floor {fl:.0f} min): a {a:.3f} au, B {B:.3f}; dark third would give a0 {a*B*PLX:.2f} mas '
          f'(DR4 {A0:.3f}); f = {B + a0/a:.2f} or {B - a0/a:.2f}; main-sequence L ~ M^4 gives {ms:.2f}')
