"""R1732 (TIC 47056924): photodynamical fit of all eleven TESS eclipse light curves (sectors 8, 35, 62, 89 QLP; 99 cube).
Positions come from the three-body solution that adds sector 8's tertiary eclipse to the times (r1732_tertiary.py,
r1732-tertiary.json twin2; masses 1.1 + 1.1 held, m3 0.435 of the pair, P2 397.5 d), integrated with rebound IAS15 and light travel of the pair's centre of mass; the outer orbit is set at
mutual inclination j and azimuth psi to the pair's orbit (j = 0 coplanar), and the line of sight is tilted by delta from the
pair's plane at the epoch (cos i = sin delta). The flux is two quadratically limb-darkened spheres (u1 0.38, u2 0.24, both
stars; or LD=free for one shared linear term), the back star's light integrated over 240 annuli, exposure averaged (30-min
s8, 10-min s35, 200-s s62/89/99). Free: R1, R2 (Rsun), surface-brightness ratio J (star 2 / star 1), delta, a third light
per sector, and each eclipse's time shift (so the times do not drive the shape; the shifts are reported); each eclipse's
baseline (offset and slope) is solved linearly. Each eclipse is weighted by its own out-of-eclipse scatter.
The light curves are those of timing/r1732_events.py (same windows, line divided out), cached by --dump to r1732-events.npz.
Modes:  python3 r1732_photodyn.py --dump      read the light curves (network) and write r1732-events.npz beside this script
        python3 r1732_photodyn.py             coplanar fit, per-event widths and depths of the model against the data
        python3 r1732_photodyn.py --tilt      the same with the outer orbit at j 0.5-10 deg, 12 azimuths each (4 cores, ~25 min)
pip install rebound numpy scipy pandas."""
import os, sys, json, math, multiprocessing as mp
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
NPZ = os.path.join(HERE, 'r1732-events.npz')
RSUN = 1/215.032; C = 173.1446326846693; G = 2.959122082855911e-4; EP = 1500.0; M1 = M2 = 1.1
CAD = {8: 30/1440, 35: 10/1440, 62: 200/86400, 89: 200/86400, 99: 200/86400}
NSUB = {8: 15, 35: 5, 62: 3, 89: 3, 99: 3}
SECTORS = (8, 35, 62, 89, 99)
U1, U2 = 0.38, 0.24
NR = 240


def dump():
    import r1732_widths as W
    ev, _ = W.events(); out = {}
    for i, e in enumerate(ev): out[f'e{i}'] = np.c_[e['dt'] + e['tm'], e['y']]
    np.savez(NPZ, meta=np.array([(e['sector'], 0 if e['kind'] == 'pri' else 1) for e in ev]), **out)


def load():
    z = np.load(NPZ); meta = z['meta']; ev = []
    for i, (s, k) in enumerate(meta):
        a = z[f'e{i}']; t, y = a[:, 0], a[:, 1]
        sm = np.convolve(y, np.ones(5)/5, 'valid'); tm = t[np.argmin(sm) + 2]
        oot = np.abs(t - tm) > 0.2; sig = np.std(np.diff(y[oot]))/math.sqrt(2)
        ev.append(dict(sector=int(s), kind='pri' if k == 0 else 'sec', t=t, y=y, tm=tm, sig=sig))
    return ev


def best_p():
    """the three-body solution with sector 8's tertiary eclipse (r1732_tertiary.py: star 3 behind twin 2 at BTJD 1528.209)"""
    return json.load(open(os.path.join(HERE, 'r1732-tertiary.json')))['twin2']


def _rot(v, u, a):
    u = u/np.linalg.norm(u); return v*math.cos(a) + np.cross(u, v)*math.sin(a) + u*np.dot(u, v)*(1 - math.cos(a))


