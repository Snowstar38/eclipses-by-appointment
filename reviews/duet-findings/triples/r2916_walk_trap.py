"""R2916: the house's mutual-inclination walk (reviews/2026-12-21-errata-flat-triples/r2916_walk.py: a Gaussian term holds
the angle between the two orbital planes at a target that steps down from the best fit, each rung warm-started from the
one above, DR4's outer inclination free under its error), run with the model durations measured as the data are
(r2916_nbody.py --trap, r2916_trap.py's table) and seeded from r2916-nbody-trap.json.
Run from the repository root:
  python3 reviews/duet-findings/triples/r2916_walk_trap.py [branch 0|1] > reviews/duet-findings/triples/r2916-walk-trap-output.txt
Writes r2916-walk-trap-<branch>.json next to this script."""
import os, sys, math, json
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
br = int(sys.argv[1]) if len(sys.argv) > 1 else 0
sys.argv = ['x', '--trap']; sys.path.insert(0, H)
import r2916_nbody as B
sys.path.insert(0, os.path.join(H, '..', '..', '2026-12-21-errata-flat-triples'))
import r2916_walk as Wk
seed = json.load(open(os.path.join(H, 'r2916-nbody-trap.json')))
x0 = [r for r in seed['top'] if r[2] == br][0][0]
p = Wk.step(list(x0) + [Wk.I2D], br, None, 150); j0 = Wk.mutual(p)
print(f'R2916, branch {"published" if br == 0 else "flipped"}, durations measured as the data are: start from the --trap fit, i2 freed under {Wk.I2D:.2f} +- {Wk.I2E:.2f} deg')
rows = []
def show(p, jt):
    t_, d_, a_, i_ = Wk.parts(p, br); c2 = Wk.chi2_free(p, br)
    rows.append(dict(j_target=jt, j=Wk.mutual(p), chi2=c2, x=list(p), parts=(t_, d_, a_, i_)))
    print(f'  mutual {Wk.mutual(p):6.2f} deg  chi2 {c2:8.1f}  (times {t_:7.1f}/{len(B.TOB)}, T14 {d_:6.1f}/{len(B.TT)}, a0 {a_:5.1f}, i2 pull {i_:+.2f})  '
          f'm3 {p[4]:.3f}  i1 {math.degrees(p[2]):.2f}  i2 {p[6]:.2f}  rho {p[5]:.4f}', flush=True)
show(p, None)
for jt in np.arange(math.floor(j0/6)*6, 1.9, -6.0):
    p = Wk.step(p, br, float(jt), 150); show(p, float(jt))
json.dump(rows, open(os.path.join(H, f'r2916-walk-trap-{br}.json'), 'w'), indent=1)
b = min(rows, key=lambda r: r['chi2']); print(f'  lowest chi2 on the walk: {b["chi2"]:.1f} at mutual {b["j"]:.2f} deg')
