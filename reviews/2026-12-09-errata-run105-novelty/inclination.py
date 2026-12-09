r"""Can TIC 388931770 eclipse at all, on the orbit Gaia measures?

    python inclination.py

Run 105 has one unexplained dip at this star and no period. Gaia DR4 fits it an
astrometric-plus-spectroscopic orbit, which unlike an SB1 carries an
inclination -- and an inclination is the one number that can rule an eclipse
out without any more photometry. The test is whether cos i is smaller than
(R1 + R2) / a, with a from Kepler's third law and R1 from the parallax, the
colour and the G magnitude.

The companion is unseen, so its radius is a nuisance parameter; the script
scans total mass rather than assuming one, and reports the inclination an
eclipse would need across that range. The same calculation is run for TIC
412108761, whose DR4 orbit is also AstroSpectroSB1 and where the answer comes
out the other way.
"""
import math

RSUN_AU = 1 / 215.032
YR = 365.25

# gaiadr4.nss_two_body_orbit, solution_type AstroSpectroSB1
SYS = [
    dict(name="TIC 388931770", P=49.48312711371569, incl=61.35560395128703, incl_err=5.879603,
         flags="576460752303423488", sig=16.7975, g=10.234586, bprp=1.109927,
         plx_mas=1.0525287203057723, teff=5200.0, bc_g=-0.25, ag=0.05, r2=1.3),
    dict(name="TIC 412108761", P=59.70290617624075, incl=86.14960624032005, incl_err=6.943538,
         flags="0", sig=9.311779, g=11.442647, bprp=1.509595,
         plx_mas=0.8757026984766203, teff=4700.0, bc_g=-0.45, ag=0.20, r2=1.3),
]

for s in SYS:
    print("=" * 74)
    print("%s   DR4 AstroSpectroSB1: P %.5f d, i = %.1f +- %.1f deg, significance %.1f, flags %s"
          % (s["name"], s["P"], s["incl"], s["incl_err"], s["sig"], s["flags"]))
    d_pc = 1000.0 / s["plx_mas"]
    mg = s["g"] - 5 * math.log10(d_pc / 10.0) - s["ag"]
    mbol = mg + s["bc_g"]
    lum = 10 ** ((4.74 - mbol) / 2.5)
    r1 = math.sqrt(lum) / (s["teff"] / 5772.0) ** 2
    print("  parallax %.4f mas -> %.0f pc; M_G = %.2f (A_G %.2f assumed), BC_G %.2f"
          % (s["plx_mas"], d_pc, mg, s["ag"], s["bc_g"]))
    print("  L = %.0f Lsun at Teff %.0f K -> R1 = %.1f Rsun" % (lum, s["teff"], r1))
    print("  %-8s %-9s %-9s %-9s %s" % ("M_tot", "a (Rsun)", "(R1+R2)/a", "i_min (deg)", "distance from DR4's i"))
    for mtot in (1.5, 2.0, 2.5, 3.0, 4.0):
        a_au = (mtot * (s["P"] / YR) ** 2) ** (1 / 3)
        a_rs = a_au / RSUN_AU
        frac = (r1 + s["r2"]) / a_rs
        imin = math.degrees(math.acos(min(1.0, frac)))
        print("  %-8.1f %-9.1f %-9.3f %-9.1f %+.1f sigma"
              % (mtot, a_rs, frac, imin, (imin - s["incl"]) / s["incl_err"]))
    print("  R1 is the soft number here: it scales as sqrt(L), so a 0.2 mag error in"
          " A_G moves i_min by about half a degree")
