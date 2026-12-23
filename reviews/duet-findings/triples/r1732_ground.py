"""R1732 (TIC 47056924): one three-body light model for the pair's eclipse times, every ground survey epoch and the
sector-8 tertiary eclipse together.

Data. (1) The eleven TESS pair eclipse times and the width ratio (r1732_nbody.resid), errors with a floor of FLOOR min
(env, default 1). (2) Ground photometry outside the pair's own eclipses (more than 0.35 d from a pair conjunction of
r1732-tertiary.json's solution), in r1732-ground-epochs.csv (built by --prep from ASAS-SN Sky Patrol v3 and ZTF DR
light curves: ASAS-SN visits = one camera's dithers averaged, offsets from each band x camera median; ZTF points with
catflags 0, offsets from each field x filter median; the two artefacts the house identified dropped: an ASAS-SN visit at
BTJD 1532.40 whose comparison star dimmed with it and a single 1.45-mag ZTF r point at 2302.71). Each epoch's error has a
per-survey floor (GFLOOR_A, GFLOOR_Z mag, defaults 0.02 and 0.012, about each survey's robust scatter) added in quadrature. (3) Sector 8's QLP flux within
1 d of the tertiary eclipse (r1732-s8-dip.txt; a line divided out over 0.3-0.8 d from it), 30-min exposures, rms 0.25%.

Model. r1732_nbody's nine elements at BTJD 1500, the pair's mass M (M1 = M2), the outer orbit's state turned about the
pair's centre by the mutual inclination j towards azimuth psi (as r1732_photodyn.build: 0 across the sky, 90 along the
line of sight), and a common light delay q (t - 2500)^2 (a slow line-of-sight acceleration from a fourth body, as
r1732_los_accel.py). Three limb-darkened discs: twins R 1.075 and 1.062 Rsun, equal surface brightness (r1732_photodyn),
star 3 R3 0.95 Rsun (r1732_tertiary's shape fit); star 3's share of the light f3 (TESS) and f3g (ground, all bands one
share). Star 3's sky position is taken where its light passes the twin (light travel across their line-of-sight
separation), the twin's at the pair's light time. Flux loss = the twin's disc over star 3 when star 3 is behind, star 3's
disc over the twin when in front.

Modes: python3 r1732_ground.py --prep RAW_ASASSN RAW_ZTF   builds r1732-ground-epochs.csv
       python3 r1732_ground.py              fits: flat (j = 0, q = 0, M 1.1), flat with M free, flat with M and q
                                            free, tilted with all free; each from r1732-tertiary.json and Earthshine's
                                            refit2 elements; scores Gaia DR4's G epochs (r1732-gaia-g.csv) out of
                                            sample; writes r1732-ground.json and r1732-ground-output.txt
       python3 r1732_ground.py --leaveout   each tertiary eclipse left out of the flat fit with M and q free and predicted
       python3 r1732_ground.py --qprofile   q held on a grid (-0.5 to 2 min/yr^2), the flat fit redone at each
       python3 r1732_ground.py --radii      star 3's radius free, twins' radii from the photodynamical fit on this solution
       python3 r1732_ground.py --errors     formal errors of that fit (Jacobian at the minimum)
       python3 r1732_ground.py --forecast   star 3's line-ups and their modelled depths in 2026-2028 from r1732-ground.json
pip install rebound numpy scipy pandas astropy."""
import os, sys, math, json
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'timing'))
argv = sys.argv; sys.argv = [argv[0]]
import r1732_nbody as N  # noqa: E402
sys.argv = argv
import rebound  # noqa: E402
RSUN = 1/215.032; RT = (1.075, 1.062); R3 = 0.95; T0Q = 2500.0
FLOOR = float(os.environ.get('FLOOR', 1.0)); GA = float(os.environ.get('GFLOOR_A', 0.02)); GZ = float(os.environ.get('GFLOOR_Z', 0.012))
N.ERR = np.hypot(np.array([float(r['err_min']) for r in N.EV]), FLOOR)/1440
N.resid.__defaults__ = (N.TOB, N.KIND, N.ERR)
OUT = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

NR = 60; XR = (np.arange(NR) + 0.5)/NR; DX = 1.0/NR
def ldI(u1, u2): mu = np.sqrt(1 - XR*XR); return 1 - u1*(1 - mu) - u2*(1 - mu)**2
I_T, I_G = ldI(0.38, 0.24), ldI(0.55, 0.20)

