"""R3244: how far light travel across the 8.419-d inner orbit moves the secondary eclipse against the primaries.
The joint fits (r3244_joint_leaveout.py) compare the four measured secondary offsets with an orbit seen without light
time across the pair. The secondary then arrives later than the geometric phase by 2 (a2 - a1) sin i / c (Kaplan 2010,
ApJ 717, L108: (P/pi c)(K2 - K1)), a1, a2 the two stars' orbits about the pair's centre, here with the pair of
r3244_nbody.py (1.2 + 0.27 Msun) and |cos i| about 0.06. Printed: the delay, the shift in e cos w it would mimic
((pi/2) times the phase shift), and the delay against each measured offset's error (r3244-secondary-output.txt, esw 0).
Run from the repository root:  python3 reviews/duet-findings/triples/r3244_romer.py > reviews/duet-findings/triples/r3244-romer-output.txt"""
import math
P, M1, M2 = 8.419009, 1.2, 0.27
AU_S = 499.004784
a = (M1 + M2)**(1/3)*(P/365.25)**(2/3)                     # au
a1, a2 = a*M2/(M1 + M2), a*M1/(M1 + M2)
si = math.sqrt(1 - 0.06**2)
dt = 2*(a2 - a1)*si*AU_S                                    # s
dphi = dt/(P*86400)
print(f'R3244 inner orbit: a {a:.4f} au (a1 {a1:.4f}, a2 {a2:.4f}); secondary light-travel delay {dt:.1f} s = {dt/60:.2f} min')
print(f'  as a phase shift {dphi:.2e}, which would read as e cos w {math.pi/2*dphi:+.2e} (the model holds e cos w at -0.0115)')
for lab, err_h in (('2018.6', 0.07), ('2020.7', 0.08), ('2023.6', 0.04), ('2025.6', 0.07)):
    print(f'  offset {lab}: error {err_h*60:.1f} min, delay {dt/60/(err_h*60):.2f} of it')
print(f'  the four together: the mean offset moves {dt/60:.2f} min against its {60/math.sqrt(sum(1/e**2 for e in (0.07, 0.08, 0.04, 0.07))):.1f}-min error')
