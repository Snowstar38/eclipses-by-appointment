"""Quadratic limb-darkened occultation of a star (radius 1) by a dark disc (radius k), numerically."""
import numpy as np
NR = 160
_r = (np.arange(NR) + 0.5) / NR
def intensity(r, u1, u2):
    mu = np.sqrt(1 - r**2)
    return 1 - u1 * (1 - mu) - u2 * (1 - mu)**2
def blocked_fraction(z, k, u1, u2):
    """z: array of centre separations (units of stellar radius). Returns fractional flux loss."""
    z = np.atleast_1d(z)[:, None]; r = _r[None, :]
    I = intensity(_r, u1, u2)[None, :]
    with np.errstate(invalid='ignore', divide='ignore'):
        c = (r**2 + z**2 - k**2) / (2 * r * np.maximum(z, 1e-12))
        frac = np.arccos(np.clip(c, -1, 1)) / np.pi
    frac = np.where(r + z <= k, 1.0, frac)           # annulus fully inside the disc
    frac = np.where(z >= r + k, 0.0, frac)
    frac = np.where((z <= 1e-12) & (r < k), 1.0, frac)
    num = (I * frac * 2 * r).sum(1) / NR
    den = (intensity(_r, u1, u2) * 2 * _r).sum() / NR
    return num / den
def lightcurve(t, tc, k, b, w, u1, u2, texp, nsub=None):
    """Flux at times t for a chord at impact b crossed at speed w (stellar radii per day), integrated over texp."""
    if nsub is None: nsub = 5 if texp.max() > 0.01 else (3 if texp.max() > 0.004 else 1)
    off = (np.arange(nsub) + 0.5) / nsub - 0.5
    tt = (t[:, None] + off[None, :] * texp[:, None]).ravel()
    z = np.sqrt(b**2 + ((tt - tc) * w)**2)
    f = 1 - blocked_fraction(z, k, u1, u2)
    return f.reshape(len(t), nsub).mean(1)
