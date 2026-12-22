"""R3164 (TIC 370237418, Gaia DR3 4632746721277310592): does the third body found by the eclipse times
(triples/etv_nbody.py, r3164-nbody-best.json) make Gaia's DR3-to-DR4 proper-motion walk (pm-walk-corrected.csv:
dpmra -0.670 +- 0.073, dpmdec +1.248 +- 0.085 mas/yr, chi2 298 against no change; DR4 astrometric_params bit 11, so
the walk is compared with minus DR3's slope, as in pm_walk_ltt_orbits.py)?
The outer orbit's shape, size, period and phase come from the fit (Jacobi elements at its epoch, propagated as a
Keplerian: the pair's centre about the triple's centre, r12 = -m3/M r); the photocentre is
r12 [(1 - beta) - beta M12/m3] for a third star giving a fraction beta of the G light (main-sequence m3 0.52 Msun
against the 1.1 + 0.69 pair: beta about 0.03; 0 and 0.08 tried). Only the orbit's orientation on the sky is free:
inclination (cos i in -1..1) and node position angle (0-360 deg). Each release's proper motion is the least-squares
slope of the photocentre over its window (DR3 2014.569-2017.405, DR4 2014.569-2020.054). Parallax DR3 2.323 mas.
Reported: the best chi2 (2 data) over the orientation, the |cos i| range within chi2 +4, and the walk the fit predicts
at the best orientation. Also run for each leave-one-TESS-cycle-out solution near the best (r3164-nbody-leaveout.json
if present).
Run from the repository root:  python3 reviews/duet-findings/gaia-geometry/r3164_walk.py > reviews/duet-findings/gaia-geometry/r3164-walk-output.txt"""
import os, json, math, numpy as np, rebound
HERE = os.path.dirname(os.path.abspath(__file__)); TRI = os.path.join(HERE, '..', 'triples')
G = 2.959122082855911e-4; M1, M2 = 1.1, 0.69; EP = 1300.0
PLX = 2.322726848843901
OBS = np.array([-0.6704, 1.2477]); ERR = np.array([0.0728, 0.0854])
W3, W4 = (2014.569, 2017.405), (2014.569, 2020.054)
def btjd(y): return (y - 2014.94)*365.25

def outer_track(p, ts):
    """pair centre about the triple's centre, in-plane coordinates (u along the sky in the fit's edge-on frame,
    v along the line of sight there), au, at BTJD ts"""
    P1, a1, b1, l1, P2, a2, b2, l2, lm3 = p
    sim = rebound.Simulation(); sim.G = G
    sim.add(m=M1); sim.add(m=M2, P=P1, e=a1*a1 + b1*b1, omega=math.atan2(b1, a1), l=l1, inc=math.pi/2, Omega=0.0)
    sim.add(m=10**lm3, P=P2, e=a2*a2 + b2*b2, omega=math.atan2(b2, a2), l=l2, inc=math.pi/2, Omega=0.0)
    sim.move_to_com()
    com = sim.com(first=0, last=2); o = sim.particles[2].orbit(primary=com)
    m3 = 10**lm3; M = M1 + M2 + m3
    # analytic Kepler from the Jacobi elements at the epoch
    n = 2*math.pi/o.P; Mt = o.M + n*(np.asarray(ts) - EP); E = Mt.copy()
    for _ in range(50): E = E - (E - o.e*np.sin(E) - Mt)/(1 - o.e*np.cos(E))
    xo = o.a*(np.cos(E) - o.e); yo = o.a*np.sqrt(1 - o.e**2)*np.sin(E)
    w = o.omega   # inc pi/2, Omega 0: x = r cos(w + f), y = 0, z = r sin(w + f)
    u = xo*math.cos(w) - yo*math.sin(w); v = xo*math.sin(w) + yo*math.cos(w)
    return -m3/M*u, -m3/M*v, m3, o

def slope(t, v):
    tt = t - t.mean(); return float(np.sum(tt*v)/np.sum(tt*tt))

def test(p, beta, label):
    T3 = np.linspace(*W3, 400); T4 = np.linspace(*W4, 400)
    u3, v3, m3, o = outer_track(p, btjd(T3)); u4, v4, _, _ = outer_track(p, btjd(T4))
    fac = (1 - beta) - beta*(M1 + M2)/m3
    su3, sv3 = slope(T3, u3)*fac*PLX, slope(T3, v3)*fac*PLX   # mas/yr in plane
    # bit 11: walk = -DR3 slope; sky: node direction (east sin Om, north cos Om) for u, perpendicular x cos i for v
    ci = np.linspace(-1, 1, 201)[:, None]; Om = np.radians(np.arange(0, 360, 1.0))[None, :]
    du, dv = -su3, -sv3
    pra = du*np.sin(Om) + dv*ci*np.cos(Om); pde = du*np.cos(Om) - dv*ci*np.sin(Om)
    c = ((OBS[0] - pra)/ERR[0])**2 + ((OBS[1] - pde)/ERR[1])**2
    k = np.unravel_index(np.argmin(c), c.shape); prof = c.min(axis=1)
    ok = np.abs(ci[:, 0][prof <= c.min() + 4])
    amp = math.hypot(du, dv)
    print(f'{label}: P2 {o.P:.0f} d, e2 {o.e:.2f}, m3 {m3:.2f} Msun, beta {beta}: in-plane -DR3 slope (along sky {du:+.2f}, along line of sight {dv:+.2f}) mas/yr '
          f'(largest walk {amp:.2f}, measured {math.hypot(*OBS):.2f}); best chi2 {c.min():.1f} for 2 at cos i {ci[k[0],0]:+.2f}, node PA {math.degrees(Om[0,k[1]]):.0f} deg; '
          f'|cos i| within +4: {ok.min():.2f}-{ok.max():.2f}; edge-on (cos i 0) best chi2 {prof[100]:.1f}')

if __name__ == '__main__':
    best = json.load(open(os.path.join(TRI, 'r3164-nbody-best.json')))
    print(f'R3164 walk against the eclipse-timing third body; measured DR4-DR3 walk ({OBS[0]:+.3f}, {OBS[1]:+.3f}) +- ({ERR[0]}, {ERR[1]}) mas/yr, parallax {PLX:.3f} mas')
    for beta in (0.0, 0.03, 0.08): test(best['p'], beta, f'best fit (chi2 {best["chi2"]:.1f})')
    f = os.path.join(TRI, 'r3164-nbody-leaveout.json')
    if os.path.exists(f):
        for lab, c, p in json.load(open(f)): test(p, 0.03, f'{lab} (chi2 {c:.1f})')
