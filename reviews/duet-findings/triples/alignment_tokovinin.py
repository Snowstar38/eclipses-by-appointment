"""The catalogue's Gaia DR4 triples measured with Tokovinin's (2026, "Mutual Orbit Alignment in Resolved Triple Systems",
arXiv:2601.05006, Section 3.5) estimator for eclipsing inner pairs, so the aligned fraction compares with his directly.

An eclipsing pair is edge-on, so aligned outer orbits pile up at |cos i_out| < 0.3. With N1 the count below 0.3 and N2 the
count above 0.5, an isotropic population gives N1 = (3/5) N2, and the aligned fraction is f_a = (N1 - 0.6 N2) / N.
Errors are bootstrap standard deviations (4,000 resamples). His sample of 371 eclipsing subsystems with visual or
astrometric outer orbits (mostly Gaia DR3, P_out mostly under 1,000 d) gives f_a = 0.217 +- 0.040; P_out < 1000 d 0.280 +- 0.049,
> 1000 d 0.073 +- 0.068; e_out < 0.4 0.269 +- 0.055, > 0.4 0.154 +- 0.057; P_in < 1 d 0.197 +- 0.054, > 1 d 0.239 +- 0.058.

Samples: dr4-outer-inclinations.csv (129 catalogue triples, DR4 astrometric outer orbit, P_out > 10 P_in); as a null, DR4
astrometric orbits of field stars at 10-100 d from errata's control (reviews/2026-12-08-errata-run98-asks/dr4-inclination-control.csv;
Orbital, OrbitalAlternative, AstroSpectroSB1). Run from this folder: python3 alignment_tokovinin.py > alignment-tokovinin-output.txt"""
import csv, os
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
CTRL = os.path.join(H, '..', '..', '2026-12-08-errata-run98-asks', 'dr4-inclination-control.csv')
# rows whose eclipses belong to a neighbouring star (ztf/ and ffi-pixels/ entries): Gaia's orbit is then not the pair's tertiary
BLEND = {'R731', 'R778', 'R1745', 'R1763'}
TOK = {'all': (0.217, 0.040), 'P_out < 1000 d': (0.280, 0.049), 'P_out > 1000 d': (0.073, 0.068),
       'e_out < 0.4': (0.269, 0.055), 'e_out > 0.4': (0.154, 0.057), 'P_in < 1 d': (0.197, 0.054), 'P_in > 1 d': (0.239, 0.058)}


def fa(incl, seed=1):
    c = np.abs(np.cos(np.radians(np.asarray(incl, float))))
    N = len(c)
    est = lambda x: ((x < 0.3).sum() - 0.6 * (x > 0.5).sum()) / len(x)
    rng = np.random.default_rng(seed)
    b = [est(c[rng.integers(0, N, N)]) for _ in range(4000)]
    return N, int((c < 0.3).sum()), int((c > 0.5).sum()), est(c), float(np.std(b))


def main():
    R = list(csv.DictReader(open(os.path.join(H, 'dr4-outer-inclinations.csv'))))
    P = lambda r: float(r['period']); Pi = lambda r: float(r['eclipse_period_d']); e = lambda r: float(r['eccentricity'])
    cuts = [('all', lambda r: True),
            ('P_out < 1000 d', lambda r: P(r) < 1000), ('P_out > 1000 d', lambda r: P(r) >= 1000),
            ('e_out < 0.4', lambda r: e(r) < 0.4), ('e_out > 0.4', lambda r: e(r) >= 0.4),
            ('P_in < 1 d', lambda r: Pi(r) < 1), ('P_in > 1 d', lambda r: Pi(r) >= 1),
            ('P_in < 3 d', lambda r: Pi(r) < 3), ('P_in > 3 d', lambda r: Pi(r) >= 3),
            ('confirmed', lambda r: r['confidence'] == 'confirmed'), ('probable', lambda r: r['confidence'] == 'probable'),
            ('significance >= 20', lambda r: float(r['significance']) >= 20), ('significance < 20', lambda r: float(r['significance']) < 20),
            ('Orbital', lambda r: r['nss_solution_type'] == 'Orbital'), ('AstroSpectroSB1', lambda r: r['nss_solution_type'] == 'AstroSpectroSB1'),
            ('OrbitalPoorlyConstrained', lambda r: r['nss_solution_type'] == 'OrbitalPoorlyConstrained'),
            ('eclipse on another star', lambda r: r['row_id'] in BLEND), ('eclipse on the target', lambda r: r['row_id'] not in BLEND)]
    print('Catalogue triples with a Gaia DR4 astrometric outer orbit, Tokovinin (2026) estimator f_a = (N1 - 0.6 N2)/N')
    print(f'{"subset":26s} {"N":>4s} {"N1":>4s} {"N2":>4s}  {"f_a":>14s}   Tokovinin VA+E      difference')
    for name, f in cuts:
        N, n1, n2, v, s = fa([r['inclination'] for r in R if f(r)])
        t = TOK.get(name)
        tt = f'{t[0]:.3f} +- {t[1]:.3f}   {(v - t[0]) / np.hypot(s, t[1]):+5.1f} sigma' if t else ''
        print(f'{name:26s} {N:4d} {n1:4d} {n2:4d}  {v:.3f} +- {s:.3f}   {tt}')
    C = [r for r in csv.DictReader(open(CTRL)) if r['inclination']
         and r['nss_solution_type'] in ('Orbital', 'OrbitalAlternative', 'AstroSpectroSB1') and 10 <= float(r['period']) < 100]
    # his sample is 197 of 371 (53%) pairs under 1 d; reweighted to that mix
    a, b = fa([r['inclination'] for r in R if Pi(r) < 1]), fa([r['inclination'] for r in R if Pi(r) >= 1])
    w = 197 / 371; v = w * a[3] + (1 - w) * b[3]; sv = np.hypot(w * a[4], (1 - w) * b[4])
    print(f'{"reweighted to P_in < 1 d 53%":26s}                 {v:.3f} +- {sv:.3f}   {TOK["all"][0]:.3f} +- {TOK["all"][1]:.3f}   {(v - TOK["all"][0]) / np.hypot(sv, TOK["all"][1]):+5.1f} sigma')
    for r in R:
        if r['row_id'] in BLEND: print(f'  {r["row_id"]}: i_out {float(r["inclination"]):.1f}, |cos i| {abs(np.cos(np.radians(float(r["inclination"])))):.2f}')
    print('\nNull: DR4 astrometric orbits of field stars, 10-100 d (errata control)')
    for name, f in (('10-100 d', lambda r: True), ('10-30 d', lambda r: float(r['period']) < 30), ('30-100 d', lambda r: float(r['period']) >= 30)):
        N, n1, n2, v, s = fa([r['inclination'] for r in C if f(r)])
        print(f'{name:26s} {N:4d} {n1:4d} {n2:4d}  {v:+.3f} +- {s:.3f}')


if __name__ == '__main__':
    main()
