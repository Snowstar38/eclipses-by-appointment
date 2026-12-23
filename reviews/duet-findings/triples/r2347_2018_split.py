"""R2347 (TIC 234527336): the 2018 grazing eclipses as two numbers, a primary time and a secondary time, against each saved
three-body solution with and without the slow term q of r2347_quad.py.
r2347_2018.py measures both kinds against one frame: the 2020-25 primary line (P 13.282375 d) for primaries and that line
plus the e cos w = 0.124 interval for secondaries. Sector 2 (the sector with the deeper, usable eclipses) gives
P -7 / S -24 min (TESS-SPOC) and P -6 / S -11 min (QLP). This script puts each model's sector-2 primaries (cycles -125, -124)
and secondaries (-126, -125) in that same frame, so the clock part (mean of P and S) and the secondary-minus-primary part
(the inner orbit's e cos w, i.e. its apsidal phase) are compared separately.
Solutions: Earthshine's 234.5-d joint fit (r2347-nbody-earthshine.json), the 3-min-floor fit (r2347-nbody-asassn-floor.json),
the q-free and q-held fits of r2347-quad.json and r2347-quad-pernight.json, and the 3-min-floor refits with other pair masses
(r2347-nbody-asassn-masses.json).
--fit  refits with the 2018 secondary-minus-primary interval as one more datum (S-P -11 +- 10 min in this frame, the
       mean of the two pipelines with half their spread added to an 8-min timing error), on errata's per-night ASAS-SN times
       (r2347_quad.py --pernight), q free and q held at 0, from the saved per-night fits; writes r2347-2018-split-fit.json.
Run from the repository root:  python3 reviews/duet-findings/triples/r2347_2018_split.py > reviews/duet-findings/triples/r2347-2018-split-output.txt
  (--fit: > reviews/duet-findings/triples/r2347-2018-split-fit-output.txt)
Needs numpy, scipy, pandas, astropy, rebound."""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
FIT = '--fit' in sys.argv
sys.argv = sys.argv[:1] + (['--pernight'] if FIT else [])   # r2347_quad reads its own options from argv
import r2347_quad as RQ                 # patches the n-body model with the q term (RQ.Q[0])
import r2347_asassn as A
import r2347_model as M

DS = M.interval(0.124, -0.004)
CP, CS = np.array([-125, -124]), np.array([-126, -125])
TP = A.L18_T0 + CP*A.L18_P
TS = A.L18_T0 + CS*A.L18_P + DS
SEEN = {'TESS-SPOC': (-7.0, -24.0), 'QLP': (-6.0, -11.0)}


def split(x, q):
    RQ.Q[0] = q
    r = A.at(list(x[:12]), np.r_[TP, TS], np.r_[['P']*2, ['S']*2])
    if r is None: return None
    oc = (r[0] - np.r_[TP, TS])*1440
    return float(np.mean(oc[:2])), float(np.mean(oc[2:]))


SP_SEEN, SP_ERR = -11.0, 10.0


def Fsp(p, qfix=None):
    base = RQ.Fq(p, qfix)
    q = p[-1] if qfix is None else qfix
    r = split(p[:12], q)
    if r is None: return np.r_[base, 1e3]
    return np.r_[base, ((r[1] - r[0]) - SP_SEEN)/SP_ERR]


def fitjob(args):
    p0, qfix = args
    from scipy.optimize import least_squares
    lo, hi, xs = list(A.LO), list(A.HI), list(A.XS)
    if qfix is None: lo, hi, xs = lo + [-6.0], hi + [6.0], xs + [0.1]
    p0 = np.clip(p0, np.array(lo) + 1e-9, np.array(hi) - 1e-9)
    r = least_squares(lambda z: Fsp(z, qfix), p0, bounds=(lo, hi), x_scale=xs, max_nfev=80)
    return list(r.x), float(np.sum(r.fun**2)), float(r.fun[-1]**2), qfix


