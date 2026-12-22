"""R2347: does the fourth star move the eclipse seasons of 1890-2100?

eclipse_seasons.py runs R2347's three-body solution alone. Here the fourth star of r2347_astrometry_joint.py is added
as a real body and the same seasons are read off. Its period, mass and sky inclination come from that fit's rows
(P4 9, 11 and 16 yr, cos i +0.28, +0.47 and +0.47; m4 set so that its orbit gives the fitted light-travel amplitude
B for the triple's own mass, 2.69 Msun); its orbit is circular, phased so the
triple's light-travel delay is B cos(2 pi (t - tc)/P4) as fitted. What the data leave free is the fourth orbit's node
measured from the triple's (the eclipses fix the pair's and the third star's nodes only against each other, and Gaia's
node only on the sky) and the sense of its sky inclination against REBOUND's frame, so both are scanned: node
difference 0-330 deg in 30-deg steps, cos i of either sign (24 orientations per period). Each run starts from that
row's own triple (its first 12 parameters, pair 1.1 + 1.3 Msun as in eclipse_seasons.py), integrates IAS15 from
BTJD 2800 back to 1890 and on to 2100, and every 20 d takes the pair's osculating orbit about its own centre; a primary
(secondary) eclipse needs |cos i| (1 - e^2)/(1 +- e sin w) below r1 + r2 = 0.0902.
Reported per period: the triple alone, then over the 24 orientations the spread of the start (and end) of the season
before 2018 and of the next one, the fourth orbit's inclination to the third star's, and how far the third star's
orbital pole moves over 1890-2100.
Run from the repository root:  python3 reviews/duet-findings/triples/r2347_quadruple.py > reviews/duet-findings/triples/r2347-quadruple-output.txt
Writes r2347-quadruple.csv (one row per period and orientation). Needs numpy, pandas, rebound."""
import os, sys, json, math, multiprocessing as mp
import numpy as np, pandas as pd, rebound
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.argv = [sys.argv[0]]
import r2347_nbody as N
BUILD3 = N.build


class E:
    """the helpers of eclipse_seasons.py (copied: importing it loads the R3241 and R3244 models, which reset r2347_nbody)"""
    Y0, Y1, STEP = 1890.0, 2100.0, 20.0

    @staticmethod
    def btjd(y): return (y - 2014.94)*365.25

    @staticmethod
    def year(t): return 2014.94 + t/365.25

    @staticmethod
    def visible(tr, r12):
        t, ci, e, w = tr.T
        q = np.abs(ci)*(1 - e*e)
        return t, ci, q/(1 + e*np.sin(w)) < r12, q/(1 - e*np.sin(w)) < r12

    @staticmethod
    def windows(t, v):
        out = []; on = None
        for k in range(len(t)):
            if v[k] and on is None: on = t[k]
            if not v[k] and on is not None: out.append((E.year(on), E.year(t[k - 1]))); on = None
        if on is not None: out.append((E.year(on), E.year(t[-1])))
        return out

    @staticmethod
    def fmt(w):
        return ', '.join(f'{a:.1f}-{b:.1f}' for a, b in w) if w else 'none'


M1, M2, R12 = 1.1, 1.3, 0.0902
YR = 365.25
ROWS = {o['P4']: o for o in json.load(open(os.path.join(HERE, 'r2347-astrometry-joint.json')))}
PERIODS = (9.0, 11.0, 16.0)
DOMS = np.arange(0, 360, 30)


def build4(x, P4, m4, B, tc, ci, dOm):
    N.M1, N.M2 = M1, M2
    sim = BUILD3(x)
    if sim is None: return None
    if m4 is None: return sim
    o3 = sim.particles[2].orbit(primary=sim.particles[0])   # only for its node
    inc = math.acos(ci)
    # phase: triple's delay -z_trip/C = (m4/Mq) z4/C = B cos(2 pi (t - tc)/P4)/1440 days, z4 = a sin(inc) sin(u)
    u = (math.pi/2 if B > 0 else -math.pi/2) + 2*math.pi*(N.EP - TC_BTJD[0])/(P4*YR)
    sim.add(m=m4, P=P4*YR, e=0.0, inc=inc, Omega=o3.Omega + math.radians(dOm), omega=0.0, f=u,
            primary=None)
    sim.move_to_com()
    return sim


TC_BTJD = [0.0]


def m4_for(B, P4, ci, lm3):
    """the fourth mass whose orbit gives the triple a light-travel amplitude |B| minutes at this sky inclination"""
    mt = M1 + M2 + 10**lm3; si = math.sqrt(1 - ci*ci); m = 0.5
    for _ in range(200):
        a = (N.G*(mt + m)*(P4*YR/(2*math.pi))**2)**(1/3)
        m = abs(B)/1440*N.C*(mt + m)/(a*si)
    return m


def pole(sim, a, b):
    """unit angular-momentum vector of particle b about a (relative orbit)"""
    pa, pb = sim.particles[a], sim.particles[b]
    r = np.array([pb.x - pa.x, pb.y - pa.y, pb.z - pa.z]); v = np.array([pb.vx - pa.vx, pb.vy - pa.vy, pb.vz - pa.vz])
    h = np.cross(r, v); return h/np.linalg.norm(h)


