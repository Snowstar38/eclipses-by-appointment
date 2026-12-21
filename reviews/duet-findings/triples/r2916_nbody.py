"""R2916 (TIC 409899510, 3.2766 d): does Gaia DR4's astrometric outer orbit (P2 124.52 +- 0.28 d, e2 0.42 +- 0.15,
omega 54 +- 16 deg, periastron BTJD 930.2 +- 5.3, a0 0.198 mas at parallax 1.625 mas; triples/dr4-additions-outer-orbits.csv)
tilt the pair as fast as its eclipses grow, and move its eclipse times as observed?
Newtonian three-body integration (rebound IAS15), observer on +z, light travel of the pair's centre of mass included.
Inner pair circular (secondary at phase 0.49979), masses assumed 1.0 + 1.0 Msun (two near-equal eclipses; Gaia G 13.07 at
615 pc gives M_G about 3.8-4.1 for the system, two solar-type stars); tertiary mass free.
Free: inner period P1, time of the primary conjunction nearest BTJD 3000 (t0), inner inclination i1 and node Omega1 (on the
sky, relative to the outer node), m3, rho = (R1+R2)/a1; with --free-outer also P2, e2, omega2, Tp under DR4's Gaussian
priors.  The outer inclination is held at DR4's 108 deg; mirroring the whole system on the sky (i -> 180 - i, Omega ->
180 - Omega) leaves times and durations unchanged, and Omega1 is free, so only the astrometric branch (omega or omega + 180,
the sign of the line-of-sight motion) is a real choice: both are fitted.
Data: per-eclipse mid-times of r2916-times.csv (sectors 34-111, cube photometry; errors with a 0.3-min floor); per-sector
T14 of r2916-band.csv (11 values, primaries of sectors 8-111 and secondaries of 34-111; errors floored at 0.03 h),
modelled as (P1/pi) sqrt(rho^2 - cos^2 i1(t)) with i1(t) the instantaneous inner inclination to the sky; and DR4's
photocentre size, a0 = a2 (m3/M123 - beta) with beta = m3^4/(m3^4 + 2) the tertiary's light share, as one more datum
(+-0.014 mas).
With --trap the model durations are the trapezoid T14 that r2916_band.py's fit would report for that chord (r2916_trap.py's
table, by rho, cos i/rho and cadence), so they are measured as the data are; outputs then carry -trap in their names.
pip install rebound numpy scipy pandas.  python3 r2916_nbody.py [--free-outer] [--trap] [--checks: reuse the saved fits, rerun only the checks] -> r2916-nbody-output.txt, r2916-nbody.json"""
import math, json, os, sys, multiprocessing as mp
import numpy as np, pandas as pd, rebound
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
C = 173.1446326846693; G = 2.959122082855911e-4; TREF = 3000.0; M1 = M2 = 1.0
o = pd.read_csv(os.path.join(HERE, 'dr4-additions-outer-orbits.csv')).set_index('row_id').loc['R2916']
P2D, EP2, E2D, EE2, W2D, EW2 = o.period, o.period_error, o.eccentricity, o.eccentricity_error, o.arg_periastron, o.arg_periastron_error
TPD, ETP = o.t_periastron + 936.875, o.t_periastron_error; I2 = math.radians(o.inclination); A0, EA0, PLX = o.semi_major_axis, 0.014, o.parallax
ev = pd.read_csv(os.path.join(HERE, 'r2916-times.csv')).sort_values('t_obs').reset_index(drop=True)
TOB = ev.t_obs.values; KIND = ev.kind.values; ERR = np.hypot(ev.err_min.values, 0.3) / 1440
P0 = 3.276626795; T00 = 3718.520767; PH2 = 0.4997922
CYC = np.where(KIND == 'P', np.round((TOB - T00) / P0), np.round((TOB - T00 - PH2 * P0) / P0))
b = pd.read_csv(os.path.join(HERE, 'r2916-band.csv')); b = b[(b.sector > 8) | (b.kind == 'P')]
YT = b.year.values; TT = b.T14_h.values / 24; ET = np.maximum(b.err_T14.values, 0.03) / 24
TT_BT = (YT - 2014.0) * 365.25 + 2456658.5 - 2457000   # decimal year -> BTJD (sector mid-times)
TRAP = '--trap' in sys.argv
CADI = np.where(b.sector.values <= 26, 0, np.where(b.sector.values <= 55, 1, 2))
if TRAP:
    sys.path.insert(0, HERE); import r2916_trap; TRAPT14 = r2916_trap.interpolator()
