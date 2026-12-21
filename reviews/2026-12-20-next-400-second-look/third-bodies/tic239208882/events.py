"""TIC 239208882 (17.1 d, e ~ 0.25-0.3): eclipse times, depths, durations and orbit geometry per TESS sector, from one
physical eclipse model, separately for each of three photometric products (QLP SAP, TESS-SPOC SAP, own FFI-cube
aperture photometry; windows.csv from extract.py), so that every number has two independent checks.

Model: two limb-darkened spheres (linear law, u = 0.5 hot star, 0.5 cool star) on a Keplerian orbit; occulted flux
integrated over 300 annuli; exposure averaged over 5 sub-steps (600 s in s46/s49, 200 s in s72).
Shared over sectors: r1 = R1/a, r2 = R2/a, surface-brightness ratio J. Per sector: cos i, e cos w, e sin w.
Per eclipse: its own mid-time (conjunction time) and a linear baseline solved exactly inside the fit; all cadences are
used whatever their flag (the s72 primary lies in flagged cadences), with one 4-sigma clip against the first fit.
Each sector's e cos w is tied to its measured secondary phase ((S - P)/(P' - P) in s46 and s49, (S' - P)/(S' - S) in s72)
through the exact Keplerian conjunction times. The partial secondary at the end of s49 (ingress only) is timed with the
sector's shape and a constant baseline and is flagged 'partial'.
Depth and T14 per eclipse are those of the fitted model at that sector's geometry (T14 = first to last contact);
their errors come from the covariance by finite differences. A free-shape check is in events-trapezoid columns
(depth_trap, T14_trap: a trapezoid fitted to each full eclipse alone).
Run from the repository root:  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic239208882/events.py
Writes events.csv (all products), epochs.csv, model-best.json and events-output.txt beside this script."""
import os, sys, math, json
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
P = 17.10; U1, U2 = 0.5, 0.5; SECT = [46, 49, 72]; CAD = {46: 600/86400, 49: 600/86400, 72: 200/86400}
NSUB = 5; RG = (np.arange(300) + 0.5)/300; HALF = 0.45
OUT = []


def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)


def blocked(rs, rc, d, u):
    r = RG[None, :]*rs; d = np.asarray(d)[:, None]
    I = 1 - u*(1 - np.sqrt(np.clip(1 - (r/rs)**2, 0, 1)))
    with np.errstate(divide='ignore', invalid='ignore'):
        c = (r**2 + d**2 - rc**2)/(2*r*np.maximum(d, 1e-12))
    frac = np.where(d < 1e-9, (r < rc).astype(float), np.arccos(np.clip(c, -1, 1))/np.pi)
    w = I*r
    return (frac*w).sum(1)/w.sum(1)


def kepler(M, e):
    E = M + e*np.sin(M)
    for _ in range(30): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    return E


def mean_anom(nu, e):
    E = 2*math.atan2(math.sqrt(1 - e)*math.sin(nu/2), math.sqrt(1 + e)*math.cos(nu/2)); return E - e*math.sin(E)


def sep(dt, kind, ci, ecw, esw):
    """sky separation (units of a), dt days from the conjunction; primary = cool star (2) in front of star 1"""
    e = math.hypot(ecw, esw); w = math.atan2(esw, ecw)
    nuc = math.pi/2 - w if kind == 'P' else 3*math.pi/2 - w
    E = kepler(mean_anom(nuc, e) + 2*math.pi*np.asarray(dt)/P, e); nu = 2*np.arctan2(np.sqrt(1 + e)*np.sin(E/2), np.sqrt(1 - e)*np.cos(E/2))
    r = (1 - e**2)/(1 + e*np.cos(nu)); return np.hypot(r*np.cos(nu + w), r*np.sin(nu + w)*ci)


def flux(dt, kind, ci, ecw, esw, r1, r2, J, cad):
    sub = (np.arange(NSUB) - (NSUB - 1)/2)/NSUB*cad
    dd = sep((np.asarray(dt)[:, None] + sub[None, :]).ravel(), kind, ci, ecw, esw)
    F1, F2 = 1.0, J*(r2/r1)**2
    lost = F1*blocked(r1, r2, dd, U1) if kind == 'P' else F2*blocked(r2, r1, dd, U2)
    return (1 - lost/(F1 + F2)).reshape(len(dt), NSUB).mean(1)