def pole3(sim):
    """third star about the pair's centre"""
    p0, p1, p2 = sim.particles[0], sim.particles[1], sim.particles[2]
    mc = p0.m + p1.m
    c = np.array([(p0.m*p0.x + p1.m*p1.x), (p0.m*p0.y + p1.m*p1.y), (p0.m*p0.z + p1.m*p1.z)])/mc
    cv = np.array([(p0.m*p0.vx + p1.m*p1.vx), (p0.m*p0.vy + p1.m*p1.vy), (p0.m*p0.vz + p1.m*p1.vz)])/mc
    r = np.array([p2.x, p2.y, p2.z]) - c; v = np.array([p2.vx, p2.vy, p2.vz]) - cv
    h = np.cross(r, v); return h/np.linalg.norm(h)


def pole4(sim):
    ps = sim.particles; m = sum(ps[k].m for k in range(3))
    c = sum(np.array([ps[k].x, ps[k].y, ps[k].z])*ps[k].m for k in range(3))/m
    cv = sum(np.array([ps[k].vx, ps[k].vy, ps[k].vz])*ps[k].m for k in range(3))/m
    r = np.array([ps[3].x, ps[3].y, ps[3].z]) - c; v = np.array([ps[3].vx, ps[3].vy, ps[3].vz]) - cv
    h = np.cross(r, v); return h/np.linalg.norm(h)


def ang(a, b): return math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(a, b))))))


def track(args):
    P4, m4, B, tc, ci, dOm = args
    x = ROWS[P4]['p'][:12]
    TC_BTJD[0] = tc
    out = []; poles3 = {}; mut = None
    for direction in (-1, 1):
        sim = build4(x, P4, m4, B, tc, ci, dOm)
        if sim is None: return None
        if m4 is not None and direction > 0: mut = ang(pole3(sim), pole4(sim))
        ts = np.arange(N.EP, E.btjd(E.Y0), -E.STEP) if direction < 0 else np.arange(N.EP + E.STEP, E.btjd(E.Y1), E.STEP)
        if direction < 0: sim.dt = -0.01
        for t in ts:
            sim.integrate(t, exact_finish_time=1)
            o = sim.particles[1].orbit(primary=sim.particles[0])
            out.append((t, math.cos(o.inc), o.e, o.omega))
        poles3[direction] = pole3(sim)
    out.sort(); tr = np.array(out)
    t, cia, vp, vs = E.visible(tr, R12)
    wp = [w for w in E.windows(t, vp) if w[1] - w[0] > 1.0]
    before = [w for w in wp if w[0] < 2010]; after = [w for w in wp if w[0] > 2030]
    return dict(P4=P4, m4=m4 if m4 else 0.0, ci4=ci if m4 else np.nan, dOmega=dOm if m4 is not None else np.nan,
                mutual_34=mut if mut is not None else np.nan,
                pole3_move_deg=ang(poles3[-1], poles3[1]),
                prev_start=before[-1][0] if before else np.nan, prev_end=before[-1][1] if before else np.nan,
                next_start=after[0][0] if after else np.nan, next_end=after[0][1] if after else np.nan,
                cosi_max=float(np.abs(cia).max()), frac=float(np.mean(vp | vs)),
                seasons=E.fmt(wp))


def main():
    jobs = []
    for P4 in PERIODS:
        r = ROWS[P4]; ci, B, tc = r['p'][17], r['p'][15], r['p'][16]; m4 = m4_for(B, P4, ci, r['p'][9])
        jobs.append((P4, None, B, tc, ci, 0.0))
        for s in (1, -1):
            for d in DOMS: jobs.append((P4, m4, B, tc, s*ci, float(d)))
    with mp.Pool(4) as pool: res = pool.map(track, jobs)
    df = pd.DataFrame([r for r in res if r])
    df.to_csv(os.path.join(HERE, 'r2347-quadruple.csv'), index=False)
    print('R2347 eclipse seasons 1890-2100 with the fourth star as a body (primary seasons longer than a year)')
    for P4 in PERIODS:
        r = ROWS[P4]; d = df[df.P4 == P4]; base = d[d.m4 == 0].iloc[0]; q = d[d.m4 > 0]
        print(f'\nP4 {P4:.0f} yr, m4 {m4_for(r["p"][15], P4, r["p"][17], r["p"][9]):.2f} Msun, cos i {r["p"][17]:+.3f} (row chi2 {r["total"]:.1f}):')
        print(f'  triple alone: {base.seasons}; |cos i| up to {base.cosi_max:.3f}; third star\'s pole moves {base.pole3_move_deg:.1f} deg over 1890-2100')
        for s, lab in ((1, 'cos i as fitted'), (-1, 'cos i other sign')):
            g = q[np.sign(q.ci4) == s]
            print(f'  {lab}: mutual (third, fourth) {g.mutual_34.min():.0f}-{g.mutual_34.max():.0f} deg; '
                  f'third star\'s pole moves {g.pole3_move_deg.min():.1f}-{g.pole3_move_deg.max():.1f} deg')
            print(f'     season before 2018 starts {g.prev_start.min():.1f}-{g.prev_start.max():.1f} (alone {base.prev_start:.1f}), '
                  f'next starts {g.next_start.min():.1f}-{g.next_start.max():.1f} (alone {base.next_start:.1f}), '
                  f'next ends {g.next_end.min():.1f}-{g.next_end.max():.1f} (alone {base.next_end:.1f})')
        for _, g in q.iterrows():
            print(f'    dOmega {g.dOmega:5.0f}  cos i {g.ci4:+.3f}  mutual {g.mutual_34:5.1f}  pole3 {g.pole3_move_deg:5.1f}  {g.seasons}')


if __name__ == '__main__':
    main()
