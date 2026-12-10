"""Gaia DR4's eccentricities against the eclipses' secondary phase (the e cos w component).

Eclipse side: the secondary's phase from dr4-ecc-eclipses.csv (dr4_ecc_eclipses.py), median
error 0.0002. DR4 side: e, w and their errors from reviews/2026-12-10-earthshine-run115-asks/
host-dr4-spectro-orbits.csv, drawn 20,000 times (e folded at 0, independent errors), giving the
Sterne secondary phase at i = 90:

    phase2 = 0.5 + [atan(e cos w / sqrt(1 - e^2)) + e cos w sqrt(1 - e^2) / (1 - e^2 sin^2 w)] / pi

z = (DR4 median - measured, wrapped) / sqrt(DR4 spread^2 + measured error^2). Where Gaia's
observed star is the one eclipsed at the secondary, w turns by 180 deg; z is given with the
better branch (z_phase) and with the branch fixed to Gaia's star eclipsed at primary
(z_phase_noflip).

The e sin w component is not tested here: the trapezoid durations of dr4_ecc_eclipses.py read
it only for central, partial eclipses (the line printed first shows the bias on flat-bottomed
ones), and a grazing chord can change an eclipse's length more than the orbital speed does.

usage: python3 dr4_ecc_compare.py [repo-root=.]   (NumPy) -> dr4-ecc-compare.csv, prints summary
(dr4-ecc-compare-output.txt)
"""
import csv, math, os, sys
import numpy as np

root = sys.argv[1] if len(sys.argv) > 1 else '.'
here = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(1)


def sterne(e, w):
    c = e * np.cos(w); s = np.sqrt(1 - e ** 2)
    return 0.5 + (np.arctan2(c, s) + c * s / (1 - (e * np.sin(w)) ** 2)) / np.pi


def main():
    ecl = {r['review_id']: r for r in csv.DictReader(open(os.path.join(here, 'dr4-ecc-eclipses.csv')))}
    dr4 = {r['review_id']: r for r in csv.DictReader(open(os.path.join(root, 'reviews/2026-12-10-earthshine-run115-asks/host-dr4-spectro-orbits.csv')))}
    tf = [a for a in ecl.values() if abs(float(a['ecosw'])) < 0.003 and float(a['e_dr4']) < 2 * float(a['e_dr4_err'])
          and (float(a['flat1']) >= 0.4 or float(a['flat2']) >= 0.4) and a['esinw_err'] not in ('nan', '')]
    vt = np.array([float(a['esinw']) for a in tf]); wt = np.array([1 / float(a['esinw_err']) ** 2 for a in tf])
    print(f'trapezoid durations, circular flat-bottomed eclipses (n {len(tf)}): e sin w {(vt * wt).sum() / wt.sum():+.4f} '
          f'+- {1 / math.sqrt(wt.sum()):.4f}, {int((vt < 0).sum())} of {len(vt)} negative')
    rows = []
    for rid, a in ecl.items():
        g = dr4.get(rid)
        if not g or not g['arg_periastron'] or not g['eccentricity_error'] or not g['arg_periastron_error']:
            continue
        if a['phase2_err'] in ('', 'nan') or float(a['depth2']) <= 0:
            continue
        e0, se = float(g['eccentricity']), float(g['eccentricity_error'])
        w0, sw = math.radians(float(g['arg_periastron'])), math.radians(float(g['arg_periastron_error']))
        e = np.abs(rng.normal(e0, se, 20000)); w = rng.normal(w0, sw, 20000)
        ph, sph = float(a['phase2']), float(a['phase2_err'])
        zz = {}
        for flip in (0, math.pi):
            pp = sterne(e, w + flip)
            d = (np.median(pp) - ph + 0.5) % 1 - 0.5
            zz[flip] = (d / math.hypot(np.std(pp), sph), np.median(pp), np.std(pp))
        fb = min(zz, key=lambda f: abs(zz[f][0]))
        rows.append(dict(review_id=rid, solution_type=g['solution_type'], P=float(a['P']), e_dr4=e0, e_dr4_err=se,
                         w_dr4=float(g['arg_periastron']), w_dr4_err=float(g['arg_periastron_error']),
                         phase2=ph, phase2_err=sph, branch_flip=int(fb > 0), phase2_dr4=zz[fb][1], phase2_dr4_err=zz[fb][2],
                         z_phase=zz[fb][0], z_phase_noflip=zz[0][0], ecosw_ecl=float(a['ecosw']),
                         sec_phase_join=float(g['sec_phase']) if g['sec_phase'] else float('nan')))
    for r in rows:
        for k, v in r.items():
            if isinstance(v, float): r[k] = round(v, 5)
    rows.sort(key=lambda r: int(r['review_id'][1:]))
    with open(os.path.join(here, 'dr4-ecc-compare.csv'), 'w', newline='') as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator='\n'); wr.writeheader(); wr.writerows(rows)

    def summ(name, z):
        z = np.asarray(z); ma = np.median(np.abs(z))
        print(f'  {name:36s} n {len(z):3d}  median|z| {ma:.2f} (error scale {ma / 0.6745:.2f})  >2: {np.mean(np.abs(z) > 2):.2f}  >3: {int(np.sum(np.abs(z) > 3))}')
    print(f'secondary phase against DR4 (e cos w), median phase error {np.median([r["phase2_err"] for r in rows]):.5f}:')
    summ('all', [r['z_phase'] for r in rows])
    summ('all, Gaia star eclipsed at primary', [r['z_phase_noflip'] for r in rows])
    summ('eccentric (|ecosw| > 0.03)', [r['z_phase'] for r in rows if abs(r['ecosw_ecl']) > 0.03])
    summ('near-circular', [r['z_phase'] for r in rows if abs(r['ecosw_ecl']) <= 0.03])
    j = [r for r in rows if r['sec_phase_join'] == r['sec_phase_join']]
    off = [r for r in j if abs((r['phase2'] - r['sec_phase_join'] + 0.5) % 1 - 0.5) > 0.01]
    print(f'the join file\'s sec_phase is another feature (> 0.01 away) for {len(off)} of {len(j)}: ' +
          ', '.join(f"{r['review_id']} {r['sec_phase_join']:.4f}->{r['phase2']:.4f}" for r in off))
    print('rows beyond 3 sigma:')
    for r in sorted(rows, key=lambda r: -abs(r['z_phase'])):
        if abs(r['z_phase']) > 3:
            print(f"  {r['review_id']:6s} P {r['P']:8.4f} {r['solution_type']:6s} e_DR4 {r['e_dr4']:.3f}+-{r['e_dr4_err']:.3f} w {r['w_dr4']:6.1f}"
                  f" | phase {r['phase2']:.4f}+-{r['phase2_err']:.4f} vs DR4 {r['phase2_dr4']:.4f}+-{r['phase2_dr4_err']:.4f} (z {r['z_phase']:+.1f})")


if __name__ == '__main__':
    main()
