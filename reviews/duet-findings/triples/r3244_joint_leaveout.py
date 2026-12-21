"""R3244 (TIC 234331676): does the house's flat 142-d joint solution predict a sector pair it was not fitted to?
Objective (all at face value): the 22 cube primary times (r3244-cube-times.csv, used == 1, 0.5-min floor), the four
eclipse durations as in r3244_dr4orbit.py --t14, Gaia DR4's astrometric elements (r3244_dr4orbit.astro_terms) and the
DR4 twin-branch omega2 181.43 +- 11.03 deg, and the four secondary offsets from mid-primaries measured by
r3244_secondary.py (template, esw 0). Leave-one-pair-out: drop that pair's times, duration and offset, refit from four
starts (the joint solution and three perturbed: omega2 +-40 deg, node +-5 deg, omega1 +30 deg, m3 x0.8), 300 evaluations,
keep the best, then predict the left-out pair. Pair 1.2 + 0.27 Msun as in r3244_nbody.py.
Run from the repository root:
  python3 reviews/duet-findings/triples/r3244_joint_leaveout.py > reviews/duet-findings/triples/r3244-joint-leaveout-output.txt
Writes r3244-joint-leaveout.json next to this script."""
import os, sys, math, json, multiprocessing as mp
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import r3244_dr4orbit as D
N = D.N
D.use_t14()
T14OBS, T14ERR = N.ECI.copy(), N.ECE.copy()
cube = pd.read_csv(os.path.join(HERE, 'r3244-cube-times.csv')); cube = cube[cube.used == 1].reset_index(drop=True)
GROUPS = [(1, 2), (28, 29), (68, 69), (95, 96)]
cube['pair'] = [next(k for k, g in enumerate(GROUPS) if s in g) for s in cube.sector]
OFFS = np.array([-2.22, -2.47, -3.18, -3.88]); OFFE = np.array([0.07, 0.08, 0.04, 0.07])   # r3244-secondary-output.txt (esw 0)
SECN = [-181, -93, 37, 125]                       # one secondary per pair, between primaries n and n + 1
P0, T0, PH2 = N.P0, N.T00, 0.48533
W2D, W2E = 181.43, 11.03
tob, kind, tag = list(cube.t_cube), ['P']*len(cube), [('t', i) for i in range(len(cube))]
for k, n in enumerate(SECN):
    for kk, t in (('S', T0 + (n + PH2)*P0), ('P', T0 + n*P0), ('P', T0 + (n + 1)*P0)):
        tob.append(t); kind.append(kk); tag.append(('o', k))
order = np.argsort(tob)
N.TOB = np.array(tob)[order]; N.KIND = np.array(kind)[order]; TAG = [tag[i] for i in order]
N.ERR = np.ones(len(N.TOB))
TERR = np.array([np.hypot(cube.err_min[i], 0.5)/1440 if g == 't' else 1 for g, i in TAG])
PAIR_T = np.array([cube.pair[i] if g == 't' else i for g, i in TAG])
X0 = [8.424846120806105, -0.14620337947884454, -0.008437123422251835, 2806.0780672475858, 93.64516556280253, 142.64494038073315,
      -0.503660270167806, -0.1772891877684538, 2794.1440180985496, -0.5379605668725785, 92.00434490484804, 1.1096198667878916]


def pieces(p):
    try: m = N.model(p)
    except Exception: m = None
    if m is None or not np.all(np.isfinite(m[0])): return None
    mt, mc, _ = m
    rt = (N.TOB - mt)/TERR
    isT = np.array([g == 't' for g, _ in TAG])
    off = []
    for k in range(4):
        idx = [j for j, (g, i) in enumerate(TAG) if g == 'o' and i == k]
        s = [mt[j] for j in idx if N.KIND[j] == 'S'][0]; pp = [mt[j] for j in idx if N.KIND[j] == 'P']
        off.append((s - 0.5*(pp[0] + pp[1]))*24)
    e2 = p[6]**2 + p[7]**2; w2 = math.degrees(math.atan2(p[7], p[6])) % 360
    return dict(rt=rt[isT], pt=PAIR_T[isT], t14=np.abs(mc), off=np.array(off), astro=D.astro_terms(p),
                w2=((w2 - W2D + 180) % 360 - 180)/W2E, resid_min=((N.TOB - mt)*1440)[isT])


