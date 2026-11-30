"""R623: do the eccentric light-travel branches of r623_gaia_branches.py predict the eclipse period inside each
TESS sector? Inside one sector a light-travel orbit only tilts the times, so the local period per sector and eclipse
family (a line through that sector's times; error scaled by the line's reduced chi2 when above 1) measures
P_in (1 + d tau/dt) free of any offset between sectors or products. For each branch (P_out, e, omega, T_peri from
r623-gaia-branches.csv; amplitude and per-family linear ephemerides re-solved on all 160 times) the model's local
periods are compared with the measured ones; then the local periods alone are fitted over a P_out grid of 300-8000 d with
e, omega and T_peri free (amplitude and the two inner periods solved linearly), circular orbits included, and the
short island they allow is fitted to all the times.
Run from the repository root (about 11 minutes): numpy. Prints to timing/r623-branch-slopes-output.txt."""
import csv, math, os, sys
import numpy as np
sys.path.insert(0, 'reviews/duet-findings/timing')
from r623_gaia_branches import load, design, solve, shape, fit_fixed_P

HERE = 'reviews/duet-findings/timing/'
L = []
def say(s=''):
    print(s); L.append(s); sys.stdout.flush()

fam, t, s, n = load()
sect = np.array([int(r['sector']) for r in csv.DictReader(open(HERE + 'r623-events-earthshine.csv'))])
w = 1 / s ** 2; B = design(fam, n)
groups = []
for f in ('P', 'S'):
    for sc in sorted(set(sect[fam == f])):
        m = (fam == f) & (sect == sc)
        if m.sum() < 4:
            continue
        x = n[m] - n[m].mean(); A = np.column_stack([np.ones(m.sum()), x]); W = w[m]
        C = np.linalg.inv(A.T @ (A * W[:, None])); b = C @ (A.T @ (W * t[m]))
        chi = float(np.sum(W * (t[m] - A @ b) ** 2)); r2 = chi / (m.sum() - 2)
        groups.append(dict(f=f, sector=sc, m=m, P=b[1], err=math.sqrt(C[1, 1] * max(1, r2)), r2=r2, tmid=t[m].mean()))
Pm = np.array([g['P'] for g in groups]); Pe = np.array([g['err'] for g in groups])
say(f"{len(groups)} sector-family groups; local-period errors {Pe.min() * 86400:.2f}-{Pe.max() * 86400:.2f} s; "
    f"line reduced chi2 inside sectors: median {np.median([g['r2'] for g in groups]):.2f}, max {max(g['r2'] for g in groups):.2f}")


def local_periods(model_t):
    out = []
    for g in groups:
        m = g['m']; x = n[m] - n[m].mean()
        out.append(np.polyfit(x, model_t[m], 1)[0])
    return np.array(out)


# 1. the branches as fitted to all times
say('branches fitted to all 160 times (r623-gaia-branches.csv), their local periods against the measured ones:')
Bw = B * w[:, None]; bl = np.linalg.inv(B.T @ Bw) @ (Bw.T @ t)
lin = local_periods(B @ bl)
say(f"   linear ephemerides: slope chi2 {np.sum(((Pm - lin) / Pe) ** 2):.1f} for {len(Pm)}")
rows = list(csv.DictReader(open(HERE + 'r623-gaia-branches.csv')))
for r in rows:
    Pout, e, om, tp = float(r['P_out']), float(r['e']), math.radians(float(r['omega_deg'])), float(r['T_peri'])
    g = shape(t, Pout, e, om, tp); c, b, _ = solve(t, w, B, g)
    mod = np.column_stack([B, g]) @ b
    lp = local_periods(mod)
    say(f"   P_out {int(Pout):6d} (e {e:.2f}): times chi2 {c:.1f}; slope chi2 {np.sum(((Pm - lp) / Pe) ** 2):.1f} for {len(Pm)}")

# 2. slopes alone
say('local periods alone, P_in per family and amplitude solved linearly, e / omega / T_peri on a grid:')
fam_g = np.array([g['f'] for g in groups]); tm = np.array([g['tmid'] for g in groups])
W2 = 1 / Pe ** 2


def slope_design(Pout, e, om, tp, h=0.5):
    # d tau/dt at each group's mid-time (numerical), times the group's inner period ~ P: P_loc = P_in + P_in A dshape/dt
    d = (shape(tm + h, Pout, e, om, tp) - shape(tm - h, Pout, e, om, tp)) / (2 * h)
    return np.column_stack([(fam_g == 'P').astype(float), (fam_g == 'S').astype(float), 2.41025 * d])


def slope_fit(Pout):
    best = None
    for e in np.arange(0, 0.91, 0.05):
        for om in np.radians(np.arange(0, 360, 10 if e > 0 else 360)):
            for ph in np.arange(0, 1, 1 / 72):
                A = slope_design(Pout, e, om, 1700 + ph * Pout)
                C = np.linalg.inv(A.T @ (A * W2[:, None])); b = C @ (A.T @ (W2 * Pm))
                chi = float(np.sum(W2 * (Pm - A @ b) ** 2))
                if best is None or chi < best[0]:
                    best = (chi, e, om, ph, b)
    return best


res = []
for Pout in (300, 400, 500, 600, 650, 700, 800, 1000, 1200, 1500, 1800, 2000, 2200, 2500, 3000, 3500, 4000, 5000, 8000):
    chi, e, om, ph, b = slope_fit(Pout)
    # circular, for comparison
    cc = min(float(np.sum(W2 * (Pm - slope_design(Pout, 0, 0, 1700 + p * Pout) @ np.linalg.lstsq(
        slope_design(Pout, 0, 0, 1700 + p * Pout) * np.sqrt(W2)[:, None], Pm * np.sqrt(W2), rcond=None)[0]) ** 2)) for p in np.arange(0, 1, 1 / 72))
    res.append((Pout, chi, cc, e, b[2] * 86400))
    say(f"   P_out {Pout:5d}: eccentric best chi2 {chi:6.1f} (e {e:.2f}, omega {math.degrees(om):.0f}, amplitude {b[2] * 86400:+.0f} s); circular {cc:6.1f}  (dof {len(Pm) - 6} / {len(Pm) - 4})")
say('the short slope-only island against all 160 times (eccentric light-travel fit at fixed P_out, as r623_gaia_branches.py):')
for Pout in (600, 630, 650):
    c, e, om, tp = fit_fixed_P(t, w, B, Pout)
    say(f"   P_out {Pout}: times chi2 {c:.1f} for 151 (e {e:.2f}); the >= 1800 d branches give 164.9-174.0")
open(HERE + 'r623-branch-slopes-output.txt', 'w').write('\n'.join(L) + '\n')
