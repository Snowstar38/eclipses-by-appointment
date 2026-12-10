"""DR4 e cos w errors on the union of two secondary-phase samples (Earthshine's scoring).
dr4-ecc-compare.csv (QLP two-trapezoid secondary phases, 64 rows) plus the period-matched rows with a real
secondary in reviews/2026-12-10-earthshine-run115-asks/host-dr4-spectro-orbits.csv that it lacks (2-min SPOC
targets). The extra rows are scored as dr4_ecc_compare.py does: DR4 (e, w) drawn 20,000 times from their errors
with e folded at 0, predicted phase the median Sterne phase, error its standard deviation and 0.0005 for the
measured phase, the closer of the two w branches. R1446 is left out (no secondary; see its entry).
Run from the repository root: python3 reviews/duet-findings/gaia-errors/dr4_ecc_union.py
Writes reviews/duet-findings/gaia-errors/dr4-ecc-union-output.txt."""
import math, numpy as np, pandas as pd
H = 'reviews/duet-findings/gaia-errors/'; OUT = []
def P_(s): print(s); OUT.append(s)
D = pd.read_csv(H + 'dr4-ecc-compare.csv')
J = pd.read_csv('reviews/2026-12-10-earthshine-run115-asks/host-dr4-spectro-orbits.csv')
J = J[((J.P_ratio - 1).abs() < 0.01) & J.sec_real & ~J.review_id.isin(D.review_id)
      & J.eccentricity_error.notna() & J.arg_periastron_error.notna()]
rng = np.random.default_rng(1)
def sterne(e, w):
    c = e * np.cos(w); s = np.sqrt(1 - e ** 2)
    return 0.5 + (np.arctan2(c, s) + c * s / (1 - (e * np.sin(w)) ** 2)) / np.pi
rows = []
for _, r in J.iterrows():
    e = np.abs(rng.normal(r.eccentricity, r.eccentricity_error, 20000))
    w = rng.normal(math.radians(r.arg_periastron), math.radians(r.arg_periastron_error), 20000)
    best = None
    for f in (0, math.pi):
        pp = sterne(e, w + f); d = (np.median(pp) - r.sec_phase + 0.5) % 1 - 0.5
        z = d / math.hypot(np.std(pp), 0.0005)
        if best is None or abs(z) < abs(best[0]): best = (z, np.median(pp), np.std(pp))
    rows.append(dict(review_id=r.review_id, P=r.P_d, solution_type=r.solution_type, e_dr4=r.eccentricity, phase2=r.sec_phase,
                     phase2_dr4=round(best[1], 4), phase2_dr4_err=round(best[2], 4), z=round(best[0], 2),
                     ecosw=round(math.pi / 2 * (r.sec_phase - 0.5), 4)))
R = pd.DataFrame(rows)
P_('Rows added from the 2-min SPOC targets:'); P_(R.to_string(index=False))
U = pd.concat([D[['review_id', 'z_phase', 'ecosw_ecl']].rename(columns={'z_phase': 'z', 'ecosw_ecl': 'ecosw'}), R[['review_id', 'z', 'ecosw']]])
U = U[U.review_id != 'R1446']
b = np.random.default_rng(0)
for name, m in [('all', U.z == U.z), ('eccentric |ecosw|>0.03', U.ecosw.abs() > 0.03), ('near-circular', U.ecosw.abs() <= 0.03)]:
    z = U[m].z.abs().to_numpy()
    boot = [np.median(b.choice(z, len(z))) / 0.6745 for _ in range(20000)]
    n2, exp2 = int((z > 2).sum()), 0.0455 * len(z)
    p = 1 - sum(math.exp(-exp2) * exp2 ** k / math.factorial(k) for k in range(n2))
    P_(f'{name:24s} n {len(z):3d} scale {np.median(z) / 0.6745:.2f} (95% {np.percentile(boot, 2.5):.2f}-{np.percentile(boot, 97.5):.2f}) '
       f'>2 sigma {n2} vs {exp2:.1f} expected (Poisson p {p:.4f}) >3 {int((z > 3).sum())} vs {0.0027*len(z):.1f}')
open(H + 'dr4-ecc-union-output.txt', 'w').write('\n'.join(OUT) + '\n')
