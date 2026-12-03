"""R1571 (Gaia DR3 1631633890791016064): what Gaia DR3's astrometric excess noise says about the tertiary's light.
The three-body fit (timing/r1571-nbody-output.txt) gives m3/M123 = 0.29 (0.26-0.35), P_out 474.1 d, e_out 0.55 and
an orbit seen within about 10-30 deg of edge-on. Gaia DR3 (reviews/2026-12-01-opus-dr3-rv-census/dr3-rv-all.csv):
parallax 2.911 mas, G 9.73, BP-RP 0.90, RUWE 2.78, astrometric excess noise 0.338 mas (significance 132),
non_single_star 0. The photocentre moves on the outer orbit with semi-major axis a_out |m3/M123 - beta3|, beta3 being
the tertiary's share of the G light. Over DR3's 34 months (2014.6-2017.4) a five-parameter fit leaves most of a
474-d orbit; its rms per axis is set against the excess noise, for orbital orientations on a grid (omega, node,
inclination 60-90 deg) and pair masses of 1.2-3.0 Msun.
Needs numpy. Run from the repository root; prints what is kept in timing/r1571-photocentre-output.txt."""
import numpy as np
PLX, AEN = 2.911, 0.338; P = 474.1 / 365.25; E2 = 0.55; T = np.linspace(0, 34 / 12, 400); A = np.vstack([np.ones_like(T), T]).T


def kepler_xy(t, w, inc, Om, M0):
    M = 2 * np.pi * t / P + M0; E = M.copy()
    for _ in range(50): E = E - (E - E2 * np.sin(E) - M) / (1 - E2 * np.cos(E))
    X = np.cos(E) - E2; Y = np.sqrt(1 - E2**2) * np.sin(E)
    cw, sw, cO, sO, ci = np.cos(w), np.sin(w), np.cos(Om), np.sin(Om), np.cos(inc)
    x = (cw * cO - sw * sO * ci) * X + (-sw * cO - cw * sO * ci) * Y
    y = (cw * sO + sw * cO * ci) * X + (-sw * sO + cw * cO * ci) * Y
    return x, y


def resid_rms(a):
    out = []
    for w in np.linspace(0, 2 * np.pi, 6, endpoint=False):
        for M0 in np.linspace(0, 2 * np.pi, 6, endpoint=False):
            for inc in np.radians([60, 75, 90]):
                x, y = kepler_xy(T, w, inc, 0.3, M0); x *= a; y *= a
                rx = x - A @ np.linalg.lstsq(A, x, rcond=None)[0]; ry = y - A @ np.linalg.lstsq(A, y, rcond=None)[0]
                out.append(np.sqrt(np.mean(rx**2 + ry**2) / 2))
    return np.array(out)


unit = resid_rms(1.0)
print(f"residual rms per axis for a photocentre orbit of 1 mas: {unit.min():.2f}-{unit.max():.2f} (median {np.median(unit):.2f})")
amax, amin = AEN / unit.min(), AEN / unit.max()
print(f"an excess noise of {AEN} mas, if it is all this orbit, means a photocentre semi-major axis of {amin:.2f}-{amax:.2f} mas "
      f"({amin / PLX:.3f}-{amax / PLX:.3f} au)")
print(f"M_G = {9.7346 + 5 * np.log10(PLX / 100):.2f} (no extinction)")
for M12 in (1.2, 2.0, 2.4, 3.0):
    for q in (0.26, 0.29, 0.35):
        Mt = M12 / (1 - q); aout = (Mt * P**2)**(1 / 3); dark = aout * q * PLX
        lo, hi = q - amax / PLX / aout, q - amin / PLX / aout
        lo2, hi2 = q + amin / PLX / aout, q + amax / PLX / aout
        print(f"  pair {M12:.1f} Msun, m3/M123 {q:.2f}: a_out {aout:.2f} au, dark-tertiary photocentre {dark:.2f} mas "
              f"({dark * np.median(unit):.2f} mas rms); beta3 {max(lo, 0):.2f}-{max(hi, 0):.2f} (or {lo2:.2f}-{min(hi2, 1):.2f} with the photocentre on the tertiary's side)")
