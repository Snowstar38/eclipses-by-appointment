"""R3495 (TIC 428067995): can Gaia DR4's outer orbit tilt the eclipsing pair as fast as its eclipse shapes say?
The second-look follow-up's physical eclipse model (third-bodies/tic428067995/epochs.csv) gives |cos i| 0.0379, 0.0341,
0.0325 in 2019.87, 2022.86, 2024.85 (a weighted line through them is printed). The precession a third body drives is
integrated here (rebound IAS15): the pair (2.5 + 1.55 Msun, the follow-up's 4.05 Msun; P 5.40611 d, e 0.094, omega 91 deg)
at i 88 deg, node 0; the third body (2.8 Msun from r3495_dr4.py's k; 2.3 and 3.5 as checks) on DR4's outer orbit (P 2557.8 d,
e 0.412, omega 298.6, i 80.75 deg) at node difference DOM on a grid, its phase from DR4's periastron (BTJD 300.4); the pair's sky inclination is read every ~30 d over
2019.9-2024.9 and a line fitted. python3 r3495_tilt.py   (about 2 min)"""
import os, csv, math
import numpy as np, rebound
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', '..', '2026-12-20-next-400-second-look', 'third-bodies', 'tic428067995')
G = 2.959122082855911e-4
ep = list(csv.DictReader(open(os.path.join(SRC, 'epochs.csv'))))
y = np.array([float(r['year']) for r in ep]); c = np.array([float(r['cos_i']) for r in ep]); e = np.array([float(r['cos_i_err']) for r in ep])
w = 1/e**2; A = np.c_[np.ones(3), y - 2022.5]; C = np.linalg.inv(A.T @ (A*w[:, None])); p = C @ A.T @ (w*c); r = (c - A @ p)/e
sl, se = p[1], math.sqrt(C[1, 1])*max(1, math.sqrt(float(r @ r)))
print(f'measured |cos i|: ' + ', '.join(f'{a:.2f} {b:.4f}+-{d:.4f}' for a, b, d in zip(y, c, e)) +
      f'; line {sl:+.5f} +- {se:.5f} per yr (chi2 {float(r @ r):.1f} for 1) = {math.degrees(sl/math.sqrt(1 - p[0]**2)):+.4f} deg/yr in i')
T0 = 1810.0; ts = np.linspace(1810, 3640, 60)
for m3 in (2.3, 2.8, 3.5):
    out = []
    for dom in range(0, 360, 30):
        sim = rebound.Simulation(); sim.G = G; sim.integrator = 'ias15'
        sim.add(m=2.5); sim.add(m=1.55, P=5.40611, e=0.094, omega=math.radians(91), inc=math.radians(88), Omega=0.0)
        sim.add(m=m3, P=2557.8, e=0.412, omega=math.radians(298.6 - 180), inc=math.radians(80.75), Omega=math.radians(dom), M=2*math.pi*(T0 - 300.434)/2557.8)
        sim.move_to_com(); sim.t = T0; inc = []
        for t in ts:
            sim.integrate(t); o = sim.particles[1].orbit(primary=sim.particles[0]); inc.append(math.degrees(o.inc))
        rate = np.polyfit((ts - T0)/365.25, inc, 1)[0]
        j = math.degrees(math.acos(math.cos(math.radians(88))*math.cos(math.radians(80.75)) + math.sin(math.radians(88))*math.sin(math.radians(80.75))*math.cos(math.radians(dom))))
        out.append(f'DOM {dom:3d} (mutual {j:5.1f}): {rate:+.4f}')
    print(f'm3 {m3} Msun, pair inclination drift (deg/yr) by node difference: ' + '; '.join(out))
