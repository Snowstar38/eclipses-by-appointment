"""Two-sphere eclipse model used for TIC 1340608 (imported by events.py, geometry.py, predict.py).
blocked(d, k, u1, u2): fraction of the light of a quadratically limb-darkened unit disc hidden by an opaque disc of
radius k whose centre is d away (both in units of the eclipsed star's radius); exact annulus integration
(400 Gauss-Legendre nodes in the limb angle), valid from first contact through totality.
flux(t, tc, b, r1, k, ...): relative flux of the pair around one conjunction on a Keplerian orbit, b = impact parameter
in units of the eclipsed star's radius, speed and separation at conjunction from e sin w (rho = (1 - e^2)/(1 +- e sin w)).
Run from the repository root (import only)."""
import numpy as np
_x, _w = np.polynomial.legendre.leggauss(400)
_TH = (np.pi/4)*(_x + 1); _WT = (np.pi/4)*_w          # theta in 0..pi/2, r = sin(theta), mu = cos(theta)
_R = np.sin(_TH); _MU = np.cos(_TH)
P = 7.830410


def blocked(d, k, u1=0.30, u2=0.30):
    d = np.atleast_1d(np.abs(np.asarray(d, float)))[:, None]
    I = 1 - u1*(1 - _MU) - u2*(1 - _MU)**2
    wgt = I*_R*_MU*_WT                                  # I r dr
    r = _R[None, :]
    with np.errstate(invalid='ignore', divide='ignore'):
        c = (r*r + d*d - k*k)/(2*r*np.maximum(d, 1e-12))
    al = np.arccos(np.clip(c, -1, 1))                   # half-angle of the annulus inside the occulter
    al = np.where(r <= k - d, np.pi, al)
    al = np.where((r >= d + k) | (r <= d - k), 0.0, al)
    return (2*al*wgt[None, :]).sum(axis=1)/(2*np.pi*wgt.sum())


def flux(t, tc, b, r1, k, esinw=0.0, ecosw=0.0, u1=0.30, u2=0.30, L2=0.007, L3=0.0, secondary=False, period=P):
    """Primary: star 2 (radius k r1, light L2 relative to star 1) in front of star 1. Secondary: star 1 in front of
    star 2 (b still in units of R1; uniform small disc). L3 = third light relative to star 1."""
    e2 = esinw**2 + ecosw**2; s = -1 if secondary else 1
    speed = 2*np.pi/period*(1 + s*esinw)/np.sqrt(1 - e2)/r1      # R1 per day across the line of sight at conjunction
    x = (np.asarray(t) - tc)*speed
    d = np.sqrt(b*b + x*x)
    if not secondary: lost = blocked(d, k, u1, u2)
    else: lost = L2*blocked(d/k, 1/k, 0.0, 0.0)
    return 1 - lost/(1 + L2 + L3)


def depth(b, k, **kw):
    return float(1 - flux(np.array([0.0]), 0.0, b, 0.065, k, **kw)[0])


def t14_hours(b, r1, k, esinw=0.0, ecosw=0.0, secondary=False, period=P):
    s = -1 if secondary else 1; e2 = esinw**2 + ecosw**2
    speed = 2*np.pi/period*(1 + s*esinw)/np.sqrt(1 - e2)/r1
    return 0.0 if b >= 1 + k else 2*np.sqrt((1 + k)**2 - b*b)/speed*24