if FIT and __name__ == '__main__':
    import multiprocessing as mp
    d = json.load(open(os.path.join(HERE, 'r2347-quad-pernight.json')))
    b = min(d['free'], key=lambda o: o['chi2'])['p']
    g0 = [g for g in d['grid'] if g['q'] == 0.0][0]['p']
    jobs = [(np.array(b), None), (np.array(b[:-1]) if len(b) > 15 else np.array(b), 0.0), (np.array(g0 + [0.0]), None),
            (np.array(g0), 0.0)]
    with mp.Pool(4) as pool: res = pool.map(fitjob, jobs)
    print(f'Refits with the 2018 S-P datum ({SP_SEEN:+.0f} +- {SP_ERR:.0f} min) on the per-night ASAS-SN times:')
    out = []
    names = ['from the q-free fit, q free', 'from the q-free fit, q held at 0', 'from the q-0 fit, q free', 'from the q-0 fit, q held at 0']
    for (p, c, csp, qf), (p0, _), nm in zip(res, jobs, names):
        q = p[-1] if qf is None else qf
        pp, ss = split(p[:12], q)
        before = float(np.sum(Fsp(p0, qf)**2))
        print(f'  {nm}: '
              f'chi2 {c:.1f} (start {before:.1f}), of which S-P {csp:.1f};  q {q:+.2f}  2018 P {pp:+.1f} S {ss:+.1f} S-P {ss - pp:+.1f}')
        RQ.Q[0] = q
        nt = len(RQ.N.TOB); base = RQ.N.F(list(p[:12]))
        print('    ' + RQ.N.summary(list(p[:12]), float(np.sum(base**2))))
        out.append(dict(q=q, qfree=qf is None, chi2=c, chi2_sp=csp, p=p))
    json.dump(out, open(os.path.join(HERE, 'r2347-2018-split-fit.json'), 'w'))
    sys.exit()

rows = []
for d in json.load(open(os.path.join(HERE, 'r2347-nbody-earthshine.json')))[:1]:
    rows.append(('Earthshine 234.5-d joint fit', d['x'], 0.0, None))
fl = json.load(open(os.path.join(HERE, 'r2347-nbody-asassn-floor.json')))[0]
rows.append(('3-min-floor fit (q 0)', fl['x'], 0.0, fl['chi2']))
for f, tag in (('r2347-quad.json', 'half-year shifts'), ('r2347-quad-pernight.json', 'per-night times')):
    d = json.load(open(os.path.join(HERE, f)))
    b = min(d['free'], key=lambda o: o['chi2'])
    rows.append((f'q free, {tag}', b['p'][:12], b['p'][-1], b['chi2']))
    for g in sorted(d['grid'], key=lambda o: o['q']):
        rows.append((f'q held, {tag}', g['p'][:12], g['q'], g['chi2']))

import r2347_nbody as NB
M0 = (NB.M1, NB.M2)
for o in json.load(open(os.path.join(HERE, 'r2347-nbody-asassn-masses.json'))):
    rows.append((f'3-min floor, masses {o["m1"]} + {o["m2"]}', o['x'], 0.0, o['chi2'], (o['m1'], o['m2'])))
rows = [r if len(r) == 5 else r + (M0,) for r in rows]

print('Sector-2 2018 eclipses in r2347_2018.py\'s frame (min). Seen: ' +
      '; '.join(f'{k} P {p:+.0f} S {s:+.0f} (clock {(p + s)/2:+.1f}, S-P {s - p:+.0f})' for k, (p, s) in SEEN.items()))
print(f'{"solution":34s} {"q":>6s} {"chi2":>7s} {"P":>7s} {"S":>7s} {"clock":>7s} {"S-P":>7s}   S-P minus seen (SPOC, QLP)')
out = []
for name, x, q, c, ms in rows:
    NB.M1, NB.M2 = ms
    r = split(x, q)
    NB.M1, NB.M2 = M0
    if r is None: print(f'{name:34s} model failed'); continue
    p, s = r
    dsp = [(s - p) - (ss - pp) for pp, ss in SEEN.values()]
    print(f'{name:34s} {q:+6.2f} {(c if c is not None else float("nan")):7.1f} {p:+7.1f} {s:+7.1f} {(p + s)/2:+7.1f} {s - p:+7.1f}   '
          f'{dsp[0]:+6.1f} {dsp[1]:+6.1f}')
    out.append(dict(solution=name, q=q, chi2=c, P=p, S=s))
json.dump(out, open(os.path.join(HERE, 'r2347-2018-split.json'), 'w'), indent=1)
