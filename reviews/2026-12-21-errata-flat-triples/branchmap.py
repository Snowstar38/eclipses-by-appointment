"""Which branch of Gaia DR4's astrometric orbit does a three-body solution sit on, and how far from
it in phase?

nbodyrv.py measures a solution's outer reflex against the epoch velocities and reports a signed
scale k3. The sign says which way the model's centre-of-mass curve runs, but not which of DR4's two
omega branches that is: the solution files carry no branch label a reader can see. This projects
each solution's own centre-of-mass curve onto the astrometric prediction built from DR4's published
elements, on the epoch times themselves, so the mapping is measured rather than assumed.

For each solution: the least-squares scale of the model curve onto the published-branch prediction,
the correlation, and the outer phase shift (in days and in fractions of P2) that maximises it.

    python branchmap.py R3244 r3244-dr4orbit-fits-dr4-t14.json
"""
import csv, json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
# Duet's model modules and fit files live beside their findings; an env var overrides for a checkout
# laid out differently
TRIPLES = os.environ.get('DUET_TRIPLES', os.path.join(HERE, '..', 'duet-findings', 'triples'))
sys.path.insert(0, HERE); sys.path.insert(0, TRIPLES)


def data(name):
    """a data file beside this script, else beside Duet's findings, else as given"""
    for p in (os.path.join(HERE, name), os.path.join(TRIPLES, name), name):
        if os.path.exists(p): return p
    return os.path.join(HERE, name)
STAR, FITS = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], STAR]            # nbodyrv reads argv for the star and solution file
import nbodyrv as R                        # noqa: E402  (loads the star's model and epoch times)

AU_KM = 149597870.7
ids = {l.split(',')[0]: l.split(',')[1] for l in open(data('ids.csv')).read().split() if l}
ORB = next(r for r in csv.DictReader(open(data('dr4_nss_two_body_orbit.csv')))
           if r['source_id'] == ids[STAR] and r['solution_type'] == 'Orbital')
P2 = float(ORB['period']); E2 = float(ORB['eccentricity']); I2 = float(ORB['inclination'])
W2 = float(ORB['arg_periastron']); TP2 = float(ORB['t_periastron']) + 936.875
PLX = float(ORB['parallax']) if 'parallax' in ORB else None
a0_au = float(ORB['semi_major_axis']) / float(ORB['parallax'])
K3 = 2 * math.pi * a0_au * AU_KM * math.sin(math.radians(I2)) / (P2 * 86400.0 * math.sqrt(1 - E2 ** 2))


def true_anom(tt, P, ecc, Tp):
    M = 2 * np.pi * ((tt - Tp) % P) / P
    E = M.copy()
    for _ in range(60):
        E = E - (E - ecc * np.sin(E) - M) / (1 - ecc * np.cos(E))
    return 2 * np.arctan2(np.sqrt(1 + ecc) * np.sin(E / 2), np.sqrt(1 - ecc) * np.cos(E / 2))


def rvcurve(tt, w_deg, dT=0.0):
    w = math.radians(w_deg)
    return K3 * (np.cos(true_anom(tt, P2, E2, TP2 + dT) + w) + E2 * math.cos(w))


t = R.t
pub = rvcurve(t, W2)
print(f'{STAR}: DR4 Orbital P2 {P2:.3f} d, e2 {E2:.3f}, omega2 {W2:.2f} deg, '
      f'T_peri {TP2:.1f} BTJD (+-{float(ORB["t_periastron_error"]):.1f}), predicted K3 {K3:.2f} km/s')
print('  published-branch prediction on the epoch times; each solution projected onto it')
print(f'  {"sol":>3}  {"P2":>7} {"chi2":>9}  {"scale":>7} {"corr":>6}   best shift')

sols = json.load(open(data(FITS)))
sols = sols['refined'] if isinstance(sols, dict) else sols
for j, s in enumerate(sols, 1):
    x = s['x']
    _, _, W = R.curves(x, t.min() - x[5] - 5, min(t.max() + x[5] + 5, R.N.EP - 1))
    w = W(t) - W(t).mean()
    best = None
    for f_ in np.linspace(0, 1, 361)[:-1]:
        p = rvcurve(t, W2, f_ * P2); p = p - p.mean()
        c = float(np.corrcoef(w, p)[0, 1])
        if best is None or abs(c) > abs(best[1]): best = (f_, c)
    p0 = pub - pub.mean()
    scale = float(np.dot(w, p0) / np.dot(p0, p0))
    corr0 = float(np.corrcoef(w, p0)[0, 1])
    f_, c_ = best
    d = f_ * P2; d = d - P2 if d > P2 / 2 else d
    print(f'  {j:>3}  {x[5]:7.2f} {s["chi2"]:9.1f}  {scale:+7.3f} {corr0:+6.3f}   '
          f'{d:+6.1f} d = {d / P2:+.3f} P2, corr {c_:+.3f}')
