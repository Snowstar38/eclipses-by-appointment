"""R3164 (TIC 370237418, Gaia DR4 4632746721277310592): one three-body model fitted jointly to every TESS eclipse time
(timing/r3164-events.csv, as etv_nbody.py), the 45 Gaia DR4 epoch radial velocities (r3164-dr4-epoch-rv.csv), and the
outer orbit Gaia DR4 publishes for the same star (NssTwoBodyOrbit 'Orbital', solution_id 4329405996008423489:
P 1592.5 +- 23.6 d, e 0.292 +- 0.022, omega of the pair 215.2 +- 3.6 deg, periastron BTJD 1657.3 +- 12.7,
i 102.2 +- 0.6 deg, node PA 166.2 +- 0.6 deg, a0 1.556 +- 0.037 mas at parallax 2.201 mas).
Model: etv_nbody.py's rebound integration (masses held, M1 1.1, M2 0.69 Msun; observer at +z; sky plane x-y), extended
to three dimensions: the pair's orbit at inclination I1 (90 deg unless freed) and node 0, the outer orbit at
inclination I2 and node DOM, so the mutual inclination is cos j = cos I1 cos I2 + sin I1 sin I2 cos DOM.
Velocities: star 1's radial velocity -v_z (km/s) from the same integration, plus a free offset gamma and a free scale
k1 on star 1's motion about the pair's centre (both solved linearly); the centre's motion is the model's (k3 = 1).
DR4's outer elements enter as Gaussian priors on the third body's osculating Jacobi orbit at the epoch (rebound's omega
of the third body is the pair's astronomical omega; Earthshine, compare_orbit.py).
Modes:
  python3 r3164_joint.py coplanar   both orbits edge-on (I1 = I2 = 90): timing alone, timing + velocities, and
                                     timing + velocities + DR4 elements, each refitted from the timing fit
  python3 r3164_joint.py tilt       (r3164-joint-tilt-output.txt; written here as two runs, DOMS=0,20,...,180 and
                                     DOMS=-20,-10,-5,5,10, merged) I2 held at DR4's 102.2 deg, DOM on a grid (-20 to 180; DOMS env): joint chi2, and the
                                     pair's sky inclination drift 2018.6-2025.9 from the integration
pip install rebound numpy scipy. About 20-40 min on 4 cores."""
import os, sys, csv, math, json, multiprocessing as mp
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], 'R3164'] + sys.argv[1:]
sys.path.insert(0, HERE)
import etv_nbody as E
import rebound
from scipy.optimize import least_squares

AUD = 1731.456837
DR4 = dict(P=(1592.5, 23.6), e=(0.292, 0.022), w=(215.2, 3.6), Tp=(1657.3, 12.7), i=(102.2, 0.6))
rows = [r for r in csv.DictReader(open(os.path.join(HERE, 'r3164-dr4-epoch-rv.csv'))) if r['rv_validity_flag'].lower() == 'true']
TRV = np.array([float(r['obs_time_rv']) for r in rows]) - 1802.5     # Gaia TCB days from J2010 -> BTJD
VRV = np.array([float(r['radial_velocity']) for r in rows]); ERV = np.array([float(r['radial_velocity_error']) for r in rows])
GEO = dict(I1=90.0, I2=90.0, DOM=0.0)

def build(p, geo=None):
    g = geo or GEO
    P1, a1, b1, l1, P2, a2, b2, l2, lm3 = p
    e1 = a1*a1 + b1*b1; e2 = a2*a2 + b2*b2
    if e1 >= 0.8 or e2 >= 0.95: return None
    sim = rebound.Simulation(); sim.G = E.G; sim.integrator = 'ias15'
    sim.add(m=E.M1); sim.add(m=E.M2, P=P1, e=e1, omega=math.atan2(b1, a1), l=l1, inc=math.radians(g['I1']), Omega=0.0)
    sim.add(m=10**lm3, P=P2, e=e2, omega=math.atan2(b2, a2), l=l2, inc=math.radians(g['I2']), Omega=math.radians(g['DOM']))
    sim.move_to_com(); sim.t = E.EP; return sim