def blocked(d, Rb, Rf, I):
    """fraction of a limb-darkened disc of radius Rb covered by a dark disc of radius Rf at centre distance d"""
    d = np.atleast_1d(np.asarray(d, float)); out = np.zeros_like(d); m = d < Rb + Rf
    if m.any():
        r = XR[None, :]*Rb; dd = d[m][:, None]
        arg = (r*r + dd*dd - Rf*Rf)/(2*r*np.maximum(dd, 1e-9))
        out[m] = np.sum(I[None, :]*XR[None, :]*np.arccos(np.clip(arg, -1, 1))/np.pi, axis=1)/np.sum(I*XR)
    return out

def _rot(v, u, a):
    u = u/np.linalg.norm(u); return v*math.cos(a) + np.cross(u, v)*math.sin(a) + u*np.dot(u, v)*(1 - math.cos(a))

STATE = {'j': 0.0, 'psi': 0.0}
def build(p):
    P1, a1, b1, l1, P2, a2, b2, l2, lm3 = p
    e1 = a1*a1 + b1*b1; e2 = a2*a2 + b2*b2
    if e1 >= 0.8 or e2 >= 0.95: return None
    sim = rebound.Simulation(); sim.G = N.G; sim.integrator = 'ias15'
    sim.add(m=N.M1); sim.add(m=N.M2, P=P1, e=e1, omega=math.atan2(b1, a1), l=l1, inc=math.pi/2, Omega=0.0)
    sim.add(m=10**lm3, P=P2, e=e2, omega=math.atan2(b2, a2), l=l2, inc=math.pi/2, Omega=0.0)
    j = STATE['j']
    if j:
        q = sim.particles; m01 = q[0].m + q[1].m
        com = np.array([q[0].m*q[0].xyz[k] + q[1].m*q[1].xyz[k] for k in range(3)])/m01
        cov = np.array([q[0].m*q[0].vxyz[k] + q[1].m*q[1].vxyz[k] for k in range(3)])/m01
        n1 = np.array([0.0, -1.0, 0.0]); e1v = np.array([1.0, 0.0, 0.0]); e2v = np.cross(n1, e1v)
        d = math.cos(math.radians(STATE['psi']))*e1v + math.sin(math.radians(STATE['psi']))*e2v; ax = np.cross(n1, d)
        r = _rot(np.array(q[2].xyz) - com, ax, math.radians(j)); v = _rot(np.array(q[2].vxyz) - cov, ax, math.radians(j))
        q[2].xyz = list(com + r); q[2].vxyz = list(cov + v)
    sim.move_to_com(); sim.t = N.EP; return sim
N.build = build

def geometry(p, tobs):
    """for observer times tobs (already corrected for the common delay): per twin, star 3's sky separation (Rsun) and
    whether star 3 is behind"""
    tobs = np.asarray(tobs, float); n = len(tobs); D = np.full((n, 2), 1e9); B = np.zeros((n, 2), bool)
    order = np.argsort(tobs); before = [i for i in order if tobs[i] < N.EP][::-1]; after = [i for i in order if tobs[i] >= N.EP]
    for grp in (before, after):
        if not grp: continue
        sim = build(p)
        if sim is None: return None
        for i in grp:
            to = tobs[i]; tc = to
            for _ in range(2):
                sim.integrate(tc, exact_finish_time=1); q = sim.particles
                zc = (q[0].m*q[0].z + q[1].m*q[1].z)/(q[0].m + q[1].m); tc = to + zc/N.C
            sim.integrate(tc, exact_finish_time=1); q = sim.particles
            for k in (0, 1):
                dz = q[2].z - q[k].z; lag = -dz/N.C
                x3 = q[2].x - q[2].vx*lag; y3 = q[2].y - q[2].vy*lag
                D[i, k] = math.hypot(x3 - q[k].x, y3 - q[k].y)/RSUN; B[i, k] = dz < 0
    return D, B

def lightloss(D, B, f3, I):
    """fractional flux lost to star 3 overlapping a twin"""
    loss = np.zeros(len(D)); ft = (1 - f3)/2
    for k in (0, 1):
        beh = B[:, k]; d = D[:, k]
        if beh.any(): loss[beh] += f3*blocked(d[beh], R3, RT[k], I)
        if (~beh).any(): loss[~beh] += ft*blocked(d[~beh], RT[k], R3, I)
    return loss

