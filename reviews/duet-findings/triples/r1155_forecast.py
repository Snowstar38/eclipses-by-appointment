"""R1155: eclipse times in TESS sectors 112-114 (tess-point; BTJD about 4384-4466) from the three-body solutions of
r1155-dr4.json (times-only, the two best) and r1155-joint-mean.json (DR4's orbit as priors, the best), against the
sector-65-to-102 mean period (a straight line through the 2026 primaries, 15.7460 d) so the swing shows.
Run from the repository root:  python3 reviews/duet-findings/triples/r1155_forecast.py > reviews/duet-findings/triples/r1155-forecast-output.txt"""
import os, sys, json
import numpy as np
from astropy.time import Time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
argv = sys.argv; sys.argv = ['etv_nbody.py', 'R1155']
import etv_nbody as E  # noqa: E402
sys.argv = argv
d = json.load(open(os.path.join(HERE, 'r1155-dr4.json'))); j = json.load(open(os.path.join(HERE, 'r1155-joint-mean.json')))
sols = [('times best', d['times'][0]), ('times second', d['times'][1]), ('joint, mean-period prior', j[0])]
pri = np.array([float(r['btjd']) for r in __import__('csv').DictReader(open(os.path.join(HERE, '..', 'timing', 'r1155-events.csv')))
                if r['kind'] == 'pri' and int(r['sector']) >= 99])
k = np.round((pri - pri[0])/15.746); P, T0 = np.polyfit(k, pri, 1)
print(f'reference line through the 2026 primaries: BTJD {T0:.4f} + {P:.5f} E')
fc = {}
for lab, s in sols:
    sim = E.build(s['x']); ev = E.conj(sim, E.EP, 4470.0); fc[lab] = [(t, kk) for t, kk, _ in ev if 4380 <= t <= 4470]
for i, (t, kk) in enumerate(fc['times best']):
    row = []
    for lab, _ in sols:
        tt = min(fc[lab], key=lambda z: abs(z[0] - t) if z[1] == kk else 1e9)[0]
        n = (tt - T0)/P - (0.5 if kk == 'S' else 0.0); row.append(f'{(tt - (T0 + round(n)*P + (0.5*P if kk == "S" else 0)))*1440:+7.1f}')
    print(f"  {kk} {Time(t + 2457000, format='jd').iso[:16]} UTC (BTJD {t:.3f}); minus the line (min): " + ', '.join(f'{lab} {r}' for (lab, _), r in zip(sols, row)))
