"""R8508: does its pair pass behind the big star at the passages TESS saw, or in front?  The light of the
two cases differs little there, but the other half of the orbit differs: a pair of 1.2 solar radii that passes
behind must, half a lap on, pass in front and block 20-45%; a pair of dark dwarfs that passes in front hides
behind there and costs 3% at most.

ASAS-SN's nights come from the house (reviews/2026-12-29-fable51-run78-asks/r8508_crossings.txt).

    python3 r8508_which_side.py        writes r8508-which-side-output.txt (1 min)
r8508-front.json: the best solution with the pair in front (weigh.py's model).
"""
import os, re, sys, json
import numpy as np

H = os.path.dirname(os.path.abspath(__file__)) + '/'
sys.path.insert(0, H)
import weigh as V

out = []


def say(x):
    out.append(x); print(x)


r1 = V.r1


def prior(q):
    return np.array([(q[0] - 1.2) / .3, (q[4] - r1(q[1])) / .05, (q[5] - r1(q[2])) / .05, (q[8] - 307.95) / 1., (np.hypot(q[10], q[11]) - .4248) / .09,
                     np.log(q[7] / (q[2] / q[1]) ** 4.5) / .3, np.log(q[7] / (q[5] / q[4]) ** 2 / (q[2] / q[1]) ** 2.5) / .12])


B = [list(x) for x in V.B8]; B[0][:8] = [.6, .25, .25, .8, .25, .25, .002, .2]; B[2][6] = .001
V.K['front'] = ('R8508', 1562.4, .05, False, prior, tuple(B), .12)
back = V.make('R8508'); front = V.make('front')
J = json.load(open(H + 'weigh-solutions.json')); qb = np.array(J['R8508'][0]); qf = np.array(json.load(open(H + 'r8508-front.json')))
kd = V.Z['R8508_kind']
for n, S, q in (('behind', back, qb), ('in front', front, qf)):
    r = S.res(q); m = len(S.T); w = np.isin(S.k, np.flatnonzero(kd == 'wide'))
    say('%s: chi-square of the light %.0f for %d points, of the two passages %.0f for %d; masses %.2f %.2f %.2f, radii %.2f %.2f %.2f, light of the pair %.1f and %.1f%%' % (
        n, (r[:m] ** 2).sum(), m, (r[:m][w] ** 2).sum(), w.sum(), *q[:6], 100 * q[6], 100 * q[6] * q[7]))

txt = open(H + '../../../2026-12-29-fable51-run78-asks/r8508_crossings.txt').read().split('g: ')[1]
N = {int(a): (int(b), float(c)) for a, b, c in re.findall(r'n=([+-]\d+) after: .*?: (\d+) nights, longest gap ([\d.]+) d', txt)}
say('\nif the pair passes behind, its crossings in front, and the chance that ASAS-SN (nights spread evenly over each 46-day window) has none during the loss of over 7%:')
D = [d for d in json.load(open(H + 'weigh-date.json')) if d[1] < 9700 and d[0] > .28]
for c, _, q in [(None, 0, qb)] + D:
    q = np.array(q); p = 1.; h = []
    for a in V.passages(back, q, 1563., 3830.):
        if 'front' in a[4]:
            k = int((a[0] - 1562.41) // 308.05); t = np.arange(a[0], a[1], .02); lost = .02 * (back.light(q, t) < .93).sum()
            if k in N and N[k][0] >= 20: p *= (1 - N[k][0] / 46) ** lost; h.append('%.0f' % (24 * lost))
    say('  e cos w %s: hours a lap %s; chance %.1e' % ('best' if c is None else '%.2f' % c, ' '.join(h), p))

say('\nthe passages TESS knows, on ASAS-SN\'s three faint nights within them (magnitudes; a night scatters by 0.021):')
for t, o in ((1561.7, .114), (3411.7, .093), (4027.7, .151)):
    x = np.arange(t - .1, t + .11, .05); f = lambda S, q: -2.5 * np.log10(S.light(q, x)).mean()
    say('  BTJD %.1f: seen in green %.3f; in TESS\'s red band %.3f (behind) or %.3f (in front)' % (t, o, f(back, qb), f(front, qf)))
say('\nwith the pair in front, what is due in January 2027 (pair behind):')
for a in V.passages(front, qf, 4380., 4460.):
    say('  %s to %s, %s, up to %.1f%%' % (V.day(a[0]), V.day(a[1]), a[4], a[3]))
open(H + 'r8508-which-side-output.txt', 'w').write('\n'.join(out) + '\n')
