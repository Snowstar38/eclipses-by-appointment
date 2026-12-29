"""Conjunction times of R8508's Gaia DR4 astrometric orbit, both orientations.
    python conj_r8508.py
DR4 t_periastron counts from J2017.5 (BTJD 936.875). For an astrometric orbit the photocentre
is at conjunction when the true anomaly satisfies nu + omega = 90 or 270 deg; which of the two
puts the pair in front of the giant is not known from astrometry alone, so both are listed, with
the timing error from t_periastron_error, period_error x cycles, and omega_error through dt/domega.
"""
import numpy as np
P, Pe = 307.9474, 1.4768
e, ee = 0.4248, 0.0928
w, we = 163.9959, 17.599
tp, tpe = 936.875 - 32.7516, 13.7682
def t_of_nu(nu_deg, e=e, w=w, tp=tp, P=P):
    nu = np.radians(nu_deg)
    E = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(nu / 2), np.sqrt(1 + e) * np.cos(nu / 2))
    M = E - e * np.sin(E)
    return tp + P * (M / (2 * np.pi) % 1)
print("Gaia DR4 Orbital: P %.2f +- %.2f d, e %.3f +- %.3f, omega %.1f +- %.1f deg, T_peri BTJD %.1f +- %.1f" % (P, Pe, e, ee, w, we, tp, tpe))
for label, k in (("nu + omega = 90", 90), ("nu + omega = 270", 270)):
    t0 = t_of_nu(k - w)
    dtdw = (t_of_nu(k - w - 1) - t_of_nu(k - w + 1)) / 2  # d per deg of omega, finite difference
    dtde = (t_of_nu(k - w, e=min(e + 0.01, 0.99)) - t_of_nu(k - w, e=e - 0.01)) / 0.02
    print(f"\n{label}: first conjunction after J2017.5 at BTJD {t0:.1f}; dt/domega {dtdw:.2f} d/deg, dt/de {dtde:.0f} d per unit e")
    for n in range(0, 10):
        t = t0 + n * P
        sig = np.hypot(np.hypot(tpe, n * Pe), np.hypot(dtdw * we, dtde * ee))
        yr = 2000 + (t + 2457000 - 2451544.5) / 365.25
        print(f"   n={n}: BTJD {t:.1f} +- {sig:.1f}  ({yr:.3f})" + ("   <- Duet's 1562.41 + 308.05 n lands at %.1f" % (1562.41 + 308.05 * (n - 1)) if n in (1, 9) else ""))