GROUND = os.path.join(HERE, 'r1732-ground-epochs.csv'); S8 = os.path.join(HERE, 'r1732-s8-dip.txt'); GAIA = os.path.join(HERE, 'r1732-gaia-g.csv')

def prep(fa, fz):
    a = pd.read_csv(fa, comment='#'); a = a[((a.quality & 0x617) == 0) & (a.detected == 1) & (a.mag_err < 0.15)].copy()
    a['t'] = a.bjd - 2457000; a['dm'] = a.mag - a.groupby(['band', 'camera']).mag.transform('median')
    a = a.sort_values(['camera', 't']); a['visit'] = (a.groupby('camera').t.diff().fillna(1) > 0.01).cumsum()
    V = a.groupby('visit').agg(t=('t', 'mean'), dm=('dm', 'mean'), band=('band', 'first'),
                               err=('mag_err', lambda e: np.sqrt(np.sum(e**2))/len(e)), n=('t', 'size')).reset_index(drop=True)
    V['survey'] = 'ASAS-SN'
    V = V[~(np.abs(V.t - 1532.4007) < 0.01)]
    z = pd.read_csv(fz); z = z[z.catflags == 0].copy(); z['t'] = z.hjd - 2457000
    z['dm'] = z.mag - z.groupby(['oid', 'filtercode']).mag.transform('median')
    Z = pd.DataFrame(dict(t=z.t, dm=z.dm, band=z.filtercode, err=z.magerr, n=1, survey='ZTF'))
    Z = Z[~(np.abs(Z.t - 2302.7145) < 0.01)]
    E = pd.concat([V, Z], ignore_index=True)
    ecl = np.sort([c[0] for c in N.conj(N.build(json.load(open(os.path.join(HERE, 'r1732-tertiary.json')))['twin2']), -400.0, 4450.0)])
    i = np.searchsorted(ecl, E.t.values)
    dp = np.minimum(np.abs(E.t.values - ecl[np.clip(i - 1, 0, len(ecl) - 1)]), np.abs(E.t.values - ecl[np.clip(i, 0, len(ecl) - 1)]))
    E = E[dp > 0.35].sort_values('t').reset_index(drop=True)
    E.to_csv(GROUND, index=False, float_format='%.6f'); print(f'{len(E)} epochs written ({(E.survey == "ASAS-SN").sum()} ASAS-SN visits, {(E.survey == "ZTF").sum()} ZTF points)')

def load():
    E = pd.read_csv(GROUND); s = np.loadtxt(S8)
    t, f = s[:, 0], s[:, 1]; tc = 1528.21
    w = (np.abs(t - tc) < 0.8) & (np.abs(t - 1526.225) > 0.35); t, f = t[w], f[w]
    oot = np.abs(t - tc) > 0.3; c = np.polyfit(t[oot] - tc, f[oot], 1); f = f/np.polyval(c, t - tc)
    return E, t, f

if '--prep' in sys.argv:
    prep(sys.argv[2], sys.argv[3]); sys.exit(0)
E, TS8, FS8 = load()
GE = np.hypot(E.err.values, np.where(E.survey == 'ZTF', GZ, GA)); TG = E.t.values; DMG = E.dm.values
MASKG = np.ones(len(TG), bool); USE8 = [True]
SIG8 = 0.0025; SUB8 = np.linspace(-0.5, 0.5, 9)*30/1440

# parameter vector: 9 elements, M, q (min/yr^2), j (deg), psi (deg), f3, f3g
NAMES = ['P1', 'a1', 'b1', 'l1', 'P2', 'a2', 'b2', 'l2', 'lm3', 'M', 'q', 'j', 'psi', 'f3', 'f3g']
LO = list(N.LO) + [0.7, -4.0, 0.0, -180.0, 0.15, 0.15, 0.6]
HI = list(N.HI) + [1.6, 4.0, 20.0, 180.0, 0.45, 0.45, 1.4]
XS = list(N.XS) + [0.02, 0.2, 0.2, 10.0, 0.01, 0.01, 0.01]
NAMES.append('R3')   # optional 16th parameter: star 3's radius (--radii)

def dly(t, q): return q/1440*((np.asarray(t) - T0Q)/365.25)**2

