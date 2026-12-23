"""R1485 (TIC 357041465): what the best three-body solution of its TESS eclipse times (r1485-dr4-free.json, compact_dr4.py
R1485 free) says against Gaia DR4's Orbital outer orbit (P 78.59 +- 0.23 d, T_peri BTJD 368.0 +- 13.2, a0 0.0635 +- 0.0070
mas at parallax 2.083 mas): the solution's mean outer period over BTJD 300-4600 (longitude of the third body about the
pair's centre) and its periastron passages next to DR4's epoch; the third star's share of the light that DR4's photocentre
orbit then needs (photocentre = (m3/M - beta3) a2 for a luminous third star); the outer conjunctions inside the TESS sectors
(where a tertiary eclipse could fall); and the solution's primaries in early 2027 against a line through the TESS
primaries (R1485 has no TESS sector after 93 in tess-point, so these are for the ground).
Run from the repository root:  python3 reviews/duet-findings/triples/r1485_outer.py > reviews/duet-findings/triples/r1485-outer-output.txt"""
import os, sys, math, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
argv = sys.argv; sys.argv = ['etv_nbody.py', 'R1485']
import etv_nbody as E  # noqa: E402
sys.argv = argv
DR4 = dict(P=78.59044, eP=0.23112, Tp=936.875 - 20.96263, eTp=13.1654, a0=0.06354, ea0=0.00696, plx=2.08275)
SECTORS = {38: (2333.9, 2360.6), 39: (2361.8, 2389.7), 65: (3068.7, 3096.6), 66: (3097.7, 3124.2), 93: (3829.9, 3856.0)}
d = json.load(open(os.path.join(HERE, 'r1485-dr4-free.json')))
b = min(d['free'], key=lambda z: z['chi2']); x = b['x']; E.OUTER_NODE = math.radians(b['node'])
print(f"best solution: node {b['node']} deg, chi2 {b['chi2']:.1f} for {len(E.TOB)} times; osculating P2 {b['P']:.2f} d, e2 {b['e']:.3f}, "
      f"m3 {b['m3']:.3f} Msun (pair {E.M1} + {E.M2})")
sim = E.build(x); sim.integrate(300.0)
ts = np.arange(300.0, 4600.0, 0.25); lam, rr, conj = [], [], []; px = None
for t in ts:
    sim.integrate(t, exact_finish_time=1); ps = sim.particles; M12 = ps[0].m + ps[1].m
    cx = (ps[0].m*ps[0].x + ps[1].m*ps[1].x)/M12; cz = (ps[0].m*ps[0].z + ps[1].m*ps[1].z)/M12
    rx, rz = ps[2].x - cx, ps[2].z - cz; lam.append(math.atan2(rz, rx)); rr.append(math.hypot(rx, rz))
    if px is not None and np.sign(px) != np.sign(rx): conj.append((t - 0.125, 'third body in front' if rz > 0 else 'third body behind'))
    px = rx
lam = np.unwrap(lam); rr = np.array(rr)
Pm = 2*math.pi*(ts[-1] - ts[0])/abs(lam[-1] - lam[0])
peri = [ts[i] for i in range(1, len(ts) - 1) if rr[i] < rr[i - 1] and rr[i] < rr[i + 1]]
print(f"mean outer period over BTJD 300-4600: {Pm:.2f} d (DR4 {DR4['P']:.2f} +- {DR4['eP']:.2f}; {(Pm - DR4['P'])/DR4['eP']:+.1f} sigma); "
      f"mean periastron-to-periastron {np.mean(np.diff(peri)):.2f} d")
near = [p for p in peri if abs(p - DR4['Tp']) < 60]
print('periastron passages next to DR4\'s (BTJD %.1f +- %.1f): ' % (DR4['Tp'], DR4['eTp']) +
      ', '.join(f'{p:.1f} ({(p - DR4["Tp"])/DR4["eTp"]:+.1f} sigma)' for p in near))
M = E.M1 + E.M2 + b['m3']; a2 = (E.G*M*(Pm/(2*math.pi))**2)**(1/3); q3 = b['m3']/M; aph = DR4['a0']/DR4['plx']
print(f"outer a {a2:.3f} au, m3/M {q3:.3f}; DR4's photocentre orbit {aph:.4f} +- {DR4['ea0']/DR4['plx']:.4f} au = |m3/M - beta3| a2, "
      f"so the third star gives beta3 = {q3 - aph/a2:.2f} or {q3 + aph/a2:.2f} of the G-band light (a dark third body would make it {q3*a2:.3f} au)")
L = [m**4 for m in (E.M1, E.M2, b['m3'])]
print(f"main-sequence luminosities (L ~ M^4) give the third star {L[2]/sum(L):.2f} of the light")
for t, k in conj:
    for s, (a, bb) in SECTORS.items():
        if a <= t <= bb: print(f'outer conjunction in sector {s}: BTJD {t:.2f}, {k}')
tp = E.TOB[E.KIND == 'P']; n = np.round((tp - tp[0])/E.P1); c = np.linalg.lstsq(np.vstack([np.ones_like(n), n]).T, tp, rcond=None)[0]
sim = E.build(x); ev = []
for t0 in np.arange(4466.0, 4560.0, 2.0): ev += [z for z in E.conj(sim, t0, t0 + 2.0) if z[1] == 'P']
oc = [(t - (c[0] + round((t - c[0])/c[1])*c[1]))*1440 for t, _, _ in ev]
print(f'line through the TESS primaries: T0 BTJD {c[0]:.5f}, P {c[1]:.6f} d; the solution\'s primaries over BTJD 4466-4560 (2027 January-April) '
      f'run {min(oc):+.0f} to {max(oc):+.0f} min from it:')
print('  ' + ', '.join(f'{t:.4f} ({o:+.0f})' for (t, _, _), o in zip(ev, oc)))
print('outer conjunctions BTJD 4466-4831: ' + ', '.join(f'{t:.1f} ({k})' for t, k in conj if 4466 < t < 4831))
