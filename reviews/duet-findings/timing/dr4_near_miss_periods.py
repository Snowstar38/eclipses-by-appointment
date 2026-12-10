"""R1683, R1609 and R1622 have one TESS sector each (20, 47, 50; tess-point lists no other through sector 110), and
their tabled periods are not the periods of their own eclipses in that sector. Gaia DR4's velocity orbits sit 16-100
sigma from the tabled periods (reviews/2026-12-10-earthshine-dr4-p-or-2p/dr4-p-or-2p.csv); here every eclipse in the
sector is timed with a template from the star's own TESS-SPOC light curve (two_eclipse_tools.py, finest product only),
and a straight ephemeris gives the in-sector period, set against the tabled one and DR4's. R1683 also has a DR4
vari_eclipsing_binary row (reviews/2026-12-08-errata-run98-asks/dr4-eb-novelty.csv) at half its period. Last, how far
the tabled period has carried each eclipse from where it is by 2026-12-10 (BTJD 4384.5).
Run from the repository root:  python3 reviews/duet-findings/timing/dr4_near_miss_periods.py
Print goes to timing/dr4-near-miss-periods-output.txt; every timed eclipse to timing/dr4-near-miss-periods.csv.
Needs numpy, pandas, astropy. Network on first run (MAST's public bucket)."""
import os, sys, io
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from two_eclipse_tools import retime, means, setup, BEST
HERE = os.path.dirname(os.path.abspath(__file__))
out = io.StringIO()
def pr(*a):
    print(*a); print(*a, file=out)
# review id: tic, adopted P, DR4 P, DR4 P error, eclipse half-width in phase (TESS-SPOC FFI duration / 2P)
SYS = {'R1683': (321414434, 6.292617, 6.286324834, 6.304918e-05, 0.016),
       'R1609': (361921855, 2.006198, 2.006641676, 2.302369e-05, 0.021),
       'R1622': (457896311, 2.068560, 2.068848688, 1.7498667e-05, 0.018)}
ROWS = []
DR4EB = {'R1683': 2 / 0.318129}   # DR4 photometric frequency 0.318129 c/d, at half the period
NOW = 4384.5
NEW = {}
def primaries_period(tic, P, half):
    D, k, T0, sec = setup(tic, P, half); ev = retime(P, D, k, T0, sec, half)
    best = min(ev['product'].unique(), key=BEST.index); q = ev[(ev.err_min < 10) & (ev['product'] == best) & (ev.eclipse == 'pri')]
    s_ = np.maximum(q.err_min.values, 0.2); A = np.vstack([np.ones(len(q)), q.cycle]).T / s_[:, None]
    return P + np.linalg.lstsq(A, q.oc_min.values / s_, rcond=None)[0][1] / 1440