def unpack(x):
    global R3
    if len(x) > 15: R3 = x[15]
    p = list(x[:9]); N.M1 = N.M2 = x[9]; STATE['j'] = x[11]; STATE['psi'] = x[12]; return p

def parts(x):
    p = unpack(x); q = x[10]
    rt = N.resid(p, N.TOB - dly(N.TOB, q))
    allt = np.r_[TG, np.repeat(TS8, len(SUB8)) + np.tile(SUB8, len(TS8))]
    g = geometry(p, allt - dly(allt, q))
    if g is None: return None
    D, B = g; ng = len(TG)
    mg = -2.5*np.log10(1 - lightloss(D[:ng], B[:ng], x[14], I_G))
    rg = np.where(MASKG, (DMG - mg)/GE, 0.0)
    f8 = 1 - lightloss(D[ng:], B[ng:], x[13], I_T); f8 = f8.reshape(len(TS8), len(SUB8)).mean(axis=1)
    r8 = (FS8 - f8)/SIG8 if USE8[0] else 0.0*f8
    return rt, rg, r8, mg

def rfun(x, free):
    y = np.array(BASE, float); y[free] = x
    o = parts(y)
    if o is None: return np.full(12 + len(TG) + len(TS8), 50.0)
    return np.r_[o[0], o[1], o[2]]

BASE = None
def fit(x0, free, nfev=200):
    global BASE
    BASE = np.array(x0, float); lo = np.array(LO)[free]; hi = np.array(HI)[free]
    r = least_squares(rfun, np.clip(BASE[free], lo + 1e-9, hi - 1e-9), args=(free,), bounds=(lo, hi), x_scale=np.array(XS)[free], max_nfev=nfev)
    y = BASE.copy(); y[free] = r.x; return y

def job(a):
    x0, free, nfev = a
    try:
        x = fit(x0, free, nfev); return x, float(np.sum(rfun(x[free], free)**2))
    except Exception as e:
        return np.array(x0, float), 1e12

def pool_fit(starts, free, nfev=200):
    import multiprocessing as mp
    with mp.Pool(min(4, len(starts))) as pool: return pool.map(job, [(s, free, nfev) for s in starts])

def summary(x, label):
    rt, rg, r8, mg = parts(x)
    dips = np.where(mg > 0.02)[0]; obs = np.where((DMG > 0.12) & (DMG/GE > 4))[0]
    e2 = x[5]**2 + x[6]**2
    say(f"{label}: chi2 {np.sum(rt**2) + np.sum(rg**2) + np.sum(r8**2):.1f} = times {np.sum(rt**2):.2f} (12) + ground {np.sum(rg**2):.1f} "
        f"({len(rg)}) + s8 {np.sum(r8**2):.1f} ({len(r8)}); M {x[9]:.3f}, q {x[10]:+.2f} min/yr^2, j {x[11]:.2f} deg, psi {x[12]:.0f}, "
        f"P2 {x[4]:.2f} d, e2 {e2:.3f}, m3 {10**x[8]:.3f} Msun, f3 {x[13]:.3f}, f3g {x[14]:.3f}; max time resid {np.max(np.abs(rt[:11]*N.ERR*1440)):.2f} min")
    sel = sorted(set(dips) | set(obs))
    for i in sel:
        say(f"    {TG[i]:10.4f} {E.survey[i]:7s} {E.band[i]:2s} observed {DMG[i]:+.3f} +- {GE[i]:.3f}  model {mg[i]:+.3f}  pull {rg[i]:+.1f}")
    return np.sum(rt**2) + np.sum(rg**2) + np.sum(r8**2)

def gaia_test(x):
    if not os.path.exists(GAIA): return
    g = pd.read_csv(GAIA); t = g.g_obs_time.values - 1802.5   # Gaia epoch times are BJD(TCB) - 2455197.5
    p = unpack(x); geo = geometry(p, t - dly(t, x[10])); D, B = geo
    m = -2.5*np.log10(1 - lightloss(D, B, x[14], I_G)); dm = g.g_mag.values - np.median(g.g_mag.values)
    k = np.argsort(np.min(D, axis=1))[:3]
    say("  Gaia DR4 G epochs (out of sample): nearest approaches " + "; ".join(
        f"BTJD {t[i]:.2f} {np.min(D[i]):.1f} Rsun model {m[i]:+.3f} obs {dm[i]:+.3f}" for i in k))