def interval_phase(ecw, esw):
    e = math.hypot(ecw, esw); w = math.atan2(esw, ecw)
    return ((mean_anom(3*math.pi/2 - w, e) - mean_anom(math.pi/2 - w, e)) % (2*math.pi))/(2*math.pi)


def contacts(kind, ci, ecw, esw, r1, r2):
    """depth (model minimum, unsmeared) and T14 (h) of the model eclipse"""
    dt = np.linspace(-0.3, 0.3, 6001); d = sep(dt, kind, ci, ecw, esw); inn = d < r1 + r2
    T14 = (dt[inn].max() - dt[inn].min())*24 if inn.any() else 0.0
    F1, F2 = 1.0, J_GLOBAL[0]*(r2/r1)**2; dm = np.array([d.min()])
    lost = F1*blocked(r1, r2, dm, U1) if kind == 'P' else F2*blocked(r2, r1, dm, U2)
    return 1e3*float(lost[0])/(F1 + F2), T14


J_GLOBAL = [0.05]


def measured_phase(ev, tcs, s):
    t = {(e['kind'], e['cycle']): tcs[j] for j, e in enumerate(ev) if e['sector'] == s and not e['partial']}
    if s == 46: return (t[('S', 0)] - t[('P', 0)])/(t[('P', 1)] - t[('P', 0)])
    if s == 49: return (t[('S', 5)] - t[('P', 5)])/(t[('P', 6)] - t[('P', 5)])
    return (t[('S', 42)] - t[('P', 42)])/(t[('S', 42)] - t[('S', 41)])


SIGPH = 0.5/1440/P


def model_event(e, tc, geo, r1, r2, J):
    m = flux(e['t'] - tc, e['kind'], *geo, r1, r2, J, CAD[e['sector']])
    dt = e['t'] - e['tc0']
    A = np.c_[m, m*dt] if not e['partial'] else m[:, None]
    c = np.linalg.lstsq(A, e['y'], rcond=None)[0]
    return A @ c, c


def resid(p, ev, sig):
    r1, r2, J = p[:3]; geo = np.reshape(p[3:12], (3, 3)); tcs = p[12:]
    out = [np.array([(measured_phase(ev, tcs, s) - interval_phase(geo[k, 1], geo[k, 2]))/SIGPH for k, s in enumerate(SECT)])]
    for j, e in enumerate(ev):
        out.append((e['y'] - model_event(e, tcs[j], geo[SECT.index(e['sector'])], r1, r2, J)[0])/sig[j])
    return np.concatenate(out)


def trap_fit(t, y, tc, T14, dep):
    """free trapezoid (centre, depth, T14, T12 fraction) with a linear baseline: free-shape check"""
    def tr(x, T, fr):
        h = T/2; ing = np.clip(fr, 0.02, 0.5)*T; return np.clip((h - np.abs(x))/ing, 0, 1)
    def rr(q):
        m = 1 - q[1]*tr(t - q[0], q[2], q[3]); A = np.c_[np.ones(len(t)), t - tc]
        return y - m*(A @ np.linalg.lstsq(A*m[:, None], y, rcond=None)[0])
    r = least_squares(rr, [tc, dep, T14, 0.25], x_scale=[1e-3, 1e-3, 1e-2, 0.05], bounds=([tc - 0.1, 0, 0.03, 0.02], [tc + 0.1, 0.3, 0.5, 0.5]))
    try: err = np.sqrt(np.diag(np.linalg.pinv(r.jac.T @ r.jac))*np.sum(r.fun**2)/(len(t) - 6))
    except Exception: err = np.full(4, np.nan)
    return r.x, err


def load(prod):
    W = pd.read_csv(os.path.join(HERE, 'windows.csv')); W = W[W['product'] == prod]; ev = []
    for (n, k), d in W.groupby(['cycle', 'kind']):
        t, y = d.btjd.values, d.flux.values; tc = t[np.argmin(pd.Series(y).rolling(9, center=True, min_periods=3).median().values)] if k == 'P' else None
        s = int(d.sector.iloc[0])
        if k == 'S': tc = {0: 2561.669, 1: None, 5: 2647.249, 6: 2664.36, 41: 3262.987, 42: 3280.09}[n]
        if tc is None: continue
        partial = (k, n) == ('S', 6)
        w = np.abs(t - tc) < HALF
        ev.append(dict(sector=s, kind=k, cycle=int(n), tc0=tc, t=t[w], y=y[w], flag=d.flag.values[w], partial=partial))
    ev.sort(key=lambda e: e['tc0']); return ev


