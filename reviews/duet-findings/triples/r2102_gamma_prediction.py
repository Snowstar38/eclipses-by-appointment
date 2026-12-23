"""R2102: the systemic (outer-orbit) velocity of the eclipsing pair, and of the third star, that the coplanar three-body
solution (compact_dr4.py R2102 joint, node 0; r2102-dr4-joint.json) predicts over Gaia DR4's span (2014-07-25 to
2020-01-20, BTJD -136 to 1869), written before DR4's epoch velocities of the star have been looked at here, as a test.
etv_nbody's frame has the observer at +z (an eclipse is later when the pair's centre of mass has z < 0), so a radial velocity
(positive receding) is -v_z.  Printed: semi-amplitudes and the dates of the extremes in the span; written:
r2102-dr4-gamma-prediction.csv (BTJD, pair centre-of-mass and third-star radial velocity relative to the system, km/s).
If DR4's velocities follow the pair's light (the third star gives 0.05-0.08 of it, compact-light-output.txt), they should
show the pair's curve on top of the 13.34-d inner orbit.
Run from the repository root:  python3 reviews/duet-findings/triples/r2102_gamma_prediction.py > reviews/duet-findings/triples/r2102-gamma-prediction-output.txt"""
import os, sys, json, math, csv
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
argv = sys.argv; sys.argv = ['etv_nbody.py', 'R2102']
import etv_nbody as E  # noqa: E402
sys.argv = argv
KMS = 1731.456837
J = [z for z in json.load(open(os.path.join(HERE, 'r2102-dr4-joint.json')))['joint'] if z['node'] == 0][0]
E.OUTER_NODE = 0.0
sim = E.build(J['x']); ps = sim.particles
T = np.arange(-140.0, 1872.0, 2.0); out = []
sim.integrate(T[0], exact_finish_time=1)   # etv_nbody's sims start at EP and integrate both ways
for t in T:
    sim.integrate(t, exact_finish_time=1)
    m1, m2, m3 = ps[0].m, ps[1].m, ps[2].m
    v12 = -(m1*ps[0].vz + m2*ps[1].vz)/(m1 + m2)*KMS; v3 = -ps[2].vz*KMS
    out.append((t, v12, v3))
A = np.array(out)
print(f"R2102 joint solution, node 0: P2 {J['P']:.2f} d, e2 {J['e']:.3f}, m3 {J['m3']:.3f} Msun (times chi2 {J['times_chi2']:.1f})")
print(f'pair centre of mass: {A[:, 1].min():+.2f} to {A[:, 1].max():+.2f} km/s (semi-amplitude {np.ptp(A[:, 1])/2:.2f}); '
      f'third star {A[:, 2].min():+.2f} to {A[:, 2].max():+.2f} km/s')
from astropy.time import Time
for lab, col in (('pair maxima (receding)', 1),):
    v = A[:, col]; idx = [i for i in range(1, len(v) - 1) if v[i] >= v[i - 1] and v[i] >= v[i + 1]]
    print(f'  {lab}: ' + ', '.join(f"BTJD {A[i, 0]:.0f} ({Time(A[i, 0] + 2457000, format='jd').iso[:10]})" for i in idx))
with open(os.path.join(HERE, 'r2102-dr4-gamma-prediction.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['btjd', 'v_pair_kms', 'v_third_kms'])
    for t, a, b in out: w.writerow([f'{t:.1f}', f'{a:.3f}', f'{b:.3f}'])
