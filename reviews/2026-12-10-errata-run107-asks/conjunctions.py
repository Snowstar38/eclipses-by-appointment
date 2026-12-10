r"""Where does Gaia's own spectroscopic orbit put the conjunctions, and does the
eclipse ephemeris agree?

    python conjunctions.py <source_id> [--near BTJD ...]

The eclipse ephemeris of a star Gaia also fits an orbit to is testable without
any more photometry: the orbit's own periastron time, eccentricity and argument
of periastron fix both conjunctions, and a conjunction is where an eclipse has
to be. This converts DR4's t_periastron (relative to ref_epoch J2017.5 =
JD 2457936.875, so BTJD = t_periastron + 936.875) to the two conjunction times
nearest each BTJD asked for.

Superior conjunction of the primary -- the primary behind, so the primary is the
occulted star -- is at true anomaly 90 - omega; inferior conjunction, the
primary in front, at 270 - omega.
"""
import math, sys

import pyarrow.parquet as pq
import pyarrow.compute as pc

SLIM = r"C:\Home\sky\data\gaia-dr4-nss\nss_two_body_orbit_slim.parquet"
J2017_5_BTJD = 936.875

a = sys.argv[1:]
sid = int(a[0])
near = [float(x) for x in a[a.index("--near") + 1:]] if "--near" in a else []

t = pq.read_table(SLIM)
row = t.filter(pc.equal(t["source_id"], sid)).to_pylist()
if not row:
    sys.exit("no DR4 orbit for that source")
r = row[0]
P, e = r["period"], r["eccentricity"]
om = math.radians(r["arg_periastron"])
tp = r["t_periastron"] + J2017_5_BTJD
print(f"DR4 {r['solution_type']} for {sid}")
print(f"  P = {P:.5f} +- {r['period_error']:.5f} d   e = {e:.4f} +- {r['eccentricity_error']:.4f}")
print(f"  omega = {r['arg_periastron']:.2f} +- {r['arg_periastron_error']:.2f} deg")
print(f"  t_periastron = BTJD {tp:.4f} +- {r['t_periastron_error']:.4f}")
print(f"  K1 = {r['semi_amplitude_primary']:.2f} km/s, significance {r['significance']:.1f}")


def time_at_true_anomaly(nu):
    """Time since periastron for a true anomaly, through eccentric then mean anomaly."""
    E = 2 * math.atan2(math.sqrt(1 - e) * math.sin(nu / 2), math.sqrt(1 + e) * math.cos(nu / 2))
    M = E - e * math.sin(E)
    return (M / (2 * math.pi)) * P % P


dt = {"superior (primary occulted)": time_at_true_anomaly(math.pi / 2 - om),
      "inferior (primary in front)": time_at_true_anomaly(3 * math.pi / 2 - om)}
for name, d in dt.items():
    print(f"  {name}: {d:.4f} d after periastron")

for want in near:
    print(f"\n  conjunctions nearest BTJD {want}:")
    for name, d in dt.items():
        n = round((want - tp - d) / P)
        tc = tp + d + n * P
        # how far the period error alone carries this prediction
        slip = abs(n) * r["period_error"]
        print(f"    {name:30s} BTJD {tc:10.4f}  (E = {n:+4d}, {tc - want:+7.3f} d from it; "
              f"period error alone carries it {slip:.3f} d)")
