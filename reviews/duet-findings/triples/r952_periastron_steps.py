"""R952 (TIC 143021460, 6.359 d): does its eclipse-duration change come in steps at the periastra of Gaia DR4's tertiary
orbit? DR4 has the outer orbit twice on the same source (house pull of December 20; renumbered in DR4 to
4860245091633956224): `Orbital` P 656.75 +- 2.18 d, T_p 188.56 +- 5.25 d from J2017.5, e 0.534 +- 0.042, i 80.6 deg,
and `SB1SB1` (NssMultipleOrbits) P 667.2 +- 8.3 d, T_p 184.1 +- 7.3 d, e 0.581 +- 0.079, K 10.85 +- 1.77 km/s (mass
function 0.048 Msun). The durations (triples/duration-drift-2026.csv; the entry under Triples) are T14 5.96 h in sector
31, 4.93 h in sector 97 and 4.90 h in sectors 105-107. Part 1 lists DR4's periastra against those sectors. Part 2 is a
three-body integration (rebound IAS15) of a 1.2 + 1.0 Msun pair at 6.359 d with a 0.75 Msun tertiary on DR4's
astrometric orbit, outer orbit tilted 20 deg from the pair's, and reports how the pair's inclination changes inside and
outside +-60 d of each periastron (the shape of the change, not its size, which depends on the unknown geometry).
pip install rebound numpy astropy.  Run from the repository root:
  python3 reviews/duet-findings/triples/r952_periastron_steps.py > reviews/duet-findings/triples/r952-periastron-steps-output.txt"""
import math, numpy as np, rebound
from astropy.time import Time
G = 2.959122082855911e-4
A = dict(P=656.7458735385104, eP=2.1791269779205322, T=188.56395794413595 + 936.875, eT=5.247446060180664, e=0.5344548054816595)
S = dict(P=667.2209897826152, eP=8.298885345458984, T=184.14304166120525 + 936.875, eT=7.3270673751831055, e=0.5812061016972446)
SECT = {31: (2144.5, 2169.0), 97: (3945.0, 3970.0), 105: (4200.0, 4226.0), 107: (4253.0, 4280.0)}
iso = lambda b: Time(b + 2457000, format='jd').iso[:10]
print('Part 1. DR4 periastra of the tertiary (BTJD, date) from both solutions:')
for n in range(1, 7):
    ta, ea = A['T'] + n*A['P'], math.hypot(A['eT'], n*A['eP']); ts, es = S['T'] + n*S['P'], math.hypot(S['eT'], n*S['eP'])
    print(f'  n {n}: astrometric {ta:7.1f} +- {ea:4.1f} ({iso(ta)}); spectroscopic {ts:7.1f} +- {es:4.1f} ({iso(ts)})')
for s, (a, b) in SECT.items():
    ph = ((a + b)/2 - A['T']) % A['P']; d = min(ph, A['P'] - ph)
    print(f'  sector {s} (BTJD {a:.0f}-{b:.0f}): {d:.0f} d from the nearest astrometric periastron')
print('  between sectors 31 and 97: periastra ' + ', '.join(f"{A['T'] + n*A['P']:.0f}" for n in range(1, 7) if 2169 < A['T'] + n*A['P'] < 3945)
      + '; between 97 and 107: ' + (', '.join(f"{A['T'] + n*A['P']:.0f}" for n in range(1, 7) if 3970 < A['T'] + n*A['P'] < 4253) or 'none'))
# Part 2: shape of the inclination change in a three-body model
m1, m2, m3 = 1.2, 1.0, 0.75
sim = rebound.Simulation(); sim.G = G; sim.integrator = 'ias15'; sim.t = A['T']
sim.add(m=m1); sim.add(m=m2, P=6.359076, e=0.0, inc=math.radians(88.0), Omega=0.0, l=0.0)
sim.add(m=m3, P=A['P'], e=A['e'], inc=math.radians(88.0 - 20.0), Omega=math.radians(5.0), omega=math.radians(204.4), T=A['T'])
sim.move_to_com()
ts = np.arange(A['T'], A['T'] + 4*A['P'], 2.0); inc = []
for t in ts:
    sim.integrate(t, exact_finish_time=1); inc.append(math.degrees(sim.particles[1].orbit(primary=sim.particles[0]).inc))
inc = np.array(inc); ph = ((ts - A['T']) % A['P']); near = (ph < 60) | (ph > A['P'] - 60)
d = np.diff(inc); nm = near[1:]
print(f'Part 2. three-body model ({m1}+{m2}+{m3} Msun, mutual inclination 20 deg), pair inclination over four outer orbits: '
      f'{inc[0]:.3f} -> {inc[-1]:.3f} deg')
print(f'  share of the net change that happens within +-60 d of periastron (18% of the orbit): {d[nm].sum()/d.sum():.2f}')
for n in range(4):
    a = A['T'] + n*A['P']; m = (ts >= a) & (ts < a + A['P']); x = inc[m]; p_ = ph[m]
    print(f'  orbit {n}: change {x[-1]-x[0]:+.3f} deg; within 60 d after periastron {np.interp(60, p_, x) - x[0]:+.3f}, '
          f'from 60 d after to 60 d before the next {np.interp(A["P"]-60, p_, x) - np.interp(60, p_, x):+.3f}, last 60 d {x[-1] - np.interp(A["P"]-60, p_, x):+.3f}')
