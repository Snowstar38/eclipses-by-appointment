"""R752 (TIC 64829183): eclipse times and durations from 2026 to 2032 on the best tilted three-body solutions of
r752_nbody_template.py (r752-nbody-template-best.json), one per family of mutual inclination, so that ground or later
TESS eclipses can tell the families apart. Times are given as O - C against the linear ephemeris of the TESS primaries
(P 43.142291 d, BTJD 1759.44570) and, for secondaries, that ephemeris plus 28.96036 d.
Run from the repository root:  python3 reviews/duet-findings/triples/r752_forecast.py > reviews/duet-findings/triples/r752-forecast-output.txt"""
import json, math, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = [sys.argv[0], '--tilt-import']
import r752_nbody_template as R
N = R.N
P, T0, DS = 43.142291, 1759.44570, 28.96036
d = json.load(open(R.D + 'r752-nbody-template-best.json'))
fam = {}
for s in d['tilted_all']:
    x, c = s['x'], s['chi']; mu = R.mutual(x[4], x[11], x[12])
    key = int(round(mu/10)*10) if mu > 20 else 0
    if key not in fam or sum(c) < sum(fam[key][1]): fam[key] = (x, c, mu)
E = np.arange(38, 90, 2)   # every other cycle, 2024 - 2030
tp = T0 + P*E; ts = tp - P + DS
for key in sorted(fam, key=lambda k: sum(fam[k][1])):
    x, c, mu = fam[key]
    print(f'mutual {mu:.0f} deg: chi2 times {c[0]:.1f}, durations {c[1]:.1f}, priors {c[2]:.1f}; m3 {10**x[9]:.2f}, e2 {x[6]**2+x[7]**2:.2f}')
    for kind, tt in (('P', tp), ('S', ts)):
        N.TOB = tt; N.KIND = np.array([kind]*len(tt)); R.TOB = tt
        mt, md = N.Model(True).events(x)
        print(f'  {kind}: ' + '  '.join(f'{y:.1f} {(m-t0)*1440:+.0f}m {h*24:.2f}h' for y, m, t0, h in zip(2014.94 + tt/365.25, mt, tt, md)))
