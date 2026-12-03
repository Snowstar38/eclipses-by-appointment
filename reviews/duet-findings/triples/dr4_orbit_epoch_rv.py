"""Gaia DR4's astrometric outer orbits of R417 and R220 put into DR4's own epoch velocities of the eclipsing pair.

The outer orbit's period, eccentricity, argument of periastron and periastron time come from triples/dr4-orbits.csv
(t_periastron counts from J2017.5 = BTJD 936.875); its systemic curve K3 [cos(nu + w) + e cos w] is added to the
pair's own orbit (period fixed at the eclipse period; K, sqrt(e) cos w, sqrt(e) sin w, periastron free) and a
constant, with K3 the only outer parameter, signed and free. Each pair's velocities get the jitter that brings the
constant-gamma fit to chi2/dof = 1 (triples/dr4_epoch_rv_gamma.py). Also printed: K3 with the period scanned over
DR4's 3-sigma range (shape otherwise DR4's), the pair's outer semi-major axis a12 sin i = K3 P sqrt(1 - e^2) / 2 pi,
set against DR4's photocentre semi-major axis in au (photocentre = pair for a dark tertiary), and the tertiary mass
from the velocity mass function at DR4's inclination with the pair's mass (R417 1.87 M_sun from r417_dr4.py; R220
from its masses entry, 2.4 M_sun). Last, R417's own inner e cos w and e sin w from the same fit, with errors from
300 noise realisations. Needs numpy, scipy. Run from the repository root; prints what is kept in
triples/dr4-orbit-epoch-rv-output.txt.
"""
import csv, os, sys
import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'timing'))
from dr4_epoch_rv_gamma import load, fit, kepE, PECL

JIT = {'R417': 2.18, 'R220': 5.95}
M12 = {'R417': 1.87, 'R220': 2.4}
orb = {r['review_id']: r for r in csv.DictReader(open(os.path.join(HERE, 'dr4-orbits.csv')))}


def shape(t, P, e, tp, w):
    E = kepE(2 * np.pi * (t - tp) / P, e)
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return np.cos(nu + w) + e * np.cos(w)


def k3_fit(t, v, s, Pin, g, p0):
    one = np.ones((len(t), 1)); B = np.column_stack([one, g])
    c, p = fit(t, v, s, Pin, B, start=p0)
    from dr4_epoch_rv_gamma import inner
    X = B / s[:, None]; r = v - inner(p, t, Pin)
    k = np.linalg.lstsq(X, r / s, rcond=None)[0][1]
    return c, k, np.sqrt(np.linalg.inv(X.T @ X)[1, 1])


for rid in ('R417', 'R220'):
    o = orb[rid]
    P, Pe = float(o['period_d']), float(o['period_err_d'])
    e, w = float(o['eccentricity']), np.radians(float(o['arg_periastron_deg']))
    tp = 936.875 + float(o['t_periastron_gaia_d']); inc = np.radians(float(o['inclination_deg']))
    a_ph = float(o['semi_major_axis_mas']) / float(o['parallax_mas'])
    t, v, s0 = load(rid); s = np.hypot(s0, JIT[rid]); n = len(t); Pin = PECL[rid]
    c0, p0 = fit(t, v, s, Pin, np.ones((n, 1)))
    c, k, ke = k3_fit(t, v, s, Pin, shape(t, P, e, tp, w), p0)
    a12 = abs(k) * P * 86400 * np.sqrt(1 - e * e) / (2 * np.pi) / 1.495978707e8
    fm = (abs(k) * 1e5) ** 3 * (P * 86400) * (1 - e * e) ** 1.5 / (2 * np.pi * 6.674e-8) / 1.989e33
    lo, hi = 0.0, 10.0
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if (m * np.sin(inc)) ** 3 / (M12[rid] + m) ** 2 < fm else (lo, m)
    print(f"{rid}: DR4 orbit P {P:.1f} +- {Pe:.1f} d, e {e:.3f}, w {np.degrees(w):.1f} deg, periastron BTJD {tp:.1f}, "
          f"i {np.degrees(inc):.1f} deg, photocentre {a_ph:.4f} au; {n} epochs, jitter {JIT[rid]} km/s")
    print(f"   constant gamma chi2 {c0:.1f} for {n - 5} dof; with DR4's outer orbit chi2 {c:.1f} for {n - 6} "
          f"(delta chi2 {c - c0:+.1f}); K3 {k:+.2f} +- {ke:.2f} km/s ({abs(k) / ke:.1f} sigma)")
    print(f"   pair's outer orbit a12 sin i {a12:.4f} au (+- {a12 * ke / abs(k):.4f}) against the photocentre's "
          f"{a_ph:.4f} au; f(m3) {fm:.5f} M_sun, m3 {m:.3f} M_sun at i {np.degrees(inc):.1f} deg with a {M12[rid]} M_sun pair")
    scan = []
    for Pt in np.linspace(P - 3 * Pe, P + 3 * Pe, 13):
        cc, kk, kke = k3_fit(t, v, s, Pin, shape(t, Pt, e, tp, w), p0)
        scan.append((Pt, cc, kk, kke))
    print("   period scan (shape and periastron DR4's): " + ", ".join(f"{a:.0f} d: chi2 {b:.1f} K3 {c_:+.1f}"
                                                               for a, b, c_, _ in scan[::2]))

# R417's inner orbit from the same velocities with DR4's outer orbit in: e cos w and e sin w, with errors from 300
# noise realisations (each velocity redrawn from its jittered error about the best model and refitted)
from dr4_epoch_rv_gamma import inner
o = orb['R417']; P, e3, w3 = float(o['period_d']), float(o['eccentricity']), np.radians(float(o['arg_periastron_deg']))
tp3 = 936.875 + float(o['t_periastron_gaia_d'])
t, v, s0 = load('R417'); s = np.hypot(s0, JIT['R417']); Pin = PECL['R417']; n = len(t)
B = np.column_stack([np.ones(n), shape(t, P, e3, tp3, w3)])
c0, p0 = fit(t, v, s, Pin, np.ones((n, 1)))
c, p = fit(t, v, s, Pin, B, start=p0)
X = B / s[:, None]; model = inner(p, t, Pin) + B @ np.linalg.lstsq(X, (v - inner(p, t, Pin)) / s, rcond=None)[0]
rng = np.random.default_rng(417); ec, es = [], []
for _ in range(300):
    vv = model + rng.normal(0, s)
    _, q = fit(t, vv, s, Pin, B, start=p)
    ee = min(q[1] ** 2 + q[2] ** 2, 0.9); ww = np.arctan2(q[1], q[2])
    if q[0] < 0: ww += np.pi
    ec.append(ee * np.cos(ww)); es.append(ee * np.sin(ww))
e_ = p[1] ** 2 + p[2] ** 2; w_ = np.arctan2(p[1], p[2]) + (np.pi if p[0] < 0 else 0)
print(f"R417 inner orbit (13.034 d) with DR4's outer orbit in: K {abs(p[0]):.2f} km/s, e {e_:.3f}, w {np.degrees(w_) % 360:.1f} deg; "
      f"e cos w {e_ * np.cos(w_):+.3f} +- {np.std(ec):.3f}, e sin w {e_ * np.sin(w_):+.3f} +- {np.std(es):.3f} "
      f"(2014.6-2019.9; Gaia DR3 SB1: e 0.153, w 92 deg, e sin w 0.153; eclipse model: e sin w 0.094)")
