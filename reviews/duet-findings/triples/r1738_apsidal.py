"""R1738 (TIC 75323361, 11.093 d; probable): how fast its eclipses' periastron turns, from the cube eclipse times of sectors
42 (2021) and 92 (2025) (timing/r1738-events.csv, timing/compact_events.py), against what Gaia DR4's Orbital outer orbit
(P 291.9 +- 1.9 d, e 0.20 +- 0.16, i 82.5 +- 2.6 deg, a0 0.246 +- 0.020 mas at parallax 0.839 mas, significance 12.1;
triples/dr4-older-outer-orbits.csv) and general relativity would turn it.
The secondary's phase after its primary gives e cos w (phi2 = 0.5 + (2/pi)(e cos w)(1 + 1/sin^2 i) to first order, i = 90
here), the secondary-to-primary duration ratio (the trapezoids of compact_events.py) e sin w ((Ts - Tp)/(Ts + Tp)); the
change of phi2 between the sectors then gives the turn of w over the interval. The third body's quadrupole rate for a
coplanar orbit, dw/dt = (3/4) n1 (m3/M) (P1/P2)^2 (1 - e2^2)^-3/2, is evaluated for the dark third mass that DR4's photocentre
orbit implies (pair 1.4 + 1.2 Msun assumed: 190- and 136-ppt eclipses of a 1.2-kpc star), and GR's
dw = 6 pi G M / (c^2 a (1 - e^2)) per orbit for the pair alone.
Last, the secondary phase that rate gives in TESS sectors 116 and 134.
Run from the repository root:  python3 reviews/duet-findings/triples/r1738_apsidal.py > reviews/duet-findings/triples/r1738-apsidal-output.txt"""
import os, csv, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
P1, M1, M2 = 11.093299, 1.4, 1.2
DR4 = dict(P=291.916, e=0.1956, a0=0.24577, plx=0.83881)
TS_TP = {42: 7.38/6.06, 92: 7.21/6.20}   # secondary/primary T14 per camera (compact-events-r1738-output.txt: camera 1 = s42, 3 = s92)
ev = list(csv.DictReader(open(os.path.join(HERE, '..', 'timing', 'r1738-events.csv'))))
pri = {int(r['cycle']): (float(r['btjd']), float(r['err_min'])) for r in ev if r['kind'] == 'pri'}
sec = [(int(r['sector']), int(r['cycle']), float(r['btjd']), float(r['err_min'])) for r in ev if r['kind'] == 'sec']
cyc = np.array(sorted(pri)); tp = np.array([pri[c][0] for c in cyc])
# the primaries' own period across the two sectors (cycle count fixed by the tabled period)
Pp = (tp[-1] - tp[0])/(cyc[-1] - cyc[0])
print(f'primaries: ' + ', '.join(f'n{c} BTJD {pri[c][0]:.5f}' for c in cyc) + f'; mean period between them {Pp:.6f} d (tabled {P1})')
ph = {}
for s, n, t, e in sec:
    c0 = min(cyc, key=lambda c: abs(pri[c][0] - t)); f = ((t - pri[c0][0])/Pp) % 1.0
    ph.setdefault(s, []).append(f)
    print(f'  secondary s{s} n{n} BTJD {t:.5f} +- {e:.2f} min: phase {f:.5f} after primary n{c0}')
out = {}
for s in sorted(ph):
    f = float(np.mean(ph[s])); ecw = (f - 0.5)*math.pi/4; r = TS_TP[s]; esw = (r - 1)/(r + 1)
    e = math.hypot(ecw, esw); w = math.degrees(math.atan2(esw, ecw)) % 360
    out[s] = (f, ecw, esw, e, w)
    print(f'sector {s}: secondary phase {f:.5f}, e cos w {ecw:+.4f}, e sin w {esw:+.4f} (Ts/Tp {r:.3f}), e {e:.3f}, w {w:.1f} deg')
s0, s1 = sorted(out); t0 = np.mean([t for s, n, t, e in sec if s == s0]); t1 = np.mean([t for s, n, t, e in sec if s == s1])
dphi = out[s1][0] - out[s0][0]; dyr = (t1 - t0)/365.25
eav = 0.5*(out[s0][3] + out[s1][3]); wav = math.radians(0.5*(out[s0][4] + out[s1][4]))
# d(e cos w)/dw = -e sin w at constant e
dw = -(dphi*math.pi/4)/(eav*math.sin(wav))
print(f'secondary phase moved {dphi:+.5f} ({dphi*P1*1440:+.0f} min) in {dyr:.2f} yr: at constant e, w turned {math.degrees(dw):+.1f} deg, '
      f'{math.degrees(dw)/dyr:+.1f} deg/yr, an apsidal period of {360/abs(math.degrees(dw)/dyr):.0f} yr')
G = 2.959122082855911e-4; C = 173.1446326846693
a12 = DR4['a0']/DR4['plx']; m3 = 0.3
for _ in range(80):
    a2 = (G*(M1 + M2 + m3)*(DR4['P']/(2*math.pi))**2)**(1/3)/1.0; a2au = a2  # G in au^3/(Msun d^2), so a2 is in au
    m3 = a12*(M1 + M2)/(a2au - a12)
Mt = M1 + M2 + m3
rate = 0.75*(2*math.pi/P1)*(m3/Mt)*(P1/DR4['P'])**2*(1 - DR4['e']**2)**-1.5   # rad/d
print(f'dark third body from DR4 photocentre: m3 {m3:.2f} Msun (a12 {a12:.3f} au, a2 {a2au:.2f} au); coplanar quadrupole apsidal '
      f'rate {math.degrees(rate)*365.25:+.1f} deg/yr (period {360/(math.degrees(rate)*365.25):.0f} yr)')
for q in (0.5, 1.0, 1.5):
    r = 0.75*(2*math.pi/P1)*(q/(M1 + M2 + q))*(P1/DR4['P'])**2*(1 - DR4['e']**2)**-1.5
    print(f'   with m3 {q:.1f} Msun: {math.degrees(r)*365.25:+.1f} deg/yr')
a1 = (G*(M1 + M2)*(P1/(2*math.pi))**2)**(1/3)
gr = 6*math.pi*G*(M1 + M2)/(C**2*a1*(1 - eav**2))   # rad per orbit
print(f'general relativity for the pair alone: {math.degrees(gr)*365.25/P1:.4f} deg/yr (period {360/(math.degrees(gr)*365.25/P1):.0f} yr)')
# carried on at the measured rate (e held at sector 92's): the secondary's phase in TESS sectors 116 and 134 (tess-point)
for s, tmid in ((116, 4505.6), (134, 4998.8)):
    w = math.radians(out[s1][4]) + dw/(t1 - t0)*(tmid - t1); f = 0.5 + 4/math.pi*out[s1][3]*math.cos(w)
    print(f'sector {s} (BTJD about {tmid:.0f}): w {math.degrees(w):.1f} deg, secondary phase {f:.4f} '
          f'({(f - out[s1][0])*P1*1440:+.0f} min against sector 92), duration ratio Ts/Tp '
          f'{(1 + out[s1][3]*math.sin(w))/(1 - out[s1][3]*math.sin(w)):.3f}')