def forecast(x):
    from astropy.time import Time
    utc = lambda t: Time(t + 2457000, format='jd', scale='tdb').utc.iso[:16]
    p = unpack(x); c = N.conj(build(p), 4380.0, 4560.0)
    say("Pair eclipses, 2026 Dec - 2027 Jun (UTC, common delay included):")
    say("  " + "; ".join(f"{k} {utc(tc + dly(tc, x[10]))}" for tc, k, _ in c))
    t = np.arange(4250.0, 5110.0, 0.02); D, B = geometry(p, t - dly(t, x[10]))
    m = -2.5*np.log10(1 - lightloss(D, B, x[14], I_G)); ins = m > 0.005; i = 0
    say("Star 3's eclipses of or by a twin, 2026 Jun - 2028 Dec (ground share f3g; UTC):")
    while i < len(t):
        if ins[i]:
            j0 = i
            while i < len(t) and ins[i]: i += 1
            k = j0 + np.argmax(m[j0:i]); tw = int(np.argmin(D[k])); kind = 'star 3 behind' if B[k, tw] else 'star 3 in front of'
            say(f"  {utc(t[j0])} to {utc(t[i - 1])}, deepest {utc(t[k])} {m[k]:.2f} mag, {kind} twin {tw + 1}")
        i += 1

EVENTS = {'A 2018-01-13': (1132.43, 1.2), 'B 2020-03-17': (1926.47, 1.2), 'C 2020-12-01': (2184.59, 1.2),
          'D 2023-02-03': (2978.75, 1.2), 'E 2025-03-24': (3758.80, 1.2)}

def leaveout(x0):
    """each tertiary eclipse left out (ground: epochs within the window; sector 8: its points), the flat solution with M and
    q free refitted from x0, and the left-out eclipse predicted"""
    free = list(range(11)) + [13, 14]; jobs = []
    names = list(EVENTS) + ['TESS s8 2019-02-13']
    import multiprocessing as mp
    with mp.Pool(4) as pool: out = pool.map(_loo, [(x0, free, nm) for nm in names])
    for nm, (x, c, pred) in zip(names, out):
        say(f"  {nm} left out: chi2 {c:.1f}; q {x[10]:+.2f}, M {x[9]:.3f}, m3 {10**x[8]:.3f}, P2 {x[4]:.2f}; prediction: {pred}")

def _loo(a):
    x0, free, nm = a
    if nm in EVENTS:
        tc, hw = EVENTS[nm]; MASKG[:] = np.abs(TG - tc) > hw
    else:
        USE8[0] = False
    x = fit(x0, free, 120); c = float(np.sum(rfun(x[free], free)**2))
    MASKG[:] = True; USE8[0] = True
    rt, rg, r8, mg = parts(x)
    if nm in EVENTS:
        tc, hw = EVENTS[nm]; k = np.where(np.abs(TG - tc) < hw)[0]
        pred = '; '.join(f"{TG[i]:.3f} {E.band[i]} obs {DMG[i]:+.3f} model {mg[i]:+.3f}" for i in k)
        p = unpack(x); tt = np.arange(tc - 3, tc + 3, 0.005); D, B = geometry(p, tt - dly(tt, x[10]))
        m = -2.5*np.log10(1 - lightloss(D, B, x[14], I_G)); pred += f"; model's deepest within 3 d: {m.max():.3f} mag at {tt[np.argmax(m)]:.3f} ({(tt[np.argmax(m)] - tc)*24:+.1f} h)"
    else:
        p = unpack(x); tt = np.arange(1526.5, 1530.0, 0.002); D, B = geometry(p, tt - dly(tt, x[10]))
        f = 1 - lightloss(D, B, x[13], I_T); i = np.argmin(f)
        pred = f"model's deepest {1 - f[i]:.3f} at BTJD {tt[i]:.4f} ({(tt[i] - 1528.2092)*1440:+.0f} min from the observed centre)"
    return x, c, pred

def _qjob(a):
    x0, qv = a; x0 = np.array(x0, float); x0[10] = qv; free = list(range(10)) + [13, 14]
    x = fit(x0, free, 120); r = parts(x); return qv, float(sum(np.sum(v**2) for v in r[:3])), float(np.sum(r[0]**2)), x[9], 10**x[8]

