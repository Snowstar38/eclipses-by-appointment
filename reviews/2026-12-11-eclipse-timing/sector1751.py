"""Refit both R1842 eclipse families in the extracted TESS sector 1751 aperture."""
import numpy as np
from scipy.optimize import least_squares
from verify import read, delay

def profile(t, y, family, orbit):
    period = 0.3658632883570115
    phase = (t - (2500 + 0.185*period)) / period - 0.5*family
    cycles = np.rint(phase)
    x = (phase - cycles)*period*86400
    keep = (np.abs(x) < 0.16*period*86400) & (np.abs(y) < 0.12)
    x, t, y, cycles = (v[keep] for v in (x, t, y, cycles))
    _, idx = np.unique(cycles, return_inverse=True)
    def sums(v):
        return np.bincount(idx, v)[idx]
    n = sums(np.ones_like(x))
    xc = x - sums(x)/n
    def project(v):
        return v - sums(v)/n - xc*sums(v*xc)/np.maximum(sums(xc**2), 1)
    cadence = np.median(np.diff(t))*86400
    offsets = cadence*(np.arange(15)-7)/15
    def residual(b):
        center, depth, width, shape = b
        model = -depth*np.exp(-np.abs((x[:, None]-center+offsets)/width)**shape).mean(axis=1)
        return project(y-model)
    fit = least_squares(residual, [0,.055,980,2], bounds=([-500,.015,300,1.1],[500,.13,1800,4]),
                        loss="soft_l1", f_scale=.005)
    assert fit.success
    return fit.x[0], delay(orbit, t).mean()

if __name__ == "__main__":
    light = read("r1842-s1751")
    orbit = read("orbits").set_index("tic").loc[240075581]
    for row in read("midpoints").query("sector == 1751").itertuples():
        mid, expected = profile(light.btjd.to_numpy(), light.relative_flux_minus_one.to_numpy(), row.family, orbit)
        print(row.family, "observed", round(mid, 2), "Gaia prediction", round(row.gaia, 2))
        np.testing.assert_allclose([mid, expected], [row.mid, row.orbit], atol=.05)
