"""TIC 290964686 masses with Gaia DR3's published amplitude errors (K1 54.60 +- 0.84, K2 55.21 +- 1.02 km/s,
P 22.2491 +- 0.0078 d, e 0.014 +- 0.018) and the eclipse inclination 71.6 deg (refit range 71.5-72.0, taken as +-0.3);
Monte Carlo, amplitudes independent (DR3's correlation vector not used). Same formulae as Duet's tic290964686_roche.py.
Also f(M) for TIC 289060227 from its DR4 epoch-RV K at the eclipse period."""
import numpy as np
rng = np.random.default_rng(0); N = 200000
K1 = rng.normal(54.6017, 0.8375, N); K2 = rng.normal(55.2113, 1.0235, N); P = rng.normal(22.249128, 0.0077655, N)
e = np.abs(rng.normal(0.013864, 0.017967, N)); inc = rng.normal(71.61, 0.3, N)
s3 = np.sin(np.radians(inc))**3; f = 1.0361e-7*(1 - e**2)**1.5*(K1 + K2)**2*P
M1, M2 = f*K2/s3, f*K1/s3; q = K1/K2
a = (K1 + K2)*P*86400*np.sqrt(1 - e**2)/(2*np.pi)/np.sin(np.radians(inc))/6.957e5
R1, R2 = 0.3147*a, 0.3080*a
for n, x in [('M1', M1), ('M2', M2), ('q = K1/K2', q), ('a (Rsun)', a), ('R1 (Rsun)', R1), ('R2 (Rsun)', R2)]:
    lo, md, hi = np.percentile(x, [16, 50, 84]); print(f'TIC 290964686 {n}: {md:.3f} +{hi-md:.3f} -{md-lo:.3f}')
K, eK, Pb = 26.36, 1.45, 2.423161
print(f'TIC 289060227 f(M) = {1.0361e-7*K**3*Pb:.4f} +- {3*eK/K*1.0361e-7*K**3*Pb:.4f} Msun (K {K} +- {eK} km/s, circular, P {Pb} d)')