def build(p, j=0.0, psi=0.0):
    """edge-on pair (plane x-z, observer at +z), outer orbit first coplanar, then its position and velocity relative to
    the pair's centre rotated by j so that its normal tips from the pair's towards azimuth psi (psi 0: across the sky, x;
    90: along the line of sight). Rotating the state keeps the third star where the timing solution has it; re-entering
    tilted orbital elements instead moves it along its orbit (rebound measures longitudes the other way past 90 deg
    inclination, and from the new node), which changes the pair's mean period and shifts the eclipses by hours by 2025."""
    import rebound
    P1, a1, b1, l1, P2, a2, b2, l2, lm3 = p
    sim = rebound.Simulation(); sim.G = G; sim.integrator = 'ias15'
    sim.add(m=M1); sim.add(m=M2, P=P1, e=a1*a1 + b1*b1, omega=math.atan2(b1, a1), l=l1, inc=math.pi/2, Omega=0.0)
    sim.add(m=10**lm3, P=P2, e=a2*a2 + b2*b2, omega=math.atan2(b2, a2), l=l2, inc=math.pi/2, Omega=0.0)
    if j:
        q = sim.particles; m01 = q[0].m + q[1].m
        com = np.array([q[0].m*q[0].xyz[k] + q[1].m*q[1].xyz[k] for k in range(3)])/m01
        cov = np.array([q[0].m*q[0].vxyz[k] + q[1].m*q[1].vxyz[k] for k in range(3)])/m01
        n1 = np.array([0.0, -1.0, 0.0]); e1 = np.array([1.0, 0.0, 0.0]); e2 = np.cross(n1, e1)
        d = math.cos(math.radians(psi))*e1 + math.sin(math.radians(psi))*e2; ax = np.cross(n1, d)
        r = _rot(np.array(q[2].xyz) - com, ax, math.radians(j)); v = _rot(np.array(q[2].vxyz) - cov, ax, math.radians(j))
        q[2].xyz = list(com + r); q[2].vxyz = list(cov + v)
    sim.move_to_com(); sim.t = EP; return sim


def tracks(ev, j=0.0, psi=0.0, step=1/1440):
    """relative position of star 2 from star 1 (au) on a 1-min observer-time grid over each window (+-0.1 d margin)"""
    sim = build(best_p(), j, psi); out = []
    for e in sorted(range(len(ev)), key=lambda i: ev[i]['tm']):
        e_ = ev[e]; g = np.arange(e_['t'].min() - 0.1, e_['t'].max() + 0.1, step)
        sim.integrate(g[0], exact_finish_time=1); p = sim.particles
        zc = (M1*p[0].z + M2*p[1].z)/(M1 + M2); d = zc/C   # observer time = t - zc/C
        R = np.empty((len(g), 3))
        for k, tt in enumerate(g):
            sim.integrate(tt + d, exact_finish_time=1); p = sim.particles
            R[k] = (p[1].x - p[0].x, p[1].y - p[0].y, p[1].z - p[0].z)
        out.append((e, g, R))
    out.sort(); return [(g, R) for _, g, R in out]


def _ld(mu, u1, u2): return 1 - u1*(1 - mu) - u2*(1 - mu)**2


def flux(dsky, front2, R1, R2, J, u1=U1, u2=U2):
    """normalised flux of the pair: star 2 in front where front2, else star 1"""
    out = np.ones_like(dsky)
    xr = (np.arange(NR) + 0.5)/NR; dx = 1.0/NR; mu = np.sqrt(1 - xr*xr); I = _ld(mu, u1, u2)
    norm = np.sum(I*2*np.pi*xr*dx)
    L1 = R1*R1*norm; L2 = J*R2*R2*norm; L = L1 + L2
    for back, Rb, Rf, Jb in ((1, R1, R2, 1.0), (2, R2, R1, J)):
        m = (front2 if back == 1 else ~front2) & (dsky < Rb + Rf)
        if not m.any(): continue
        d = dsky[m][:, None]; r = xr[None, :]*Rb
        arg = (r*r + d*d - Rf*Rf)/(2*r*np.maximum(d, 1e-9))
        frac = np.arccos(np.clip(arg, -1, 1))/np.pi
        blk = Jb*Rb*Rb*np.sum(I[None, :]*2*np.pi*xr[None, :]*dx*frac, axis=1)
        out[m] = (L - blk)/L
    return out