def fit(prod):
    ev = load(prod); sig = np.full(len(ev), 2e-3)
    p0 = [0.040, 0.011, 0.07] + [0.02, -0.245, 0.0]*3 + [e['tc0'] for e in ev]
    lo = [0.01, 0.003, 0.005] + [0.0, -0.5, -0.5]*3 + [e['tc0'] - 0.12 for e in ev]
    hi = [0.09, 0.04, 1.0] + [0.08, 0.0, 0.5]*3 + [e['tc0'] + 0.12 for e in ev]
    xs = [1e-3, 3e-4, 0.01] + [1e-3, 1e-3, 1e-2]*3 + [5e-4]*len(ev)
    for it in range(3):
        r = least_squares(resid, p0, args=(ev, sig), bounds=(lo, hi), x_scale=xs, max_nfev=300)
        k = 3; ns = []
        for j, e in enumerate(ev):
            m = len(e['t']); rr = r.fun[k:k + m]*sig[j]; k += m; s0 = 1.4826*np.median(np.abs(rr - np.median(rr)))
            if it == 0:
                keep = np.abs(rr) < 4*s0
                for q in ('t', 'y', 'flag'): e[q] = e[q][keep]
                ns.append(s0)
            else: ns.append(np.std(rr))
        sig = np.array(ns); p0 = r.x
    r = least_squares(resid, p0, args=(ev, sig), bounds=(lo, hi), x_scale=xs, max_nfev=300)
    C = np.linalg.pinv(r.jac.T @ r.jac); err = np.sqrt(np.diag(C)); x = r.x
    r1, r2, J = x[:3]; geo = np.reshape(x[3:12], (3, 3)); G = np.reshape(err[3:12], (3, 3)); tcs = x[12:]; J_GLOBAL[0] = J
    say(f'\n== {prod}: chi2 {np.sum(r.fun**2):.0f} for {len(r.fun)} points, {len(x)} parameters; r1 {r1:.4f} +- {err[0]:.4f}  r2 {r2:.4f} +- {err[1]:.4f}  k {r2/r1:.3f}  J {J:.3f} +- {err[2]:.3f}')
    ep = []
    for k, s in enumerate(SECT):
        ci, ecw, esw = geo[k]; e = math.hypot(ecw, esw); w = math.degrees(math.atan2(esw, ecw)) % 360
        Cg = C[3 + 3*k:6 + 3*k, 3 + 3*k:6 + 3*k]
        ee = math.sqrt(max(0, np.array([0, ecw/e, esw/e]) @ Cg @ np.array([0, ecw/e, esw/e])))
        we = math.degrees(math.sqrt(max(0, np.array([0, -esw/e**2, ecw/e**2]) @ Cg @ np.array([0, -esw/e**2, ecw/e**2]))))
        bp = ci/r1*(1 - e*e)/(1 + esw); bs = ci/r1*(1 - e*e)/(1 - esw)
        ep.append(dict(product=prod, sector=s, btjd=float(np.mean([tcs[j] for j, q in enumerate(ev) if q['sector'] == s])), cos_i=ci, cos_i_err=G[k, 0], ecosw=ecw, ecosw_err=G[k, 1], esinw=esw, esinw_err=G[k, 2],
                       e=e, e_err=ee, w_deg=w, w_err=we, b_pri=bp, b_sec=bs, sec_phase=measured_phase(ev, tcs, s), r1=r1, r2=r2, J=J))
        say(f'  s{s}: cos i {ci:.4f} +- {G[k,0]:.4f} (i {math.degrees(math.acos(ci)):.2f})  e cos w {ecw:+.4f} +- {G[k,1]:.4f}  e sin w {esw:+.4f} +- {G[k,2]:.4f}  e {e:.3f} +- {ee:.3f}  w {w:.1f} +- {we:.1f}  b_pri {bp:.2f} b_sec {bs:.2f}  secondary phase {ep[-1]["sec_phase"]:.5f}')
    rows = []
    for j, e in enumerate(ev):
        k = SECT.index(e['sector']); dep, T14 = contacts(e['kind'], *geo[k], r1, r2)
        # error of depth and T14 by propagating the covariance of (r1, r2, J, geometry of this sector)
        idx = [0, 1, 2, 3 + 3*k, 4 + 3*k, 5 + 3*k]; g = np.zeros((2, 6))
        for a, i in enumerate(idx):
            h = max(err[i], 1e-6)*0.3; xp = x.copy(); xp[i] += h; Jold = J_GLOBAL[0]; J_GLOBAL[0] = xp[2]
            d2, T2 = contacts(e['kind'], *np.reshape(xp[3:12], (3, 3))[k], xp[0], xp[1]); J_GLOBAL[0] = Jold
            g[:, a] = [(d2 - dep)/h, (T2 - T14)/h]
        Cs = C[np.ix_(idx, idx)]; de, Te = np.sqrt(np.clip(np.diag(g @ Cs @ g.T), 0, None))
        fl = []
        if e['partial']: fl.append('partial')
        if (e['flag'] != 0).mean() > 0.5: fl.append('flagged-cadences')
        row = dict(sector=e['sector'], product=prod, kind='primary' if e['kind'] == 'P' else 'secondary', cycle=e['cycle'], t_mid=round(tcs[j], 6),
                   t_err_min=round(err[12 + j]*1440, 2), depth_ppt=round(dep, 2), depth_err=round(de, 2), T14_h=round(T14, 3), T14_err=round(Te, 3),
                   noise_ppt=round(sig[j]*1e3, 2), n=len(e['t']), flags='|'.join(fl))
        if not e['partial']:
            q, qe = trap_fit(e['t'], e['y'], tcs[j], T14/24, dep/1e3)
            row.update(t_trap=round(q[0], 6), t_trap_err_min=round(qe[0]*1440, 2), depth_trap=round(q[1]*1e3, 2), depth_trap_err=round(qe[1]*1e3, 2), T14_trap=round(q[2]*24, 3), T14_trap_err=round(qe[2]*24, 3))
        rows.append(row)
    return pd.DataFrame(rows), pd.DataFrame(ep), dict(r1=r1, r2=r2, J=J, geo=geo.tolist(), err=err[:12].tolist())


