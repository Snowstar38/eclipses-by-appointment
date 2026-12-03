"""R1188 (TIC 49710853): would Gaia DR3 have seen the photocentre of a dark tertiary on its light-travel orbit?
The circular light-travel orbits allowed by the eclipse times (timing/band10-ltt-output.txt: P_out 2,126-2,241 d,
semi-amplitude 17.1-18.8 min) give a12 sin i = A / 8.317 min per au; a dark tertiary moves the photocentre by
a12 x parallax (parallax 1.4466 mas, reviews/2026-12-01-opus-dr3-rv-census/dr3-rv-all.csv). Over DR3's 34-month span
a 5-parameter (position and proper motion) fit leaves the orbit's curvature; the residual is printed for every orbital
phase and for i = 90 and 60 deg (smaller i makes a12 larger), to set against DR3's astrometric excess noise
(0.128 mas) and RUWE (0.97).
Needs numpy. Run from the repository root; prints what is kept in timing/r1188-photocentre-output.txt."""
import numpy as np
PLX = 1.4466; T = np.linspace(0, 34 / 12, 300); A = np.vstack([np.ones_like(T), T]).T
for P, amp in ((2126, 17.1), (2176, 18.0), (2241, 18.8)):
    for inc in (90, 60):
        a = amp / 8.3167 / np.sin(np.radians(inc)) * PLX; r = []
        for ph in np.linspace(0, 2 * np.pi, 36, endpoint=False):
            u = 2 * np.pi * T / (P / 365.25) + ph
            x = a * np.cos(u); y = a * np.sin(u) * np.cos(np.radians(inc))
            rx = x - A @ np.linalg.lstsq(A, x, rcond=None)[0]; ry = y - A @ np.linalg.lstsq(A, y, rcond=None)[0]
            r.append(np.sqrt(np.mean(rx**2 + ry**2) / 2))
        r = np.array(r)
        print(f"P_out {P} d, A {amp} min, i {inc}: dark-tertiary photocentre orbit {a:.2f} mas; residual about a 5-parameter fit "
              f"over 34 months {r.min():.2f}-{r.max():.2f} mas (median {np.median(r):.2f})")
print("Gaia DR3: astrometric excess noise 0.128 mas, RUWE 0.97")