class Model:
    def __init__(self, ev, trk, ld_free=False, stretch=False):
        self.ev, self.trk, self.ld, self.st = ev, trk, ld_free, stretch
        self.ref = set()   # eclipses whose width stays the solution's (one per kind, sector 62): the radii set the scale
        for kind in ('pri', 'sec'):
            self.ref.add(min(i for i, e in enumerate(ev) if e['sector'] == 62 and e['kind'] == kind))
        self.si = {s: k for k, s in enumerate(SECTORS)}

    def names(self):
        return ['R1', 'R2', 'J', 'delta'] + (['u1'] if self.ld else []) + [f'L3_s{s}' for s in SECTORS] + [f'dt{i}' for i in range(len(self.ev))] + ([f'k{i}' for i in range(len(self.ev))] if self.st else [])

    def curve(self, q, i, t=None):
        R1, R2, J, dl = q[:4]; k = 4
        u1 = q[k] if self.ld else U1; u2 = 0.0 if self.ld else U2; k += 1 if self.ld else 0
        L3 = q[k + self.si[self.ev[i]['sector']]]; sh = q[k + len(SECTORS) + i]/1440
        ks = q[k + len(SECTORS) + len(self.ev) + i] if self.st and i not in self.ref else 1.0
        e = self.ev[i]; g, R = self.trk[i]; s = e['sector']
        tt = (e['t'] if t is None else t)
        sub = (np.linspace(-0.5, 0.5, NSUB[s])*CAD[s])[None, :]
        ts = (self.ev[i]['tm'] + (tt[:, None] + sub - self.ev[i]['tm'])/ks - sh).ravel()
        x = np.interp(ts, g, R[:, 0]); y = np.interp(ts, g, R[:, 1]); z = np.interp(ts, g, R[:, 2])
        c, sn = math.cos(math.radians(dl)), math.sin(math.radians(dl))
        ys = y*c + z*sn; zs = -y*sn + z*c
        dsky = np.hypot(x, ys)/RSUN
        f = flux(dsky, zs > 0, R1, R2, J, u1, u2).reshape(len(tt), -1).mean(axis=1)
        return (f + L3)/(1 + L3)

    def resid(self, q, out=None):
        res = []
        for i, e in enumerate(self.ev):
            m = self.curve(q, i); dt = e['t'] - e['tm']
            A = np.c_[m, m*dt]; c, *_ = np.linalg.lstsq(A, e['y'], rcond=None)
            r = (e['y'] - A @ c)/e['sig']; res.append(r)
            if out is not None: out.append((m, c))
        return np.concatenate(res)


def start(M):
    q = [1.45, 1.45, 1.0, 2.0] + ([0.45] if M.ld else []) + [0.05]*len(SECTORS) + [0.0]*len(M.ev)
    lo = [0.5, 0.5, 0.5, -8.0] + ([0.0] if M.ld else []) + [-0.3]*len(SECTORS) + [-30.0]*len(M.ev)
    hi = [3.5, 3.5, 2.0, 8.0] + ([1.0] if M.ld else []) + [2.0]*len(SECTORS) + [30.0]*len(M.ev)
    if M.st: q += [1.0]*len(M.ev); lo += [0.8]*len(M.ev); hi += [1.25]*len(M.ev)
    return np.array(q), (lo, hi)


def fit(M, q0=None, seeds=(-1.5, 0.3, 1.5, 3.0)):
    q, bd = start(M); best = None
    for d0 in seeds:
        x0 = (q if q0 is None else q0).copy(); x0[3] = d0 if q0 is None else x0[3]
        r = least_squares(M.resid, x0, bounds=bd, x_scale='jac', max_nfev=400)
        if best is None or r.cost < best.cost: best = r
        if q0 is not None: break
    return best


def widths(M, q, i):
    """model and data half-depth widths (h) and depths for eclipse i (model curve on a fine grid; data: same model shape
    refitted with a free stretch is not done here, the data depth is the baseline-corrected minimum of a 5-point mean)"""
    e = M.ev[i]; tt = np.linspace(e['tm'] - 0.4, e['tm'] + 0.4, 2001)
    m = M.curve(q, i, tt); d = 1 - m.min(); w = tt[m < 1 - d/2]
    return (w.max() - w.min())*24 if len(w) else float('nan'), d