def qprofile(x0):
    """q held on a grid, everything else of the flat fit refitted from x0: the profile of the line-of-sight pull"""
    import multiprocessing as mp
    grid = [-0.5, 0.0, 0.25, 0.5, 1.0, 1.25, 1.5, 2.0]
    with mp.Pool(4) as pool: out = pool.map(_qjob, [(list(x0), q) for q in grid])
    say("Profile over the common delay q (min/yr^2; a_los = 1.14 q km/s/yr), flat orbits, the rest refitted:")
    for qv, c, ct, M, m3 in out: say(f"  q {qv:+.2f}: chi2 {c:.1f} (times {ct:.2f}); M {M:.3f}, m3 {m3:.3f}")

def radii():
    """star 3's radius free, the twins' radii set to the photodynamical fit on the flat solution with the pull
    (r1732-ground-widths-output.txt: 1.075, 1.099 Rsun), from that solution; R3 0.95 held for comparison"""
    global RT
    RT = (1.075, 1.099)
    x = list(json.load(open(os.path.join(HERE, 'r1732-ground.json')))['flat, M and q free'])
    base = list(range(11)) + [13, 14]
    starts = [(x + [0.95], base), (x + [0.95], base + [15]), (x + [1.10], base + [15])]
    import multiprocessing as mp
    with mp.Pool(3) as pool: out = pool.map(job, [(s0, fr, 150) for s0, fr in starts])
    say(f"Twins' radii {RT[0]} and {RT[1]} Rsun (photodynamical fit on the flat solution with the pull):")
    for (s0, fr), (xx, c) in zip(starts, out):
        lab = 'R3 0.95 held' if 15 not in fr else f'R3 free from {s0[15]:.2f}'
        say(f"  {lab}: chi2 {c:.1f}"); summary(xx, f"  {lab}")
    xb, cb = min([o for o, (s0, fr) in zip(out, starts) if 15 in fr], key=lambda o: o[1])
    e, cov = errors(xb, base + [15])
    say(f"  R3 free: R3 {xb[15]:.3f} +- {e['R3']:.3f} Rsun, M {xb[9]:.3f} +- {e['M']:.3f}, m3 {10**xb[8]:.3f}, q {xb[10]:+.2f} +- {e['q']:.2f}, "
        f"f3 {xb[13]:.3f} +- {e['f3']:.3f}, f3g {xb[14]:.3f} +- {e['f3g']:.3f}")
    json.dump({'radii': list(map(float, xb)), 'RT': list(RT)}, open(os.path.join(HERE, 'r1732-ground-radii.json'), 'w'), indent=1)

def errors(x, free):
    from scipy.optimize._numdiff import approx_derivative
    global BASE
    BASE = np.array(x, float); J = approx_derivative(lambda y: rfun(y, free), BASE[free], rel_step=None, abs_step=np.array(XS)[free]*0.05)
    cov = np.linalg.pinv(J.T @ J); e = np.sqrt(np.diag(cov))
    return {NAMES[k]: float(v) for k, v in zip(free, e)}, cov