def rv_model(p, geo=None):
    """star 1's velocity about the pair's centre and the centre's velocity, both along the line of sight (km/s)"""
    out = np.empty((len(TRV), 2))
    for sel in (TRV < E.EP, TRV >= E.EP):
        idx = np.where(sel)[0]
        if not idx.size: continue
        idx = idx[np.argsort(TRV[idx])]
        if TRV[idx[0]] < E.EP: idx = idx[::-1]
        sim = build(p, geo)
        for i in idx:
            sim.integrate(TRV[i], exact_finish_time=1)
            a, b = sim.particles[0], sim.particles[1]
            vc = (E.M1*a.vz + E.M2*b.vz)/(E.M1 + E.M2)
            out[i] = (-(a.vz - vc)*AUD, -vc*AUD)
    return out

def rv_resid(p, geo=None):
    U = rv_model(p, geo); X = np.c_[np.ones_like(TRV), U[:, 0]]/ERV[:, None]; y = (VRV - U[:, 1])/ERV
    c, *_ = np.linalg.lstsq(X, y, rcond=None); return y - X @ c, c

def outer(p, geo=None):
    sim = build(p, geo); com = sim.com(first=0, last=2); o = sim.particles[2].orbit(primary=com)
    tp = sim.t - o.M/(2*math.pi)*o.P; tp += round((DR4['Tp'][0] - tp)/o.P)*o.P
    return o.P, o.e, math.degrees(o.omega) % 360, tp

def prior_resid(p, geo=None):
    P, e, w, tp = outer(p, geo)
    return np.array([(P - DR4['P'][0])/DR4['P'][1], (e - DR4['e'][0])/DR4['e'][1],
                     ((w - DR4['w'][0] + 180) % 360 - 180)/DR4['w'][1], (tp - DR4['Tp'][0])/DR4['Tp'][1]])

def tim_resid(p, geo=None):
    if geo is None or geo == GEO: return E.resid(p)
    sv = E.build; E.build = lambda q: build(q, geo)
    try: return E.resid(p)
    finally: E.build = sv

def total(p, use_rv, use_prior, geo=None):
    parts = [tim_resid(p, geo)]
    if build(p, geo) is None: return np.concatenate([parts[0], np.full(len(TRV) + 4*use_prior, 30.0)]) if use_rv else parts[0]
    if use_rv: parts.append(rv_resid(p, geo)[0])
    if use_prior: parts.append(prior_resid(p, geo))
    return np.concatenate(parts)

def fit(p0, use_rv, use_prior, geo=None, nfev=200):
    q0 = np.clip(p0, np.array(E.LO) + 1e-9, np.array(E.HI) - 1e-9)
    r = least_squares(lambda q: total(q, use_rv, use_prior, geo), q0, bounds=(E.LO, E.HI), x_scale=E.XS, max_nfev=nfev)
    return float(np.sum(r.fun**2)), list(map(float, r.x))

def pieces(p, geo=None):
    t = tim_resid(p, geo); r, c = rv_resid(p, geo); pr = prior_resid(p, geo)
    return float(t @ t), float(r @ r), pr, c

def inner_tilt(p, geo, t0=1330.0, t1=4000.0):
    sim = build(p, geo); out = []
    for t in (t0, t1):
        sim.integrate(t, exact_finish_time=1); o = sim.particles[1].orbit(primary=sim.particles[0])
        out.append(math.degrees(o.inc))
    return out, (out[1] - out[0])/((t1 - t0)/365.25)

def line(lab, c, p, geo=None):
    tc, rc, pr, k = pieces(p, geo); P, e, w, tp = outer(p, geo)
    return (f'{lab}: total {c:7.1f} | times {tc:6.1f} ({len(E.TOB)} + width ratio) | velocities {rc:6.1f} ({len(TRV)}, gamma {k[0]:+.2f}, '
            f'k1 {k[1]:.3f}) | DR4 elements z P {pr[0]:+.1f} e {pr[1]:+.1f} w {pr[2]:+.1f} Tp {pr[3]:+.1f} | outer P {P:.0f} e {e:.3f} '
            f'w {w:.1f} Tp {tp:.0f} m3 {10**p[8]:.3f} | {E.describe(p)}')