def F(p, drop):
    q = pieces(p)
    if q is None: return np.full(22 + 4 + 4 + 6, 1e3)
    keep = q['pt'] != drop; r = q['rt'].copy(); r[~keep] = 0
    rt14 = (T14OBS - q['t14'])/T14ERR; roff = (OFFS - q['off'])/OFFE
    if drop >= 0: rt14[drop] = 0; roff[drop] = 0
    return np.concatenate([r, rt14, roff, q['astro'], [q['w2']]])


def calibrate(x):
    """move P1 and the inner conjunction time so the model's primaries follow the 22 cube times' own line (whole span)"""
    x = list(x); isT = np.array([g == 't' for g, _ in TAG]); cyc = np.round((N.TOB[isT] - T0)/P0)
    for _ in range(4):
        m = N.model(x)
        if m is None: return x
        d = N.TOB[isT] - m[0][isT]; c = np.polyfit(cyc, d, 1)
        x[0] -= c[0]; x[3] -= np.polyval(c, round((N.EP - T0)/P0))
    return x


def starts():
    out = [list(X0)]
    for dw2, dnode, dw1, fm in ((40, 5, 30, 0.8), (-40, -5, -30, 1.0), (0, 0, 60, 1.25)):
        x = list(X0); e2 = x[6]**2 + x[7]**2; w2 = math.atan2(x[7], x[6]) + math.radians(dw2)
        x[6], x[7] = math.sqrt(e2)*math.cos(w2), math.sqrt(e2)*math.sin(w2)
        e1 = x[1]**2 + x[2]**2; w1 = math.atan2(x[2], x[1]) + math.radians(dw1)
        x[1], x[2] = math.sqrt(e1)*math.cos(w1), math.sqrt(e1)*math.sin(w1)
        x[11] += dnode; x[9] += math.log10(fm)
        out.append(calibrate(x))
    return out


def job(a):
    drop, x = a
    r = least_squares(F, np.clip(x, np.array(N.LO) + 1e-9, np.array(N.HI) - 1e-9), args=(drop,), bounds=(N.LO, N.HI), x_scale=N.XS, max_nfev=300)
    return drop, list(r.x), float(np.sum(r.fun**2))


if __name__ == '__main__':
    q = pieces(X0)
    print(f'House joint solution (refine.json best) on these blocks: times {np.sum(q["rt"]**2):.1f}/22, '
          f'T14 {np.sum(((T14OBS - q["t14"])/T14ERR)**2):.1f}/4, offsets {np.sum(((OFFS - q["off"])/OFFE)**2):.1f}/4 '
          f'(model {" ".join(f"{v:+.2f}" for v in q["off"])} h), astro {np.sum(q["astro"]**2):.1f}/5, omega2 pull {q["w2"]:+.1f}')
    jobs = [(d, x) for d in (-1, 0, 1, 2, 3) for x in starts()]
    with mp.Pool(os.cpu_count()) as pool: res = pool.map(job, jobs)
    out = {}
    for d in (-1, 0, 1, 2, 3):
        best = min([r for r in res if r[0] == d], key=lambda r: r[2]); x = best[1]; q = pieces(x)
        e1 = x[1]**2 + x[2]**2; w1 = math.degrees(math.atan2(x[2], x[1])); m3 = 10**x[9]
        line = (f'{"all pairs" if d < 0 else "without " + "-".join(map(str, GROUPS[d])):>16}: fitted chi2 {best[2]:6.1f}; '
                f'P2 {x[5]:.2f} e1 {e1:.4f} w1 {w1:+.0f} m3 {m3:.3f} omega2 {math.degrees(math.atan2(x[7], x[6])) % 360:.0f} '
                f'i2 {x[10]:.1f} node {x[11]:+.1f}')
        rec = dict(drop=d, x=x, chi2=best[2])
        if d >= 0:
            m = q['pt'] == d; rm = q['resid_min'][m]
            line += (f'\n{"":>18}predicted pair: times chi2 {np.sum(q["rt"][m]**2):.1f}/{m.sum()}, O-C {" ".join(f"{v:+.1f}" for v in rm)} min; '
                     f'T14 {q["t14"][d]:.2f} h (obs {T14OBS[d]:.2f}); offset {q["off"][d]:+.2f} h (obs {OFFS[d]:+.2f} +- {OFFE[d]:.2f})')
            rec.update(pred_chi2=float(np.sum(q['rt'][m]**2)), pred_oc_min=list(rm), pred_off_h=float(q['off'][d]), pred_t14_h=float(q['t14'][d]))
        print(line, flush=True); out[str(d)] = rec
    json.dump(out, open(os.path.join(HERE, 'r3244-joint-leaveout.json'), 'w'), indent=1)