def main():
    if '--leaveout' in sys.argv:
        x = np.array(json.load(open(os.path.join(HERE, 'r1732-ground.json')))['flat, M and q free'])
        say("Leave-one-eclipse-out (flat, M and q free):"); leaveout(x)
        open(os.path.join(HERE, 'r1732-ground-leaveout-output.txt'), 'w').write('\n'.join(OUT) + '\n'); return
    if '--radii' in sys.argv:
        radii(); open(os.path.join(HERE, 'r1732-ground-radii-output.txt'), 'w').write('\n'.join(OUT) + '\n'); return
    if '--qprofile' in sys.argv:
        x = np.array(json.load(open(os.path.join(HERE, 'r1732-ground.json')))['flat, M and q free'])
        say(f"Fitted: q {x[10]:+.3f}, chi2 {sum(np.sum(v**2) for v in parts(x)[:3]):.1f}"); qprofile(x)
        open(os.path.join(HERE, 'r1732-ground-qprofile-output.txt'), 'w').write('\n'.join(OUT) + '\n'); return
    if '--errors' in sys.argv:
        x = np.array(json.load(open(os.path.join(HERE, 'r1732-ground.json')))['flat, M and q free'])
        free = list(range(11)) + [13, 14]; e, cov = errors(x, free)
        say("Formal errors, flat with M and q free (Jacobian at the minimum, chi2 not rescaled):")
        for k in free: say(f"  {NAMES[k]:>4} {x[k]:12.5f} +- {e[NAMES[k]]:.5f}")
        i8, i9, i10 = free.index(8), free.index(9), free.index(10); m3 = 10**x[8]; r = m3/x[9]
        g = np.zeros(len(free)); g[i8] = r*math.log(10); g[i9] = -r/x[9]
        alos = 2*N.C*x[10]/1440/365.25**2*1.495978707e8/86400*365.25
        say(f"  m3 {m3:.3f} +- {m3*math.log(10)*e['lm3']:.3f} Msun, m3/M {r:.3f} +- {math.sqrt(g @ cov @ g):.3f}; e2 {x[5]**2 + x[6]**2:.4f}; "
            f"line-of-sight acceleration 2cq = {alos:+.2f} +- {alos*e['q']/x[10]:.2f} km/s/yr")
        open(os.path.join(HERE, 'r1732-ground-errors-output.txt'), 'w').write('\n'.join(OUT) + '\n'); return
    if '--prep' in sys.argv:
        prep(sys.argv[2], sys.argv[3]); return
    J = json.load(open(os.path.join(HERE, 'r1732-tertiary.json')))['twin2']
    if '--forecast' in sys.argv:
        x = json.load(open(os.path.join(HERE, 'r1732-ground.json')))['best']; forecast(np.array(x))
        open(os.path.join(HERE, 'r1732-ground-forecast-output.txt'), 'w').write('\n'.join(OUT) + '\n'); return
    say(f"R1732 ground + TESS three-body light fit: 11 pair times + width ratio, {len(TG)} ground epochs "
        f"({(E.survey == 'ASAS-SN').sum()} ASAS-SN visits, {(E.survey == 'ZTF').sum()} ZTF points), {len(TS8)} sector-8 points; "
        f"timing floor {FLOOR} min, ground floors {GA}/{GZ} mag")
    E2 = [20.569679666637633, -0.3708532762481173, -0.2285351788449814, 0.17181918760511639, 398.63940316261437,
          -0.5065910595212947, -0.11706198709340288, -2.542964547141948, -0.014521886928530797]
    seeds = {'tertiary': list(J) + [1.1, 0, 0, 0, 0.28, 0.30], 'refit2': E2 + [1.1, 0, 0, 0, 0.28, 0.30]}
    res = {}
    el = list(range(9)); fF = [13, 14]
    steps = [('flat, M 1.1', el + fF), ('flat, M free', el + [9] + fF), ('flat, M and q free', el + [9, 10] + fF)]
    prev = None
    for lab, free in steps:
        names = list(seeds) + (['previous step'] if prev else [])
        starts = list(seeds.values()) + ([list(res[prev])] if prev else [])
        out = pool_fit(starts, free)
        for nm, (x, c) in zip(names, out): say(f"  {lab}, start {nm}: chi2 {c:.1f}")
        best = min(out, key=lambda o: o[1])
        res[lab] = best[0]; prev = lab; summary(best[0], lab); gaia_test(best[0])
    xb = res['flat, M and q free']; tf = el + [9, 10, 11, 12] + fF; starts = []
    for psi0 in (0, 90, 180, -90):
        for j0 in (0.5, 2.0):
            x0 = xb.copy(); x0[11] = j0; x0[12] = psi0; starts.append(x0)
    out = pool_fit(starts, tf, nfev=int(os.environ.get('TILT_NFEV', 120)))
    for x0, (x, c) in zip(starts, out): say(f"  tilted start j {x0[11]} psi {x0[12]:.0f}: chi2 {c:.1f} (j {x[11]:.2f}, psi {x[12]:.0f})")
    best = min(out, key=lambda o: o[1])
    res['tilted'] = best[0]; summary(best[0], 'tilted, all free'); gaia_test(best[0])
    kb = 'flat, M and q free'   # the tilted fit's gain on the ground is outweighed by the pair's eclipse shapes (r1732_ground_widths.py)
    json.dump({k: list(map(float, v)) for k, v in res.items()} | {'best': list(map(float, res[kb])), 'best_label': kb},
              open(os.path.join(HERE, 'r1732-ground.json'), 'w'), indent=1)
    forecast(res[kb])
    open(os.path.join(HERE, 'r1732-ground-output.txt'), 'w').write('\n'.join(OUT) + '\n')

if __name__ == '__main__':
    main()