OUT = []
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)


def unpack(p, free_outer):
    P1, t0, i1, O1, m3, rho = p[:6]
    P2, e2, w2, Tp = (p[6:10] if free_outer else (P2D, E2D, W2D, TPD))
    return P1, t0, i1, O1, m3, rho, P2, e2, w2, Tp


def build(p, free_outer, branch):
    P1, t0, i1, O1, m3, rho, P2, e2, w2, Tp = unpack(p, free_outer)
    sim = rebound.Simulation(); sim.G = G; sim.integrator = 'ias15'
    sim.add(m=M1)
    # inner: circular, star 2 nearest the observer (+z) at t0: argument of latitude 90 deg; started at t0, carried to TREF below
    sim.add(m=M2, P=P1, e=0.0, inc=i1, Omega=O1, omega=0.0, f=math.pi / 2)
    wt = math.radians(w2) + (math.pi if branch == 0 else 0.0)   # branch 0: tertiary opposite the photocentre (published omega)
    M = 2 * math.pi * (t0 - Tp) / P2
    sim.add(m=m3, P=P2, e=e2, inc=I2, Omega=0.0, omega=wt, M=M)
    sim.move_to_com(); sim.t = t0
    return sim


def conj(sim, kind):
    """one Newton step to the minimum of the inner pair's sky separation, with which star is in front"""
    p1, p2 = sim.particles[0], sim.particles[1]
    x, y = p2.x - p1.x, p2.y - p1.y; vx, vy = p2.vx - p1.vx, p2.vy - p1.vy
    r3 = ((p2.x - p1.x) ** 2 + (p2.y - p1.y) ** 2 + (p2.z - p1.z) ** 2) ** 1.5; mu = G * (M1 + M2)
    ax, ay = -mu * x / r3, -mu * y / r3
    g = x * vx + y * vy; gd = vx * vx + vy * vy + x * ax + y * ay
    return -g / gd


def model(p, free_outer, branch):
    P1, t0, i1, O1, m3, *_ = unpack(p, free_outer)
    tp = t0 + (np.where(KIND == 'P', CYC, CYC + 0.5) - np.round((t0 - T00) / P0)) * P1
    order = np.argsort(tp); out = np.zeros(len(tp)); ci = {}
    for direction in (1, -1):
        sim = build(p, free_outer, branch)
        idx = [k for k in order if (tp[k] >= t0) == (direction == 1)]
        tq = TT_BT[(TT_BT >= t0) == (direction == 1)]
        if direction == -1: idx = idx[::-1]; tq = np.sort(tq)[::-1]; sim.dt = -0.01
        jobs = sorted([(tp[k], 'e', k) for k in idx] + [(t, 'd', t) for t in tq], key=lambda a: a[0], reverse=(direction == -1))
        for t, what, k in jobs:
            sim.integrate(t)
            if what == 'd':
                p1, p2 = sim.particles[0], sim.particles[1]
                hx = (p2.y - p1.y) * (p2.vz - p1.vz) - (p2.z - p1.z) * (p2.vy - p1.vy)
                hy = (p2.z - p1.z) * (p2.vx - p1.vx) - (p2.x - p1.x) * (p2.vz - p1.vz)
                hz = (p2.x - p1.x) * (p2.vy - p1.vy) - (p2.y - p1.y) * (p2.vx - p1.vx)
                ci[round(float(k), 3)] = hz / math.sqrt(hx * hx + hy * hy + hz * hz); continue
            dt = conj(sim, KIND[k])
            for _ in range(2):
                sim.integrate(sim.t + dt); dt = conj(sim, KIND[k])
            tc = sim.t + dt
            zc = (sim.particles[0].z * M1 + sim.particles[1].z * M2) / (M1 + M2)
            out[k] = tc - zc / C
    cosi = np.array([ci[round(float(t), 3)] for t in TT_BT])
    return out, cosi