def report(M, r, label):
    q = r.x; n = len(r.fun); chi = 2*r.cost
    cov = np.linalg.pinv(r.jac.T @ r.jac)*max(1.0, chi/(n - len(q))); err = np.sqrt(np.diag(cov))
    print(f"{label}: chi2 {chi:.1f} for {n} points ({len(q)} free + 2 linear per eclipse); formal errors scaled by chi2/dof")
    for k, v, e_ in zip(M.names(), q, err):
        if not k.startswith('dt') and not (k[0] == 'k' and k[1:].isdigit()): print(f"  {k:>7} {v:9.4f} +- {e_:.4f}")
    print("  per eclipse: sector kind BTJD  shift(min)  chi2/N  model half-depth width (h)  model depth (no L3)")
    pos = 0
    for i, e in enumerate(M.ev):
        nn = len(e['t']); c2 = np.sum(r.fun[pos:pos + nn]**2); pos += nn
        w, d = widths(M, q, i)
        sh = q[len(q) - (2 if M.st else 1)*len(M.ev) + i]
        print(f"  {e['sector']:>4} {e['kind']} {e['tm']:10.3f} {sh:+7.2f} {c2/nn:6.2f} {w:7.3f} {d:6.3f}")
    return chi


R3 = 0.95   # r1732_tertiary.py's shape fit
PASS = ((1527.7, 1528.7, 2),)   # sector 8's tertiary eclipse: star 3 behind twin 2 at BTJD 1528.209, missing its centre by 0.11 +- 0.10 Rsun


def passage(j, psi, dl):
    """closest sky approach (Rsun) of star 3 to twin 2 in sector 8's tertiary eclipse, the line of sight tilted by delta
    as in the light-curve fit; and whether star 3 is behind (z < the twin's)"""
    sim = build(best_p(), j, psi); c, s_ = math.cos(math.radians(dl)), math.sin(math.radians(dl)); out = []
    for a, b, k in PASS:
        dmin, behind = 1e9, None
        for t in np.arange(a, b, 0.005):
            sim.integrate(t, exact_finish_time=1); q = sim.particles
            dx = q[2].x - q[k - 1].x; dy = q[2].y - q[k - 1].y; dz = q[2].z - q[k - 1].z
            ys = dy*c + dz*s_; zs = -dy*s_ + dz*c; d = math.hypot(dx, ys)/RSUN
            if d < dmin: dmin, behind = d, zs < 0
        out.append((dmin, behind))
    return out


def _tilt(a):
    j, psi = a
    ev = load(); M = Model(ev, tracks(ev, j, psi))
    r = fit(M); return j, psi, 2*r.cost, r.x[:4].tolist(), passage(j, psi, r.x[3])


def main():
    if '--dump' in sys.argv: dump(); return
    ev = load()
    if '--tilt' in sys.argv:
        JS = (0.5, 1.0, 2.0, 3.0, 5.0, 10.0)
        jobs = [(j, psi) for j in JS for psi in range(0, 360, 30)]
        with mp.Pool(4) as pool: res = pool.map(_tilt, jobs)
        c0 = 2*fit(Model(ev, tracks(ev))).cost
        print(f"coplanar chi2 {c0:.1f}; for each mutual inclination j (deg), chi2 - coplanar at each azimuth psi 0, 30, ..., 330 "
              f"(psi 0: the outer normal tipped across the sky, 90: along the line of sight); share with delta chi2 < 9")
        for j in JS:
            rr = sorted([x for x in res if x[0] == j], key=lambda x: x[1]); d = [x[2] - c0 for x in rr]
            b = min(rr, key=lambda x: x[2])
            print(f"  j {j:4.1f}: " + ' '.join(f"{v:7.1f}" for v in d) + f"   share {sum(v < 9 for v in d)}/{len(d)}; "
                  f"best psi {b[1]} (R1 {b[3][0]:.3f} R2 {b[3][1]:.3f} J {b[3][2]:.3f} delta {b[3][3]:+.3f})")
        print(f"sector 8's tertiary eclipse (star 3 behind twin 2, BTJD 1528.21; the dip's shape puts the miss distance at "
              f"0.11 +- 0.10 Rsun, no eclipse beyond R2 + R3 = {1.05 + R3:.2f}): each azimuth's miss distance in Rsun at its fitted delta")
        q0 = fit(Model(ev, tracks(ev))); p0 = passage(0.0, 0.0, q0.x[3])
        print(f"  coplanar (delta {q0.x[3]:+.3f}): {p0[0][0]:.2f}")
        for j in JS:
            rr = sorted([x for x in res if x[0] == j], key=lambda x: x[1])
            print(f"  j {j:4.1f}: " + ' '.join(f"{x[4][0][0]:7.2f}" for x in rr))
        return
    M = Model(ev, tracks(ev)); r = fit(M); c0 = report(M, r, 'coplanar, fixed LD')
    M2 = Model(ev, M.trk, ld_free=True); r2 = fit(M2, np.insert(r.x, 4, 0.45)); report(M2, r2, 'coplanar, shared linear LD free')
    stretch_test(ev, M.trk, r.x, c0, 'coplanar solution')
    flat_test(ev, r.x)


