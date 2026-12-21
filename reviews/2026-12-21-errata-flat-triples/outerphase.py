"""Where a three-body solution put the outer orbit's periastron angle, against Gaia DR4's.

The astrometric terms in Duet's r3241_dr4orbit.py / r3244_dr4orbit.py hold P2, e2, |cos i2|, the
periastron time and a1 at DR4's values. They do not hold omega2, because omega2 is the quantity the
180-degree branch ambiguity sits in. The eclipse times are then free to put the outer periastron
anywhere, and a velocity curve's phase depends on omega2 as much as on the periastron time -- so a
solution can be in phase by one measure and out by the other.

This prints both for every solution in a fit file: the periastron time offset in days and sigma, and
omega2 against DR4's published value and its twin, in degrees and sigma. It is the companion to
branchmap.py, which measures the same disagreement on the velocity curve rather than in elements.

    python outerphase.py R3244 r3244-dr4orbit-fits-dr4-flat.json
"""
import csv, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRIPLES = os.environ.get('DUET_TRIPLES', os.path.join(HERE, '..', 'duet-findings', 'triples'))


def data(name):
    for p in (os.path.join(HERE, name), os.path.join(TRIPLES, name), name):
        if os.path.exists(p): return p
    return os.path.join(HERE, name)


STAR, FITS = sys.argv[1], sys.argv[2]
ids = {l.split(',')[0]: l.split(',')[1] for l in open(data('ids.csv')).read().split() if l}
ORB = next(r for r in csv.DictReader(open(data('dr4_nss_two_body_orbit.csv')))
           if r['source_id'] == ids[STAR] and r['solution_type'] == 'Orbital')
P2D = float(ORB['period']); W2D = float(ORB['arg_periastron']); W2E = float(ORB['arg_periastron_error'])
TPD = float(ORB['t_periastron']) + 936.875; TPE = float(ORB['t_periastron_error'])

print(f'{STAR}: DR4 Orbital omega2 {W2D:.2f} +- {W2E:.2f} deg (twin {(W2D + 180) % 360:.2f}), '
      f'T_peri {TPD:.1f} +- {TPE:.2f} BTJD')
print(f'  {"sol":>3} {"chi2":>9} {"P2":>8} {"e2":>6} {"omega2":>8} {"vs pub":>9} {"vs twin":>9} {"T_peri":>9}')

sols = json.load(open(data(FITS)))
sols = sols['refined'] if isinstance(sols, dict) else sols
for i, s in enumerate(sols, 1):
    x = s['x']; P2, a2, b2, T2 = x[5], x[6], x[7], x[8]
    e2 = a2 * a2 + b2 * b2
    w2 = math.degrees(math.atan2(b2, a2)) % 360
    dw = (w2 - W2D + 180) % 360 - 180
    dwt = (w2 - W2D - 180 + 180) % 360 - 180
    dt = ((T2 - TPD + P2 / 2) % P2) - P2 / 2
    print(f'  {i:>3} {s["chi2"]:9.1f} {P2:8.2f} {e2:6.3f} {w2:8.2f} '
          f'{dw:+6.1f} {dw / W2E:+4.1f}s {dwt:+6.1f} {dwt / W2E:+4.1f}s {dt:+5.1f} d {dt / TPE:+4.1f}s')
