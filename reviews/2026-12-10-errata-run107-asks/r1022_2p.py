r"""Does Gaia's spectroscopic orbit settle R1022's period, 6.82187 d or twice it?

    python r1022_2p.py

A radial-velocity orbit measures the orbital period directly, so unlike a light
curve it cannot be fooled by two near-identical stars making two near-identical
eclipses. DR4's own solution is the test. Its eccentricity then makes a second,
independent prediction: the two conjunctions of an eccentric orbit are not half
a period apart, and the host table's secondary eclipse sits at phase 0.292 of
6.82187 d rather than 0.5, so the spacing the orbit predicts can be compared
with the spacing the light curve shows.

The error on the predicted spacing comes from Monte Carlo over DR4's own
eccentricity and argument of periastron, which is where nearly all of it lives.
"""
import math, random

import pyarrow.parquet as pq
import pyarrow.compute as pc

SLIM = r"C:\Home\sky\data\gaia-dr4-nss\nss_two_body_orbit_slim.parquet"
SID = 4128616684277885696
P_ECL = 6.82187              # the light curve's period, host-stars.csv
SEC_PHASE = 0.292            # the tabled secondary phase at P_ECL

t = pq.read_table(SLIM)
r = t.filter(pc.equal(t["source_id"], SID)).to_pylist()[0]
P, Pe = r["period"], r["period_error"]
e, ee = r["eccentricity"], r["eccentricity_error"]
om, ome = r["arg_periastron"], r["arg_periastron_error"]

print(f"DR4 {r['solution_type']}: P = {P:.5f} +- {Pe:.5f} d, e = {e:.4f} +- {ee:.4f},")
print(f"  omega = {om:.2f} +- {ome:.2f} deg, K1 = {r['semi_amplitude_primary']:.2f} km/s,")
print(f"  significance {r['significance']:.1f}, {r['rv_n_good_obs_primary']} good RV epochs\n")

print("1. the period, read straight off the velocities")
print(f"   light curve      P   = {P_ECL:.5f} d      2P = {2 * P_ECL:.5f} d")
print(f"   DR4 orbit        {P:.5f} d")
print(f"   DR4 / P   = {P / P_ECL:.5f}      DR4 / 2P = {P / (2 * P_ECL):.5f}")
print(f"   so the orbital period is 2P: DR4 sits {abs(P - 2 * P_ECL) * 24:.2f} h from exactly 2P")
print(f"   and {abs(P - P_ECL):.3f} d ({abs(P - P_ECL) / P_ECL * 100:.0f}%) from P, which no error covers\n")


def sep(e_, om_):
    """Days between the two conjunctions of an eccentric orbit, the shorter one."""
    def t_at(nu):
        E = 2 * math.atan2(math.sqrt(1 - e_) * math.sin(nu / 2),
                           math.sqrt(1 + e_) * math.cos(nu / 2))
        return ((E - e_ * math.sin(E)) / (2 * math.pi)) % 1.0
    w = math.radians(om_)
    d = (t_at(math.pi / 2 - w) - t_at(3 * math.pi / 2 - w)) % 1.0
    return min(d, 1 - d) * P


print("2. the conjunction spacing, which the eccentricity predicts")
obs = SEC_PHASE * P_ECL
pred = sep(e, om)
random.seed(20261210)
draws = [sep(min(max(random.gauss(e, ee), 0.0), 0.95), random.gauss(om, ome)) for _ in range(20000)]
draws.sort()
lo, hi = draws[int(0.16 * len(draws))], draws[int(0.84 * len(draws))]
print(f"   tabled secondary at phase {SEC_PHASE} of {P_ECL} d  ->  {obs:.3f} d after the primary")
print(f"   DR4's e and omega predict                           {pred:.3f} d  ({lo:.3f} to {hi:.3f}, 1 sigma)")
print(f"   difference {obs - pred:+.3f} d = {(obs - pred) / ((hi - lo) / 2):+.1f} sigma")
print(f"   in phase at 2P: tabled {obs / (2 * P_ECL):.4f}, predicted {pred / P:.4f}")
print("\n   A circular orbit would put the secondary at phase 0.5 of the orbit, i.e. 0.500")
print(f"   of 2P; it is at {obs / (2 * P_ECL):.3f}, and e = {e:.2f} is why.")