def main():
    E, EP, best = [], [], {}
    for prod in ('tess-spoc', 'qlp', 'cube'):
        a, b, c = fit(prod); E.append(a); EP.append(b); best[prod] = c
    E = pd.concat(E); EP = pd.concat(EP)
    E.to_csv(os.path.join(HERE, 'events.csv'), index=False); EP.to_csv(os.path.join(HERE, 'epochs.csv'), index=False, float_format='%.6g')
    json.dump(best, open(os.path.join(HERE, 'model-best.json'), 'w'), indent=1)
    say('\nmid-times by product (BTJD; err min), and differences from TESS-SPOC (min):')
    pv = E.pivot_table(index=['sector', 'kind', 'cycle'], columns='product', values=['t_mid', 't_err_min']).sort_values(('t_mid', 'tess-spoc'))
    for (s, k, n), r in pv.iterrows():
        say(f"  s{s} {k:9s} {n:3d}  tess-spoc {r[('t_mid','tess-spoc')]:.5f} +- {r[('t_err_min','tess-spoc')]:.2f}   qlp {(r[('t_mid','qlp')]-r[('t_mid','tess-spoc')])*1440:+6.2f} +- {r[('t_err_min','qlp')]:.2f}   cube {(r[('t_mid','cube')]-r[('t_mid','tess-spoc')])*1440:+6.2f} +- {r[('t_err_min','cube')]:.2f}")
    for prod in ('tess-spoc', 'qlp', 'cube'):
        e = E[(E['product'] == prod) & (E.kind == 'primary')].set_index('cycle').t_mid
        say(f'  {prod}: primary spacing s46 {e[1]-e[0]:.5f} d, s49 {e[6]-e[5]:.5f} d, difference {(e[1]-e[0]-e[6]+e[5])*1440:+.1f} min; s49->s72 mean {(e[42]-e[6])/36:.5f} d; '
            f'O-C of the s72 primary against the s46-s49 line {(e[42] - (e[0] + 42*(e[6]+e[5]-e[1]-e[0])/10))*24:+.2f} h')
    open(os.path.join(HERE, 'events-output.txt'), 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
