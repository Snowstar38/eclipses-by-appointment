"""Eclipse times of a hierarchical triple from a REBOUND integration: shared by r417_dr4.py, a82_dr4.py, r220_dr4.py.

Sky frame: x, y on the sky, z along the line of sight. Gaia's astrometric (Orbital) solutions give Omega in 0-180 deg
and cannot tell the z direction (Omega + 180, omega + 180 move the photocentre identically on the sky), so every caller
runs both signs (zsign). The pair starts on its own orbit with the given sky elements; the tertiary goes on the DR4
orbit with omega + 180 (the pair moves with the photocentre), its mean anomaly at t0 from DR4's t_periastron, which
counts from J2017.5 = BTJD 936.875. An eclipse is a minimum of the pair's sky-projected separation (sampled 200 times
per inner orbit, refined with a parabola); its observed time adds the light travel of the pair's centre of mass.
"""
import numpy as np, rebound

D = np.radians
AU_DAY = 499.004784 / 86400.
J2017_5 = 936.875


def build(m1, m2, m3, Pin, ein, win, iin, Oin, Pout, eout, iout, Oout, wphot, tp, t0):
    s = rebound.Simulation(); s.G = 4 * np.pi**2
    s.add(m=m1); s.add(m=m2, P=Pin / 365.25, e=ein, inc=D(iin), Omega=D(Oin), omega=D(win), M=0.)
    s.add(m=m3, P=Pout / 365.25, e=eout, inc=D(iout), Omega=D(Oout), omega=D(wphot + 180),
          M=2 * np.pi * (t0 - (J2017_5 + tp)) / Pout)
    s.move_to_com(); s.integrator = 'whfast'; s.dt = Pin / 365.25 / 200
    return s


def eclipses(s, t0, tend, Pin, zsign=1, light_travel=True):
    """times (BTJD) and a label 1/2 for which star is behind"""
    dt = Pin / 365.25 / 200; N = int((tend - t0) / 365.25 / dt) + 1; p = s.particles
    rs = np.empty(N); tt = np.empty(N); zz = np.empty(N); zc = np.empty(N)
    for k in range(N):
        s.integrate(k * dt)
        dx = p[1].x - p[0].x; dy = p[1].y - p[0].y
        rs[k] = dx * dx + dy * dy; tt[k] = s.t; zz[k] = p[1].z - p[0].z
        zc[k] = (p[0].m * p[0].z + p[1].m * p[1].z) / (p[0].m + p[1].m)
    i = np.where((rs[1:-1] < rs[:-2]) & (rs[1:-1] < rs[2:]))[0] + 1
    a, b, c = rs[i - 1], rs[i], rs[i + 1]; off = 0.5 * (a - c) / (a - 2 * b + c)
    T = t0 + (tt[i] + off * dt) * 365.25 + (zsign * zc[i] * AU_DAY if light_travel else 0.)
    return T, np.where(zz[i] * zsign > 0, 1, 2)


def label(T, K, Pin, gap):
    """which label belongs to the eclipse followed by the other one after `gap` of a cycle"""
    t1 = T[K == 1]; t2 = T[K == 2]
    g = np.median([(t2[t2 > x][0] - x) / Pin for x in t1[:-2] if (t2 > x).any()])
    return 1 if abs(g - gap) < abs(g - (1 - gap)) else 2


def mutual(i1, O1, i2, O2):
    v = lambda i, O: np.array([np.sin(D(i)) * np.sin(D(O)), -np.sin(D(i)) * np.cos(D(O)), np.cos(D(i))])
    return np.degrees(np.arccos(np.clip(v(i1, O1) @ v(i2, O2), -1, 1)))


def kepler_shape(t, P, tp, e, w):
    """light-travel shape of DR4's orbit, unit a sin i / c, positive = the pair moves with the photocentre"""
    M = np.mod(2 * np.pi * (t - (J2017_5 + tp)) / P, 2 * np.pi); E = M.copy()
    for _ in range(50): E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    nu = 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))
    return (1 - e**2) / (1 + e * np.cos(nu)) * np.sin(nu + D(w))
