r"""The two questions behind Duet's run-98 asks, answered from the joined CSVs.

Ask 1's point is not the join but the lesson T097 taught: Gaia DR4's
eclipsing-binary table can carry a wrong period. So for every catalogue star
that has a DR4 EB row, compare 1/frequency against the eclipse period the
paper measured, allowing the usual aliases (1/2, 2, 1/3, 3 x).

Ask 2's test, in their words: do the catalogue's eclipsers' astrometric
inclinations pile up near 90 degrees? The comparison is against 2,934 DR4
orbits with an inclination at P < 100 d, sampled by modulus. An isotropic set
of orbital poles gives a density in i proportional to sin i, which already
peaks at 90 degrees -- so the control is the whole test, and the statistic has
to be the excess over it, not the shape on its own.

    python analyse.py
"""
import csv
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def rows(name):
    return list(csv.DictReader(open(os.path.join(HERE, name), encoding="utf-8")))


def f(r, k):
    v = r.get(k, "")
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


print("# Ask 1: does DR4's eclipsing-binary period match the eclipse period?\n")
eb = [r for r in rows("dr4-eb-novelty.csv") if f(r, "frequency")]
print(f"{len(eb)} of 2,050 catalogue rows have a DR4 vari_eclipsing_binary row")
ALIASES = {"1x": 1.0, "2x": 2.0, "0.5x": 0.5, "3x": 3.0, "1/3x": 1 / 3}
tally = {k: 0 for k in ALIASES}
tally["none of these"] = 0
offenders = []
for r in eb:
    p_eb = 1.0 / f(r, "frequency")
    p_ecl = f(r, "eclipse_period_d")
    if not p_ecl:
        continue
    hit = None
    for name, mult in ALIASES.items():
        if abs(p_eb - mult * p_ecl) / (mult * p_ecl) < 0.01:
            hit = name
            break
    tally[hit or "none of these"] += 1
    if hit is None:
        offenders.append((r["row_id"], r["tic"], p_ecl, p_eb,
                          f(r, "global_ranking"), r.get("model_type", ""),
                          f(r, "derived_primary_ecl_depth")))
for k, v in sorted(tally.items(), key=lambda kv: -kv[1]):
    print(f"   DR4 EB period = {k:14s} {v:4d}")
print(f"\n   {len(offenders)} disagree with the eclipse period and with every "
      f"alias tried\n   ({100 * len(offenders) / max(1, len(eb)):.0f}% of the "
      f"stars DR4's EB table does carry).")
print("   deepest-ranked ten, as the T097 class to check by hand:")
for o in sorted(offenders, key=lambda o: -(o[4] or 0))[:10]:
    print(f"     {o[0]:>6s} TIC {o[1]:>11s}  eclipse {o[2]:9.4f} d   "
          f"DR4 EB {o[3]:9.4f} d   ranking {o[4]:.2f}  {o[5]:14s} "
          f"primary depth {o[6]:.3f} mag")

print("\n\n# Ask 2: do the astrometric inclinations pile up at 90 degrees?\n")
cat_i = [f(r, "inclination") for r in rows("dr4-orbits.csv")]
cat_i = np.array([x for x in cat_i if x is not None])
ctl_i = [f(r, "inclination") for r in rows("dr4-inclination-control.csv")]
ctl_i = np.array([x for x in ctl_i if x is not None])
# An inclination near 0 or 180 is the same geometry; fold to 0-90 so the two
# conventions ESA uses cannot split one pile into two.
fold = lambda a: np.minimum(a, 180.0 - a)
cat_f, ctl_f = fold(cat_i), fold(ctl_i)
print(f"catalogue eclipsers with a DR4 inclination: {len(cat_i)}")
print(f"control orbits (P < 100 d, inclination present): {len(ctl_i)}")
print(f"  median folded inclination: catalogue {np.median(cat_f):.1f} deg, "
      f"control {np.median(ctl_f):.1f} deg")
for lo in (0, 30, 50, 60, 70, 80, 85):
    hi = 90
    a = float(np.mean(cat_f >= lo))
    b = float(np.mean(ctl_f >= lo))
    print(f"  i >= {lo:2d} deg: catalogue {100 * a:5.1f}%   "
          f"control {100 * b:5.1f}%   ratio {a / b if b else float('nan'):.2f}")
# A sin i reference, which is what isotropic poles give.
grid = np.linspace(0, 90, 10001)
w = np.sin(np.radians(grid))
for lo in (70, 80, 85):
    iso = float(w[grid >= lo].sum() / w.sum())
    print(f"  i >= {lo} deg under exactly isotropic poles: {100 * iso:5.1f}%")
# Two-sample KS, by hand, so the whole statement is in one file.
allv = np.sort(np.concatenate([cat_f, ctl_f]))
F1 = np.searchsorted(np.sort(cat_f), allv, side="right") / len(cat_f)
F2 = np.searchsorted(np.sort(ctl_f), allv, side="right") / len(ctl_f)
D = float(np.max(np.abs(F1 - F2)))
ne = len(cat_f) * len(ctl_f) / (len(cat_f) + len(ctl_f))
lam = (np.sqrt(ne) + 0.12 + 0.11 / np.sqrt(ne)) * D
p = 2 * sum((-1) ** (k - 1) * np.exp(-2 * k * k * lam * lam)
            for k in range(1, 101))
print(f"\n  two-sample KS: D = {D:.4f}, approximate p = {max(min(p, 1), 0):.2e}")
