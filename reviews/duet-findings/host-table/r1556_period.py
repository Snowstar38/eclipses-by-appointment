"""R1556 (TIC 307281428, 1.954 d, 10-13 ppt V-shaped eclipses, no secondary): P with a low-mass companion, or twins at
2P? Gaia DR3's epoch-velocity summary tells them apart.

Inputs: the DR3 gaia_source RV columns of the catalogue rows (reviews/2026-12-01-opus-dr3-rv-census/dr3-rv-all.csv:
rv_amplitude_robust is max - min of the epoch velocities after outlier rejection, over rv_nb_transits transits);
Earthshine's fit (host-table/earthshine-pop-results-855.csv: depth 12.6 ppt, T14 2.45 h, T23/T14 0.21) and the TIC
star (Teff 6793 K, R 1.61 Rsun). Primary mass from the Pecaut & Mamajek main-sequence table at the TIC Teff.
At P: a companion of mass M2 on a circular 1.954-d orbit moves the F star by K1 = v_rel M2 / (M1 + M2); the eclipse
needs R2 >= 0.16 Rsun (sqrt(depth) R1), so M2 >= 0.15 Msun on the low-mass main sequence.
At 2P (3.908 d): two equal stars of the TIC Teff, each K = v_rel / 2. With one template on a double-lined spectrum
Gaia's velocity follows one star's line where the lines are apart by more than about 40 km/s (RVS resolution plus
synchronous rotation) and the blend's centre where they are closer.
Each case is simulated with 20 transits at random orbital phases and 5 km/s per-epoch noise (2,000 draws), and the
max - min of the 20 velocities is compared with DR3's.
Run from the repository root: python3 reviews/duet-findings/host-table/r1556_period.py (writes r1556-period-output.txt)."""
import numpy as np, pandas as pd
HERE = 'reviews/duet-findings/host-table/'
OUT = []
def P_(s): print(s); OUT.append(s)
G, Msun, Rsun = 6.674e-11, 1.989e30, 6.957e8
r = pd.read_csv('reviews/2026-12-01-opus-dr3-rv-census/dr3-rv-all.csv', dtype={'source_id': str}).set_index('review_id').loc['R1556']
e = pd.read_csv(HERE + 'earthshine-pop-results-855.csv').drop_duplicates('review_id').set_index('review_id').loc['R1556']
P_(f"R1556 Gaia DR3 {r.source_id}: G {r.phot_g_mean_mag:.2f}, G_RVS {r.grvs_mag:.2f}, RUWE {r.ruwe:.1f}, astrometric excess noise "
   f"{r.astrometric_excess_noise:.2f} mas (significance {r.astrometric_excess_noise_sig:.0f}); RV {r.radial_velocity:.1f} +- {r.radial_velocity_error:.1f} km/s "
   f"over {int(r.rv_nb_transits)} transits ({r.rv_time_duration:.0f} d), amplitude (max - min) {r.rv_amplitude_robust:.1f} km/s, "
   f"chi2 p-value {r.rv_chisq_pvalue:.1g}, renormalised gof {r.rv_renormalised_gof:.1f}, vbroad {r.vbroad:.0f} +- {r.vbroad_error:.0f} km/s, "
   f"template {r.rv_template_teff:.0f} K")
P_(f"eclipse: P {e.P_d} d, depth {e.depth_fit_ppt} ppt, T14 {e.T14_fit_h} h, T23/T14 {e.T23_over_T14}; TIC Teff {e.teff:.0f} K, R {e.rad:.2f} Rsun")
MS = np.array([(0.39, 3410, 0.40), (0.50, 3680, 0.47), (0.58, 3850, 0.57), (0.70, 4440, 0.69), (0.86, 5270, 0.88),
               (1.00, 5770, 1.00), (1.18, 6100, 1.15), (1.40, 6510, 1.32), (1.50, 6810, 1.46), (1.70, 7220, 1.61)])
M1 = float(np.interp(e.teff, MS[:, 1], MS[:, 2]))
rng = np.random.default_rng(3); N = int(r.rv_nb_transits); sig = 5.0; nd = 2000
def vrel(Mtot, Pd): return (2*np.pi*G*Mtot*Msun/(Pd*86400))**(1/3)/1e3
P_(f"\nprimary mass from the main-sequence table at {e.teff:.0f} K: {M1:.2f} Msun; minimum companion radius sqrt(depth) R1 = "
   f"{np.sqrt(e.depth_fit_ppt/1e3)*e.rad:.2f} Rsun")
P_(f"simulated max - min of {N} velocities (5 km/s noise), median and 5-95% range, against DR3's {r.rv_amplitude_robust:.1f} km/s:")
for M2 in (0.15, 0.2, 0.25, 0.3, 0.4, 0.6):
    K1 = vrel(M1 + M2, e.P_d)*M2/(M1 + M2)
    v = K1*np.sin(2*np.pi*rng.uniform(size=(nd, N))) + sig*rng.standard_normal((nd, N)); a = v.max(1) - v.min(1)
    P_(f"  at P, companion {M2:.2f} Msun: K1 {K1:5.1f} km/s, max - min {np.median(a):5.1f} ({np.percentile(a, 5):.0f}-{np.percentile(a, 95):.0f})")
K = vrel(2*M1, 2*e.P_d)/2
for sep_min in (30, 40, 60):
    ph = rng.uniform(size=(nd, N)); s = np.sin(2*np.pi*ph); sep = 2*K*np.abs(s)
    pick = np.where(rng.uniform(size=(nd, N)) < 0.5, 1, -1)
    v = np.where(sep > sep_min, pick*K*s, 0.0) + sig*rng.standard_normal((nd, N)); a = v.max(1) - v.min(1)
    P_(f"  twins at 2P ({M1:.2f} + {M1:.2f} Msun, K {K:.0f} km/s each), lines resolved beyond {sep_min} km/s: "
       f"max - min {np.median(a):5.1f} ({np.percentile(a, 5):.0f}-{np.percentile(a, 95):.0f})")
ph = rng.uniform(size=(nd, N)); s = np.sin(2*np.pi*ph); v = 0.35*K*s*np.where(rng.uniform(size=(nd, N)) < 0.5, 1, -1) + sig*rng.standard_normal((nd, N))
a = v.max(1) - v.min(1)
P_(f"  twins at 2P read as a blend pulled to 0.35 of K at every epoch (an extreme case): max - min {np.median(a):5.1f} ({np.percentile(a, 5):.0f}-{np.percentile(a, 95):.0f})")
M2s = np.linspace(0.1, 1.0, 901); Ks = np.array([vrel(M1 + m, e.P_d)*m/(M1 + m) for m in M2s])
P_(f"\nat P, DR3's amplitude as 2 x 0.95 K1 gives K1 {r.rv_amplitude_robust/1.9:.1f} km/s and M2 {np.interp(r.rv_amplitude_robust/1.9, Ks, M2s):.2f} Msun")
open(HERE + 'r1556-period-output.txt', 'w').write('\n'.join(OUT) + '\n')
