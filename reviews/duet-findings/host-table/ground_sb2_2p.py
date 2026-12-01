"""P or 2P for the ground-survey SB2 hosts whose dips repeat with no secondary (R1827, R1828, R1832) and for R1831
(events every 4.633 d), by the circular-twin duration test of twin_duration_2p.py, on ground-sb2-summary.csv
(fitted T14 and depth from ground_sb2_events.py; TIC Teff, radius and logg from the light-curve headers).
At twice the event spacing, equal dips mean a circular orbit of two equal stars, whose shortest eclipse follows from
the depth, the period, the star size (the smaller of the TIC radius / sqrt 2 and the main-sequence radius at the TIC
Teff) and the mass (twice the TIC mass from logg and radius; twice the main-sequence mass at the Teff where logg is
missing). Same model and limb darkening as twin_duration_2p.py. Calibration there: circular near-twins at P 0.86-1.99,
parity-confirmed 2P rows 0.92-1.62, eccentric single-eclipsers at P 0.46-0.59.
Run from the repository root after ground_sb2_events.py:  python3 reviews/duet-findings/host-table/ground_sb2_2p.py
"""
import numpy as np, pandas as pd

G, Msun, Rsun = 6.674e-11, 1.989e30, 6.957e8
u1, u2 = 0.5, 0.2
x = np.linspace(-1, 1, 601); X, Y = np.meshgrid(x, x); r2 = X**2 + Y**2
mu = np.sqrt(np.clip(1 - r2, 0, 1)); I = (1 - u1 * (1 - mu) - u2 * (1 - mu)**2) * (r2 <= 1); I /= I.sum()
ss = np.linspace(0, 2, 201); ff = np.array([I[((X - s)**2 + Y**2) <= 1].sum() for s in ss])
MS = np.array([(0.39, 3410), (0.45, 3560), (0.50, 3680), (0.58, 3850), (0.63, 4050), (0.70, 4440), (0.76, 4830),
               (0.86, 5270), (0.90, 5490), (0.92, 5660), (1.00, 5770), (1.10, 5920), (1.18, 6100), (1.40, 6510),
               (1.50, 6810), (1.70, 7220), (1.80, 8180), (2.20, 9700), (3.0, 12000)])   # as twin_duration_2p.py

S = pd.read_csv('reviews/duet-findings/host-table/ground-sb2-summary.csv').set_index('review_id')
for rid in ('R1827', 'R1828', 'R1832', 'R1831'):
    r = S.loc[rid]
    Pev = r.event_period_d                                   # the spacing of the fitted events (4.633 d for R1831)
    Rms = np.interp(r.teff, MS[:, 1], MS[:, 0]); mass = r.mass if np.isfinite(r.mass) and 0.2 < r.mass < 5 else Rms
    rad = r.rad if np.isfinite(r.rad) else Rms * np.sqrt(2)
    out = []
    for fac, lab in ((2, '2P (circular twins)'), (4, '4P') if rid == 'R1831' else (None, None)):
        if fac is None: continue
        s = np.interp(-2 * r.depth_ppt / 1e3, -ff, ss)
        R = min(rad / np.sqrt(2), Rms)
        v = (2 * np.pi * G * 2 * mass * Msun / (fac * Pev * 86400))**(1 / 3)
        model = 2 * R * Rsun * np.sqrt(4 - s**2) / v / 3600
        out.append(f'{lab} at {fac*Pev:.3f} d: model T14 {model:.2f} h, ratio {r.T14_h/model:.2f}')
    print(f'{rid}: event spacing {Pev:.4f} d, depth {r.depth_ppt:.1f} ppt, T14 {r.T14_h:.2f} h; TIC Teff {r.teff:.0f} K, R {rad:.2f} Rsun, M {mass:.2f} Msun '
          f'(impact limit {np.interp(-2*r.depth_ppt/1e3, -ff, ss):.2f}); ' + '; '.join(out))
    print(f'   alternate events: depth {r.depth_even_ppt:.1f} vs {r.depth_odd_ppt:.1f} +- {r.depth_alt_err_ppt:.1f} ppt, T14 {r.T14_even_h:.2f} vs {r.T14_odd_h:.2f} +- {r.T14_alt_err_h:.2f} h; '
          f'secondary at the spacing: deepest {r.sec_best_ppt:.2f} ppt at phase {r.sec_best_phase:.3f} (S/N {r.sec_best_snr}), at 0.5 {r.sec_05_ppt:.2f} +- {r.sec_05_err_ppt:.2f} ppt')
