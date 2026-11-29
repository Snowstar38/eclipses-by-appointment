"""Poisson and binomial numbers behind the Discussion's null planet search paragraph."""
from math import exp, log, sqrt
from statistics import NormalDist
N = NormalDist()
for mu in (1.2, 3.0, 4.2, 5.0):
    p0 = exp(-mu)
    print(f'expected {mu:.1f}: P(none) = {p0:.3f}, one-sided {N.inv_cdf(1 - p0):.2f} sigma')
for z in (2.5,):
    print(f'{z} sigma one-sided needs expected {-log(1 - N.cdf(z)):.1f}')
print(f'none of 41 survive: exact 95% upper bound {1 - 0.05 ** (1 / 41):.4f}; rule of three {3 / 41:.4f}')