def tilt_job(dom):
    g = dict(I1=90.0, I2=DR4['i'][0], DOM=dom)
    best = json.load(open(os.path.join(HERE, 'r3164-joint-coplanar.json')))['joint']['p']
    c, x = fit(best, True, True, g, nfev=150)
    return dom, c, x

if __name__ == '__main__':
    mode = sys.argv[2] if len(sys.argv) > 2 else 'coplanar'
    out = []; say = lambda s: (print(s, flush=True), out.append(s))
    say(f'R3164: {len(E.TOB)} TESS eclipse times, {len(TRV)} DR4 epoch velocities (BTJD {TRV.min():.0f}-{TRV.max():.0f}, '
        f'median error {np.median(ERV):.2f} km/s), DR4 outer orbit P {DR4["P"][0]} e {DR4["e"][0]} w {DR4["w"][0]} Tp {DR4["Tp"][0]}')
    if mode == 'coplanar':
        p0 = json.load(open(os.path.join(HERE, 'r3164-nbody-best.json')))['p']
        say(line('timing fit (etv_nbody best)', float(np.sum(total(p0, False, False)**2)), p0))
        res = {}
        for lab, ur, up in (('times + velocities', True, False), ('joint: times + velocities + DR4 elements', True, True)):
            c, x = fit(p0, ur, up); res[lab] = (c, x); say(line(lab, c, x))
        # DR4 elements held tight: the timing cost of taking Gaia's orbit as it is
        c, x = res['joint: times + velocities + DR4 elements']
        sv = dict(DR4);
        for k in ('P', 'e', 'w', 'Tp'): DR4[k] = (sv[k][0], sv[k][1]/10)
        c2, x2 = fit(x, True, True); DR4.update(sv)
        say(line('DR4 elements held (sigma/10), refitted', c2, x2))
        from astropy.time import Time
        fc = E.conj(build(x), 4380.0, 4800.0)
        say('Joint forecast, BTJD 4380-4800 (UTC): ' + '; '.join(f'{k} {Time(t + 2457000, format="jd").iso[:16]}' for t, k, _ in fc[:8]))
        fb = E.conj(build(p0), 4380.0, 4800.0)
        say('  joint minus timing-only fit (min): ' + ' '.join(f'{k}{(a - b)*1440:+.1f}' for (a, k, _), (b, _, _) in zip(fc[:8], fb[:8])))
        json.dump(dict(joint=dict(chi2=c, p=x), times_rv=dict(chi2=res['times + velocities'][0], p=res['times + velocities'][1]),
                       held=dict(chi2=c2, p=x2)), open(os.path.join(HERE, 'r3164-joint-coplanar.json'), 'w'))
        open(os.path.join(HERE, 'r3164-joint-coplanar-output.txt'), 'w').write('\n'.join(out) + '\n')
    elif mode == 'tilt':
        doms = [int(v) for v in os.environ.get('DOMS', '-20,-10,-5,0,5,10,20,40,60,90,120,150,180').split(',')]
        with mp.Pool(4) as pool: res = pool.map(tilt_job, doms)
        say(f'Outer orbit at DR4\'s i = {DR4["i"][0]} deg, pair at 90 deg, node difference DOM on a grid (joint fits, DR4 elements as priors):')
        for dom, c, x in res:
            g = dict(I1=90.0, I2=DR4['i'][0], DOM=dom)
            j = math.degrees(math.acos(math.sin(math.radians(DR4['i'][0]))*math.cos(math.radians(dom))))
            (i0, i1), rate = inner_tilt(x, g)
            say(f'  DOM {dom:3d} (mutual {j:5.1f} deg): pair inclination {i0:.3f} -> {i1:.3f} deg BTJD 1330 -> 4000, '
                f'{rate:+.4f} deg/yr | ' + line('fit', c, x, g))
        open(os.path.join(HERE, 'r3164-joint-tilt-output.txt'), 'w').write('\n'.join(out) + '\n')
