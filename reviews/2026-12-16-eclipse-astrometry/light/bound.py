"""Direct G-band foreground-light bounds for TIC 240075581. Offline."""
from pathlib import Path
import numpy as np
import pandas as pd

source = Path(__file__).resolve().parents[1] / "r1842"
table = pd.read_csv(source / "gaia_colours240.csv").sort_values("g_btjd")
assert len(table) == 69 and table.source_id.eq(938413829775139968).all()
t = table.g_btjd.to_numpy()
g = table.g_flux.to_numpy()
sigma = table.g_flux_error.to_numpy() / np.median(g)
g = g / np.median(g)
phi = table.g_phase.to_numpy()
group = np.cumsum(np.r_[False, np.diff(t) > 1])


def samples(phase):
    # Select by clock only. Return distances from the closer conjunction.
    dist = abs((phase + .25) % .5 - .25)
    centers = [abs((phase - k + .5) % 1 - .5).argmin() for k in (0, .5)]
    return dist, centers


def measure(y, phase=phi, use=None, m=1.):
    """Last axis holds all epochs. use changes only averages and baseline."""
    dist, (i, j) = samples(phase)
    if use is None:
        use = np.ones_like(g, dtype=bool)
    q = y[..., use & (dist > .15)].mean(axis=-1)
    h = 1 / np.mean(1 / y[..., use], axis=-1)
    a, b = y[..., i], y[..., j]
    rmax = np.minimum(np.minimum(a, b), (a + b - m*q)/(2 - m))
    r = (1 - .042) * h
    return (1 - rmax/q, 1 - rmax/h, (a+b-2*r)/(q-r), q+r-a-b)


def tide(y, cut, use=None):
    # Each unobscured star follows q_i - c_i*cos^2, with c_i >= 0.
    # Extrapolate combined unobscured light to the fainter orientation.
    mask = dist > cut
    if use is not None:
        mask &= use
    x = np.cos(2*np.pi*phi[mask])**2
    design = np.column_stack([np.ones_like(x), -x])
    q, c = (y[..., mask] @ np.linalg.pinv(design).T).T
    h = 1/np.mean(1/y, axis=-1)
    return c, 1 - (y[..., i] + y[..., j] - q + np.maximum(0, c))/h


dist, (i, j) = samples(phi)
quad = dist > .15
print("Q, H, scatter, Nquad", g[quad].mean(), 1/np.mean(1/g),
      g[quad].std(ddof=1), quad.sum())
for k in (i, j):
    peer, = np.flatnonzero(quad & (group == group[k]))
    print("BTJD, phase offset, G, nearby G, separation (min), fractional drop",
          t[k], dist[k], g[k], g[peer], abs(t[k]-t[peer])*1440, 1-g[k]/g[peer])

# Sensitivity to visit noise at fixed phases. Add the full bright-visit
# scatter in quadrature, including its measurement noise, as a stress test.
rng = np.random.default_rng(42581)
scatter = g[quad].std(ddof=1)
noise = rng.normal(size=(30000, len(g))) * sigma
trial = g + noise + rng.normal(size=noise.shape)*scatter
coherent = g + noise + rng.normal(size=(len(trial), group.max()+1))[:, group]*scatter


def interval(values):
    return np.round(np.percentile(100*values, [2.5, 97.5]), 3)


print("m | bright % | mean % | noise range % | grouped range %")
for m in (1, .9, .8, .7, .6, .5, 0):
    bright, mean, threshold, required = measure(g, m=m)
    print(m, round(100*bright, 3), round(100*mean, 3),
          interval(measure(trial, m=m)[1]), interval(measure(coherent, m=m)[1]))
print("m threshold %, required deficit % of median G",
      threshold*100, interval(measure(trial)[2]),
      required*100, interval(measure(trial)[3]))
print("cut, N, C %, noise range %, mean floor %, noise range %, grouped range %")
for cut in (.10, .11, .12, .13, .14, .15):
    c, bound = tide(g, cut)
    cc, bb = tide(trial, cut)
    print(cut, sum(dist>cut), round(100*c, 3), interval(cc),
          round(100*bound, 3), interval(bb), interval(tide(coherent, cut)[1]))
print("dropping one time group from the .12 baseline only, mean floor % range")
bounds = [100*tide(g, .12, group != k)[1] for k in np.unique(group)]
print(min(bounds), max(bounds))
big = group != np.bincount(group).argmax()
print("omitting densest group from averages, N omitted, mean floor %")
print(sum(~big), measure(g, use=big)[1]*100)
print("common phase perturbation up to .01 cycle, mean floor % range")
bounds = [100*measure(g, phase=phi+s)[1] for s in np.linspace(-.01, .01, 201)]
print(min(bounds), max(bounds))