for rid, (tic, Pt, Pd, ePd, half) in SYS.items():
    # The template is the sector folded on the trial period, so a wrong period smears it; the times are taken twice,
    # the second time on a template folded at the first pass's period, and the second pass is reported.
    P = primaries_period(tic, Pt, half)
    pr(f"\n{rid}: first pass on the tabled {Pt} d gives {P:.6f} d; the template is refolded there")
    D, k, T0, sec = setup(tic, P, half)
    ev = retime(P, D, k, T0, sec, half); S = means(ev)
    b = S.assign(r=S['product'].map(BEST.index)).sort_values('r').groupby(['sector', 'eclipse']).head(1).copy()
    b = b[b.eclipse == 'pri'].sort_values('btjd')
    pr(f"{rid} TIC {tic}: template period {P:.6f} d, tabled {Pt} d, DR4 {Pd:.6f} +- {ePd:.6f} d; T0 BTJD {T0:.5f} (template {k[1]} s{k[0]}); "
       f"sectors with primaries: {list(b.sector)}")
    # every primary and secondary in the sector (one product, the finest), each with its own error, on one straight ephemeris
    best = min(ev['product'].unique(), key=BEST.index); g = ev[(ev.err_min < 10) & (ev['product'] == best)].copy(); g['E'] = g.cycle + (g.eclipse == 'sec') * sec
    for lab, q in (('primaries', g[g.eclipse == 'pri']), ('both eclipses', g)):
        if len(q) < 3: continue
        X = np.vstack([np.ones(len(q)), q.E, (q.eclipse == 'sec').astype(float)]).T if lab == 'both eclipses' else np.vstack([np.ones(len(q)), q.E]).T
        s_ = np.maximum(q.err_min.values, 0.2); A = X / s_[:, None]
        c = np.linalg.lstsq(A, q.oc_min.values / s_, rcond=None)[0]; cov = np.linalg.inv(A.T @ A)
        r = q.oc_min.values - X @ c; chi = np.sum((r / s_) ** 2); dof = len(q) - X.shape[1]
        sc = max(1, np.sqrt(chi / dof)) if dof > 0 else 1
        Pf, eP = P + c[1] / 1440, np.sqrt(cov[1, 1]) * sc / 1440
        pr(f"  in-sector {lab} ({best}): n {len(q)}, P {Pf:.6f} +- {eP:.6f} d (chi2 {chi:.1f} for {dof}, error scaled x{sc:.2f}); "
           f"tabled {(Pt - Pf) / eP:+.1f} sigma, DR4 {(Pd - Pf) / np.hypot(eP, ePd):+.1f} sigma from it; "
           f"DR4 vs tabled moves the sector's last eclipse {(Pd - Pt) * (q.E.max() - q.E.min()) * 1440:+.1f} min from its first")
        if lab == 'primaries': NEW[rid] = (Pf, eP, T0, Pt, Pd, ePd)
        for _, row in q.iterrows():
            ROWS.append(dict(review_id=rid, fit=lab, sector=row.sector, product=row['product'], eclipse=row.eclipse, cycle=row.E,
                             btjd=row.btjd, oc_min_vs_template_period=row.oc_min, err_min=row.err_min)) if lab == 'both eclipses' else None
    if len(b) < 2:
        continue
    E = np.round((b.btjd.values - T0) / P); y = b.oc.values; s = np.hypot(b.err.values, 0.3)
    X = np.vstack([np.ones_like(E), E]).T; c = np.linalg.lstsq(X / s[:, None], y / s, rcond=None)[0]
    cov = np.linalg.inv((X / s[:, None]).T @ (X / s[:, None])); r = y - X @ c
    Pfit = P + c[1] / 1440; ePfit = np.sqrt(cov[1, 1]) / 1440
    chi = np.sum((r / s) ** 2)
    span = b.btjd.max() - b.btjd.min(); dr4_drift = (Pd - P) * (E.max() - E.min()) * 1440
    pr(f"  TESS period {Pfit:.7f} +- {ePfit:.7f} d over {span:.0f} d ({int(E.max() - E.min())} cycles); chi2 {chi:.1f} for {len(b) - 2}")
    pr(f"  DR4 minus TESS: {(Pd - Pfit) * 86400:+.1f} s per cycle = {(Pd - Pfit) / np.hypot(ePd, ePfit):+.0f} sigma; "
       f"DR4's period would drift the eclipses {dr4_drift:+.0f} min ({dr4_drift / 1440 / P:+.2f} cycles) across this span")
    pr(f"  nearest DR4-compatible alias over this span: P + k P^2/span needs |k| >= 1 -> {P ** 2 / span * 86400:.0f} s steps")
    for (sct, bt, o, e) in zip(b.sector, b.btjd, r, s):
        ROWS.append(dict(review_id=rid, sector=sct, btjd=round(bt, 4), oc_resid_min=round(o, 2), err_min=round(e, 2)))
        pr(f"   s{sct}: residual {o:+.2f} +- {e:.2f} min")
pr("\nPeriods side by side, and how far the tabled period puts each eclipse from where it is on 2026-12-10:")
for rid, (Pf, eP, T0, Pt, Pd, ePd) in NEW.items():
    n = round((NOW - T0) / Pf); eb = f", DR4 photometry {DR4EB[rid]:.6f} d ({(DR4EB[rid] - Pf) / eP:+.1f} sigma)" if rid in DR4EB else ''
    w = np.average([Pf, Pd], weights=[eP ** -2, ePd ** -2]); ew = np.hypot(eP ** -2, ePd ** -2) ** 0 / np.sqrt(eP ** -2 + ePd ** -2)
    pr(f"  {rid}: TESS sector {Pf:.6f} +- {eP:.6f}, DR4 velocities {Pd:.6f} +- {ePd:.6f}{eb}; tabled {Pt}. "
       f"Weighted TESS + DR4 velocities {w:.6f} +- {ew:.6f} d. After {n} cycles the tabled period is {(Pt - Pf) * n * 24:+.1f} h off "
       f"(new period's own error {eP * n * 24:.1f} h with TESS alone, {ew * n * 24:.1f} h combined)")
pd.DataFrame(ROWS).to_csv(os.path.join(HERE, 'dr4-near-miss-periods.csv'), index=False)
open(os.path.join(HERE, 'dr4-near-miss-periods-output.txt'), 'w').write(out.getvalue())
