"""The third star's share of the light that Gaia DR4's photocentre orbit implies for compact_dr4.py's solutions (R2102's
joint fits, R1026's fixed-orbit fits): a0 = a |f - B| (a the outer relative orbit from the solution's P2 and masses, B =
m3/M the third star's mass share, f its share of the G-band light), so f = B +- a0/a; f = 0 (a dark third body) needs
a0 = a B.  Against it, main-sequence light L ~ M^4 for the three stars.
Run from the repository root:  python3 reviews/duet-findings/triples/compact_light.py > reviews/duet-findings/triples/compact-light-output.txt"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
argv = sys.argv
for row, mode, keys in (('R2102', 'joint', None), ('R1026', 'fixed', ('0|pair|free m3', '0|third|free m3', '0|pair|dark m3', '0|third|dark m3'))):
    sys.argv = ['compact_dr4.py', row, mode]
    for m in [k for k in list(sys.modules) if k in ('compact_dr4', 'etv_nbody')]: del sys.modules[m]
    import compact_dr4 as C
    D = C.DR4; m1, m2 = C.E.M1, C.E.M2; a0 = D['a0']/D['plx']
    J = json.load(open(os.path.join(HERE, f'{row.lower()}-dr4-{mode}.json')))[mode]
    sols = [(f"node {z['node']}", z['total'], z['x']) for z in J] if mode == 'joint' else [(k, J[k]['chi2'], J[k]['x']) for k in keys]
    print(f'{row}: pair {m1} + {m2} Msun; DR4 a0 {D["a0"]:.3f} mas at parallax {D["plx"]:.3f} mas = {a0:.4f} au')
    for lab, c, x in sols:
        C.E.OUTER_NODE = __import__('math').radians(int(lab.split()[1]) if mode == 'joint' else int(lab.split('|')[0]))
        o = C.outer(x); m3 = o['m3']; M = m1 + m2 + m3; a = (M*(o['P']/365.25)**2)**(1/3); B = m3/M
        ms = m3**4/(m1**4 + m2**4 + m3**4); lo = B - a0/a
        print(f'  {lab} (chi2 {c:.1f}): m3 {m3:.3f} Msun, P2 {o["P"]:.2f} d, a {a:.3f} au, B {B:.3f}; dark third gives a0 {a*B*D["plx"]:.3f} mas; '
              f'f = {B + a0/a:.2f}' + (f' or {lo:.2f}' if lo >= 0 else ' (the other root is negative)') + f'; main sequence {ms:.3f}')
sys.argv = argv
