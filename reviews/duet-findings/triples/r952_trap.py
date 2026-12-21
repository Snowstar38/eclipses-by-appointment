"""R952's tilted three-body fit (r952_nbody.py) with the model durations measured as the data are: the events' T14 come
from a trapezoid with the ingress fraction held at 0.451 (r952_events.py), which runs 5-15% under the contact-to-contact
chord and shrinks less than it as the pair tilts (trapezoid_response.py). Each model chord is multiplied by T_trap/T_chord
at its own scaled impact b/(R1 + R2), tabulated for a radius ratio k (no double-lined orbit, so k is held at 0.6, 0.8 or
1.0). Same ten starts, same priors; then the inclination run and the T14 forecast across the 2027 periastron, as trapezoid
T14 (what a survey trapezoid will read) and as the chord.
Run from the repository root:  python3 reviews/duet-findings/triples/r952_trap.py [k ...] > reviews/duet-findings/triples/r952-trap-output.txt"""
import sys, os, math, multiprocessing as mp
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r952_nbody as RN
import r692_nbody as N
import trapezoid_response as TR

XS = np.arange(0.0, 0.991, 0.025)
KS = [float(a) for a in sys.argv[1:]] or [0.6, 0.8, 1.0]


def setk(k):
    tab = TR.ratio_table(0.451, [k], np.minimum(XS, 0.985))[0]
    N.Model.dur_map = staticmethod(lambda d, x: d*float(np.interp(min(x, 0.985), XS, tab)))
    return tab


def job(a):
    k, inc2, node2 = a; setk(k)
    return (k,) + RN.job((inc2, node2))


if __name__ == '__main__':
    n = RN.n
    print(f'R952 / TIC 143021460: {n} primaries; model T14 = chord x T_trap/T_chord(k, b/(R1+R2)), ingress fraction 0.451')
    grid = [(k, i2, nd) for k in KS for i2 in (80.6, 99.4) for nd in (-30.0, -15.0, 0.0, 15.0, 30.0)]
    with mp.Pool(4) as pool: res = pool.map(job, grid)
    for k in KS:
        rk = sorted([r for r in res if r[0] == k], key=lambda z: z[3])
        print(f'\nk {k}: chi2 total / times / durations; DR4 pulls P2 e2 w2 T2 K; fitted outer inc, node, mutual, m3, i1, R1 + R2')
        for _, i2, nd, c, ct, cd, pr, x in rk[:5]:
            print(f'  start {i2:5.1f} {nd:+5.1f}: {c:8.1f} / {ct:6.1f} / {cd:6.1f}; pulls ' + ' '.join(f'{v:+.1f}' for v in pr)
                  + f'; inc2 {x[11]:.1f} node {x[12]:+.1f} mutual {RN.mutual(x[4], x[11], x[12]):.1f}, m3 {10**x[9]:.2f}, i1 {x[4]:.2f}, R1+R2 {x[10]:.2f}')
        _, i2, nd, c, ct, cd, pr, x = rk[0]; setk(k); M = N.Model(tilt=True)
        print('  best, pair inclination (deg) at BTJD: ' + '; '.join(f'{t:.0f} {N.elements(M, x, t)[2]:.3f}' for t in (2150, 3096, 3960, 4250, 4409, 4500, 5066)))
        fc = [f for f in N.forecast(M, x, 4300.0, 4700.0) if f[1] == 'P'][::4]
        print('  best, forecast primary T14 as a trapezoid reads it (h): ' + '; '.join(f'{t:.1f} {d:.2f}' for t, kk, d in fc))
        N.Model.dur_map = None
        fc = [f for f in N.forecast(M, x, 4300.0, 4700.0) if f[1] == 'P'][::4]
        print('  same fit, chord T14 (h): ' + '; '.join(f'{t:.1f} {d:.2f}' for t, kk, d in fc))