USE = {'times': 1.0, 'T14': 1.0, 'a0': 1.0}


def resid(p, free_outer, branch):
    P1, t0, i1, O1, m3, rho, P2, e2, w2, Tp = unpack(p, free_outer)
    try: tm, cosi = model(p, free_outer, branch)
    except Exception: return np.full(len(TOB) + len(TT) + 1 + 4 * free_outer, 1e3)
    rt = (tm - TOB) / ERR
    T14 = TRAPT14(P1, rho, cosi, CADI) if TRAP else P1 / np.pi * np.sqrt(np.clip(rho ** 2 - cosi ** 2, 0, None)); rd = (T14 - TT) / ET
    Mt = M1 + M2 + m3; a2 = (G * Mt * (P2 / (2 * np.pi)) ** 2) ** (1 / 3); beta = m3 ** 4 / (m3 ** 4 + M1 ** 4 + M2 ** 4)
    ra = [(a2 * (m3 / Mt - beta) * PLX - A0) / EA0]
    pr = [(P2 - P2D) / EP2, (e2 - E2D) / EE2, (w2 - W2D) / EW2, (Tp - TPD) / ETP] if free_outer else []
    return np.concatenate([rt * USE['times'], rd * USE['T14'], np.array(ra) * USE['a0'], pr])


def fit(args):
    p0, free_outer, branch = args
    lo = [3.2760, T00 - 0.05 - 0, 0.5, -10, 0.02, 0.05] + ([120, 0.0, -120, TPD - 40] if free_outer else [])
    hi = [3.2772, T00 + 0.05, 2.65, 10, 3.0, 0.3] + ([129, 0.9, 230, TPD + 40] if free_outer else [])
    try:
        r = least_squares(resid, p0, args=(free_outer, branch), bounds=(lo, hi), x_scale='jac', max_nfev=250, diff_step=1e-7)
        return r.x.tolist(), float(np.sum(r.fun ** 2)), branch
    except Exception as e:
        return None, 1e99, branch


