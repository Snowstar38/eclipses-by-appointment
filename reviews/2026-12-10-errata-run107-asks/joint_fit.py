r"""Joint fit of the companion's temperature and radius to Gaia DR4's three band
depths of TIC 209577030's occultation.

    python joint_fit.py

The occultation is total, so depth_X = L2_X / (L1_X + L2_X) in every band, which
depends on the companion's temperature T2 and on k = R2/R1. A ratio of two
depths cancels k and fixes T2; the absolute depths then fix k. Gaia resolves at
about 1 arcsec, and the nearest neighbour of any consequence is 18.9 arcsec away
carrying a few per cent of the light, so unlike ASAS-SN's 16-arcsec aperture
these absolute depths need no grey correction and both parameters are free.

Errors are the null-window rms per band, which is what the three in-window
transits support; the two of them in one eclipse are not independent, so the
grid is also run with the pair averaged into one point.
"""
import math, os

HCK_NM = 1.438776877e7
PB = r"C:\Home\tmp\opus-dr4-asks\passbands"
T1 = 5062.583
FILES = {"G": "GAIA3.G.dat", "BP": "GAIA3.Gbp.dat", "RP": "GAIA3.Grp.dat", "TESS": "TESS.dat"}
MEAS = {"G": (0.043391, 0.006974), "BP": (0.050944, 0.009689), "RP": (0.031552, 0.006850)}


def passband(name):
    out = []
    for line in open(os.path.join(PB, FILES[name])):
        p = line.split()
        if len(p) == 2:
            try:
                out.append((float(p[0]) / 10.0, float(p[1])))
            except ValueError:
                pass
    return out


BANDS = {n: passband(n) for n in FILES}


def planck(lam, t):
    return 1.0 / (lam ** 5 * (math.exp(HCK_NM / (lam * t)) - 1))


def integral(name, t):
    pts = BANDS[name]
    return sum(0.5 * (a[1] * planck(a[0], t) * a[0] + b[1] * planck(b[0], t) * b[0])
               * (b[0] - a[0]) for a, b in zip(pts, pts[1:]))


I1 = {n: integral(n, T1) for n in FILES}


def depth(name, t2, k):
    r = k * k * integral(name, t2) / I1[name]
    return r / (1 + r)


def chi2(t2, k):
    return sum(((depth(b, t2, k) - m) / e) ** 2 for b, (m, e) in MEAS.items())


T2S = range(5200, 14001, 25)
KS = [0.060 + 0.0005 * i for i in range(301)]
grid = [(chi2(t2, k), t2, k) for t2 in T2S for k in KS]
best = min(grid)
print("Gaia DR4, three bands, two free parameters (1 degree of freedom)")
for b, (m, e) in MEAS.items():
    print("  %-3s measured %6.1f +- %.1f ppt    model %6.1f ppt"
          % (b, m * 1e3, e * 1e3, depth(b, best[1], best[2]) * 1e3))
print("  best fit  T2 = %d K,  R2/R1 = %.3f,  chi2 = %.2f for 1 dof" % (best[1], best[2], best[0]))

# profile each parameter: delta chi2 = 1 over the other
for name, idx in (("T2 (K)", 1), ("R2/R1", 2)):
    vals = sorted({g[idx] for g in grid})
    prof = {v: min(g[0] for g in grid if g[idx] == v) for v in vals}
    inside = [v for v in vals if prof[v] <= best[0] + 1.0]
    fmt = "%d" if idx == 1 else "%.3f"
    print(("  %-7s best " + fmt + ", delta chi2 <= 1 over " + fmt + " to " + fmt)
          % (name, best[idx], min(inside), max(inside)))

print("\n  the two transits in one eclipse averaged into a single point:")
M2 = {"G": (0.043391, 0.006974 * math.sqrt(3 / 2)),
      "BP": (0.050944, 0.009689 * math.sqrt(3 / 2)),
      "RP": (0.031552, 0.006850 * math.sqrt(3 / 2))}
old = dict(MEAS)
MEAS.clear(); MEAS.update(M2)
grid2 = [(chi2(t2, k), t2, k) for t2 in T2S for k in KS]
b2 = min(grid2)
vals = sorted({g[1] for g in grid2})
prof = {v: min(g[0] for g in grid2 if g[1] == v) for v in vals}
ins = [v for v in vals if prof[v] <= b2[0] + 1.0]
print("      T2 = %d K (%d to %d), R2/R1 = %.3f" % (b2[1], min(ins), max(ins), b2[2]))
MEAS.clear(); MEAS.update(old)

print("\n  TESS-band depth at the joint fit: %.1f ppt (Duet measures 37)"
      % (depth("TESS", best[1], best[2]) * 1e3))
print("  the two-disc fit's R2/R1 was 0.109 and its 3.8%% of TESS light wanted 7445 K")
