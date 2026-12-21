"""R692's coplanar three-body fit (r692_nbody.py) with the model durations measured as the data are: the events' T14 come
from a trapezoid with the ingress fraction held at 0.451 (r692_events.py), which runs 11-14% under the contact chord for
near-equal stars and depends on each eclipse's scaled impact b/(R1 + R2) (trapezoid_response.py). Each model chord is
multiplied by T_trap/T_chord at k = 1.0 (DR4's SB2 gives two near-equal stars) and its own impact; the fit restarts from
r692-nbody-best.json with the same data and DR4 priors, and reports the apsidal advance and m3 the durations then need.
Run from the repository root:  python3 reviews/duet-findings/triples/r692_trap.py > reviews/duet-findings/triples/r692-trap-output.txt"""
import sys, os, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r692_nbody as N
import trapezoid_response as TR

XS = np.arange(0.0, 0.991, 0.025)
tab = TR.ratio_table(0.451, [1.0], np.minimum(XS, 0.985))[0]
N.Model.dur_map = staticmethod(lambda d, x: d*float(np.interp(min(x, 0.985), XS, tab)))
p0 = json.load(open(N.D + 'r692-nbody-best.json'))['coplanar']
r, M = N.fit(p0, nfev=400)
N.summarize('Coplanar three-body fit, model T14 measured as a trapezoid (k 1.0)', list(r.x), r, M)
p = list(map(float, r.x))
w_a, w_b = N.elements(M, p, 1385.0)[1], N.elements(M, p, 4250.0)[1]
N.say(f'   apsidal advance in the fit: {((w_b - w_a + 180) % 360 - 180)/((4250-1385)/365.25):+.2f} deg/yr')
N.say('   T_trap/T_chord at k 1.0 over b/(R1+R2) 0, 0.25, 0.5: ' + ', '.join(f'{np.interp(v, XS, tab):.3f}' for v in (0, 0.25, 0.5)))