if __name__ == '__main__':
    free_outer = '--free-outer' in sys.argv
    tag = ('-free' if free_outer else '') + ('-trap' if TRAP else '')
    # line-only reference: the pair alone (m3 -> tiny)
    starts = []
    rng = np.random.default_rng(7)
    for branch in (0, 1):
        for O1 in np.radians(np.arange(0, 360, 30)):
            for i1 in np.radians((84.0, 96.0)):
                for m3 in (0.3, 0.7):
                    p = [P0, T00, i1, O1, m3, 0.135] + ([P2D, E2D, W2D, TPD] if free_outer else [])
                    starts.append((p, free_outer, branch))
    if '--checks' in sys.argv:
        J = json.load(open(os.path.join(HERE, f'r2916-nbody{tag}.json'))); res = [tuple(r) for r in J['top']]; starts = []
    else:
        with mp.Pool(os.cpu_count()) as pool: res = pool.map(fit, starts)
        res = [r for r in res if r[0] is not None]; res.sort(key=lambda r: r[1])
    n = len(TOB) + len(TT) + 1
    say(f'R2916 three-body fits with DR4 outer orbit ({"P2, e2, omega2, Tp free under DR4 priors" if free_outer else "outer orbit held at DR4"}); '
        f'{len(TOB)} times, {len(TT)} T14, 1 photocentre size; {len(starts)} starts')
    for branch in (0, 1):
        rb = [r for r in res if r[2] == branch][:3]
        for x, c2, _ in rb:
            r = resid(np.array(x), free_outer, branch); nt = len(TOB)
            P1, t0, i1, O1, m3, rho, P2, e2, w2, Tp = unpack(x, free_outer)
            cj = math.cos(i1) * math.cos(I2) + math.sin(i1) * math.sin(I2) * math.cos(O1)
            say(f'  branch {"published" if branch == 0 else "flipped"}: chi2 {c2:.1f} (times {np.sum(r[:nt]**2):.1f} for {nt}, T14 {np.sum(r[nt:nt+len(TT)]**2):.1f} '
                f'for {len(TT)}, a0 {r[nt+len(TT)]**2:.1f}) | m3 {m3:.3f} Msun, i1 {math.degrees(i1):.2f} deg, Omega1 {math.degrees(O1) % 360:.1f} deg, '
                f'mutual {math.degrees(math.acos(max(-1, min(1, cj)))):.1f} deg, rho {rho:.4f}, P1 {P1:.7f}' + (f', P2 {P2:.2f} e2 {e2:.3f} w2 {w2:.1f} Tp {Tp:.1f}' if free_outer else ''))
    best = res[0]
    if '--checks' not in sys.argv: json.dump(dict(x=best[0], chi2=best[1], branch=best[2], free_outer=free_outer, top=[(r[0], r[1], r[2]) for b_ in (0, 1) for r in [q for q in res if q[2] == b_][:5]]),
              open(os.path.join(HERE, f'r2916-nbody{tag}.json'), 'w'), indent=1)
    # checks: the pair alone (a line), m3 from the photocentre alone, and the best fit refitted without each data set
    X = np.column_stack([np.ones_like(TOB), np.where(KIND == 'P', CYC, CYC + PH2)]); w = 1 / ERR
    c, *_ = np.linalg.lstsq(X * w[:, None], TOB * w, rcond=None); say(f'  pair alone (a line through the {len(TOB)} times): chi2 {np.sum(((X @ c - TOB) * w) ** 2):.1f}')
    from scipy.optimize import brentq
    def a0m(m3):
        Mt = M1 + M2 + m3; a2 = (G * Mt * (P2D / (2 * np.pi)) ** 2) ** (1 / 3); return a2 * (m3 / Mt - m3 ** 4 / (m3 ** 4 + 2)) * PLX
    mg = np.linspace(0.02, 1.5, 1481); ag = np.array([a0m(m) for m in mg]); ok = np.abs(ag - A0) < EA0
    say(f'  m3 from DR4 a0 alone (+-1 sigma): {mg[ok].min():.2f}-{mg[ok].max():.2f} Msun' + (f' (best {mg[np.argmin(np.abs(ag - A0))]:.2f}); largest a0 any m3 gives: {ag.max():.3f} mas at {mg[np.argmax(ag)]:.2f}' ))
    for drop in ('a0', 'T14', 'times'):
        USE.update({'times': 1.0, 'T14': 1.0, 'a0': 1.0}); USE[drop] = 0.0
        x, c2, br = fit((best[0], free_outer, best[2])); r = resid(np.array(x), free_outer, br); USE[drop] = 1.0; rf = resid(np.array(x), free_outer, br)
        P1, t0, i1, O1, m3, rho, *_ = unpack(x, free_outer); nt = len(TOB)
        say(f'  without {drop}: m3 {m3:.3f} Msun, i1 {math.degrees(i1):.2f}, Omega1 {math.degrees(O1) % 360:.1f}, rho {rho:.4f}; '
            f'times {np.sum(rf[:nt]**2):.1f}, T14 {np.sum(rf[nt:nt+len(TT)]**2):.1f}, a0 {rf[nt+len(TT)]**2:.1f}')
    USE.update({'times': 1.0, 'T14': 1.0, 'a0': 1.0})
    # forecast of T14 and the cos i run from the best fit
    xb = np.array(best[0]); P1, t0, i1, O1, m3, rho, *_ = unpack(xb, free_outer)
    keep = TT_BT.copy(); globals()['TT_BT'] = np.array([1500., 2230., 2975., 3704., 4060., 4400., 4800., 5170., 5530., 5900., 6630.])
    _, ci = model(xb, free_outer, best[2]); globals()['TT_BT'] = keep
    say('  best-fit |cos i1| and T14 (h): ' + ', '.join(f'{2014 + (t + 2457000 - 2456658.5) / 365.25:.1f}: {abs(c):.4f} / '
        f'{(TRAPT14(P1, rho, [c], [2])[0] if TRAP else P1 / np.pi * np.sqrt(max(rho ** 2 - c ** 2, 0))) * 24:.2f}' for t, c in zip([1500., 2230., 2975., 3704., 4060., 4400., 4800., 5170., 5530., 5900., 6630.], ci)))
    open(os.path.join(HERE, f'r2916-nbody{tag}-output.txt'), 'w').write('\n'.join(OUT) + '\n')