def stretch_test(ev, trk, q0, c0, label):
    """each eclipse's model stretched in time about its centre by its own k: k = 1 everywhere if the solution's widths are right"""
    M = Model(ev, trk, stretch=True); r = fit(M, np.r_[q0, np.ones(len(ev))])
    Jm = r.jac; dof = len(r.fun) - len(r.x); s2 = 2*r.cost/dof
    cov = np.linalg.pinv(Jm.T @ Jm)*max(1.0, s2); ek = np.sqrt(np.diag(cov))[-len(ev):]; k = r.x[-len(ev):].copy()
    for i in M.ref: k[i] = 1.0; ek[i] = 1e-9
    print(f"stretch test on the {label}: chi2 {c0:.1f} -> {2*r.cost:.1f} with eleven free widths (k = model width / solution's, sector 62's first eclipse of each kind held at 1)")
    for i in np.argsort([e['tm'] for e in ev]):
        e = ev[i]; print(f"  {e['sector']:>4} {e['kind']} {e['tm']:10.3f}  k {k[i]:.4f} +- {ek[i]:.4f}  ({(k[i] - 1)/ek[i]:+.1f} sigma)")
    for kind in ('pri', 'sec'):
        ii = [i for i, e in enumerate(ev) if e['kind'] == kind]
        ii = [i for i in ii if i not in M.ref]
        t = np.array([ev[i]['tm'] for i in ii]); w = 1/ek[ii]**2; kk = k[ii]
        A = np.c_[np.ones_like(t), (t - 3000)/365.25]; cv = np.linalg.inv(A.T @ (A*w[:, None])); b = cv @ A.T @ (w*kk)
        print(f"  {kind}: weighted mean k {np.sum(w*kk)/w.sum():.4f}; trend {b[1]*100:+.2f} +- {math.sqrt(cv[1,1])*100:.2f} %/yr; "
              f"chi2 about 1 {np.sum(w*(kk - 1)**2):.1f} for {len(ii)} (reference held out)")
    return r


def flat_test(ev, q0):
    """the same light-curve fit with the pair alone on a fixed Keplerian orbit (no third star): positions from a two-body
    integration with the solution's inner elements at each sector's own epoch is not attempted; instead the eclipses are
    fitted with the solution's tracks frozen at sector 62 (every eclipse given the sector-62 shape of its kind)"""
    trk = tracks(ev); ref = {}
    for i, e in enumerate(ev):
        if e['sector'] == 62 and e['kind'] not in ref: ref[e['kind']] = i
    frozen = []
    for i, e in enumerate(ev):
        g0, R0 = trk[ref[e['kind']]]; t0 = ev[ref[e['kind']]]['tm']
        frozen.append((g0 - t0 + e['tm'], R0))
    M = Model(ev, frozen); r = fit(M, q0.copy())
    print(f"frozen shapes (every eclipse given sector 62's geometry of its kind): chi2 {2*r.cost:.1f}")
    stretch_test(ev, frozen, r.x, 2*r.cost, 'frozen shapes')


if __name__ == '__main__':
    main()
