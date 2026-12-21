"""TIC 428067995: mid-time, depth and duration of every eclipse in sectors 18, 58, 85, and the geometry by sector.
Data: lc.npz from lightcurves.py. Primary product = own cube photometry, fixed 5 x 5 aperture (DQUALITY 0 only; 200-s
frames of s58/s85 averaged in threes); checks = cube 3 x 3, QLP SAP (QUALITY 0; its TIME replaced by nothing: the QLP
clock offset against the cube frame times is measured here per cadence and reported), TESS-SPOC SAP (sector 58).
Model (after reviews/duet-findings/triples/r2347_model.py): two limb-darkened spheres (linear law u = 0.45) on a Keplerian
orbit; shared r1, r2, surface-brightness ratio J (L3 = 0); per sector cos i, e cos w, e sin w, with e cos w tied to that
sector's mean secondary-minus-primary interval; per eclipse a free mid-time and a multiplicative quadratic baseline over
+-0.5 d (solved linearly), so the times come from one fixed physical shape. Errors: least-squares covariance with each
eclipse's own residual scatter. Second timing method: bisector of the ingress and egress at 30-70 % depth on the same
detrended eclipse (no shape assumed). Depth and T14 per eclipse: a per-eclipse refit of cos i and a depth scale is not
done; instead depth = model depth x fitted scale (free amplitude per eclipse at fixed shape), widths from the bisector chords.
Writes events.csv, events-checks.csv, epochs.csv, model.json, events-output.txt beside this script.
Run from the repository root: python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic428067995/events.py"""
import os, sys, math, json
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.expanduser('~/.cache/eba-tess/tic428067995')
P = 5.40613; T0 = 2885.4565; PH2 = 0.498; U = 0.45; WIN = 0.5
SEC = [18, 58, 85]
RG = (np.arange(200) + 0.5)/200


def series(z, s, prod):
    if prod in ('cube5', 'cube3'):
        t, f, q = z[f'cube{s}_t'], z[f'cube{s}_a5' if prod == 'cube5' else f'cube{s}_a3'], z[f'cube{s}_q']
    elif prod == 'qlp': t, f, q = z[f'qlp{s}_t'], z[f'qlp{s}_sap'], z[f'qlp{s}_q']
    else: t, f, q = z[f'tspoc{s}_t'], z[f'tspoc{s}_sap'], z[f'tspoc{s}_q']
    ok = (q == 0) & np.isfinite(t) & np.isfinite(f) & (f > 0)
    if s == 85: ok &= ~((t > 3626.25) & (t < 3630.0))            # scattered-light stretch, corrupt even where unflagged
    t, f = t[ok], f[ok]/np.median(f[ok]); cad = np.median(np.diff(t))
    if cad < 0.004:                                                # 200 s -> 600 s
        k = np.floor((t - t[0])/(3*cad) + 0.5).astype(int); u, inv, cnt = np.unique(k, return_inverse=True, return_counts=True)
        tb = np.bincount(inv, t)/cnt; fb = np.bincount(inv, f)/cnt; m = cnt >= 2
        return tb[m], fb[m], 3*cad
    return t, f, cad


def events(z, prod, sectors=SEC):
    ev = []
    for s in sectors:
        if prod == 'tspoc' and s != 58: continue
        t, f, cad = series(z, s, prod)
        for kind, ph in (('P', 0.0), ('S', PH2)):
            for n in range(int((t.min() - T0)/P) - 2, int((t.max() - T0)/P) + 2):
                tc = T0 + (n + ph)*P; w = np.abs(t - tc) < WIN; dt = t[w] - tc
                nb, na, ni = (dt < -0.27).sum(), (dt > 0.27).sum(), (np.abs(dt) < 0.2).sum()
                full = 0.4/cad
                if ni < 0.5*full or (nb < 4 and na < 4): continue
                gi = ((dt > -0.25) & (dt < -0.08)).sum() > 0.5*0.17/cad; ge = ((dt > 0.08) & (dt < 0.25)).sum() > 0.5*0.17/cad
                flag = ('' if nb >= 4 and na >= 4 else 'one-sided-baseline') + ('' if gi else ' no-ingress') + ('' if ge else ' no-egress')
                if not (gi or ge): continue
                ev.append(dict(sector=s, epoch=SEC.index(s), kind=kind, cycle=n, tc0=tc, t=t[w], y=f[w], cad=cad, flags=flag.strip()))
    return ev


def blocked(rs, rc, d, u=U):
    r = RG[None, :]*rs; d = np.asarray(d)[:, None]
    I = 1 - u*(1 - np.sqrt(np.clip(1 - (r/rs)**2, 0, 1)))
    with np.errstate(divide='ignore', invalid='ignore'):
        c = (r**2 + d**2 - rc**2)/(2*r*np.maximum(d, 1e-12))
    frac = np.where(d < 1e-9, (r < rc).astype(float), np.arccos(np.clip(c, -1, 1))/np.pi)
    w = I*r
    return (frac*w).sum(1)/w.sum(1)


def kepler(M, e):
    E = M.copy()
    for _ in range(30): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    return E


def sep(dt, kind, ci, ecw, esw):
    e = math.hypot(ecw, esw); w = math.atan2(esw, ecw)
    nuc = math.pi/2 - w if kind == 'P' else 3*math.pi/2 - w
    Ec = 2*math.atan2(math.sqrt(1 - e)*math.sin(nuc/2), math.sqrt(1 + e)*math.cos(nuc/2)); Mc = Ec - e*math.sin(Ec)
    E = kepler(Mc + 2*math.pi*dt/P, e); nu = 2*np.arctan2(np.sqrt(1 + e)*np.sin(E/2), np.sqrt(1 - e)*np.cos(E/2))
    r = (1 - e**2)/(1 + e*np.cos(nu)); x = r*np.cos(nu + w); y = r*np.sin(nu + w)*ci
    return np.hypot(x, y)


def flux(dt, kind, ci, ecw, esw, r1, r2, J, cad, nsub=3):
    """star 1 is the one eclipsed at primary (kind 'P': star 2 in front)"""
    sub = (np.arange(nsub) - (nsub - 1)/2)/nsub*cad
    dd = sep((dt[:, None] + sub[None, :]).ravel(), kind, ci, ecw, esw)
    F1, F2 = 1.0, J*(r2/r1)**2
    lost = F1*blocked(r1, r2, dd) if kind == 'P' else F2*blocked(r2, r1, dd)
    return (1 - lost/(F1 + F2)).reshape(len(dt), nsub).mean(1)


def interval(ecw, esw):
    e = math.hypot(ecw, esw); w = math.atan2(esw, ecw); Ms = []
    for nu in (math.pi/2 - w, 3*math.pi/2 - w):
        E = 2*math.atan2(math.sqrt(1 - e)*math.sin(nu/2), math.sqrt(1 + e)*math.cos(nu/2)); Ms.append(E - e*math.sin(E))
    return ((Ms[1] - Ms[0]) % (2*math.pi))/(2*math.pi)*P


def base(dt, mod, y):
    A = mod[:, None]*np.vstack([np.ones_like(dt), dt, dt**2]).T
    c = np.linalg.lstsq(A, y, rcond=None)[0]
    return A @ c, c


def measured_interval(ev, tcs, k):
    s = [tcs[j] - (T0 + e['cycle']*P) for j, e in enumerate(ev) if e['epoch'] == k and e['kind'] == 'S' and 'no-' not in e['flags']]
    q = [tcs[j] - (T0 + e['cycle']*P) for j, e in enumerate(ev) if e['epoch'] == k and e['kind'] == 'P' and 'no-' not in e['flags']]
    return np.mean(s) - np.mean(q)


def resid(p, ev, sig, parts=False):
    r1, r2, J = p[:3]; epo = np.reshape(p[3:12], (3, 3)); tcs = p[12:]
    out = [np.array([(measured_interval(ev, tcs, k) - interval(epo[k, 1], epo[k, 2]))/(0.3/1440) for k in range(3)])]
    for j, e in enumerate(ev):
        ci, ecw, esw = epo[e['epoch']]; dt = e['t'] - tcs[j]
        m, _ = base(dt, flux(dt, e['kind'], ci, ecw, esw, r1, r2, J, e['cad']), e['y'])
        out.append((e['y'] - m)/sig[j])
    return out if parts else np.concatenate(out)


def fit_shape(ev, p0=None):
    sig = np.ones(len(ev))*1e-3
    if p0 is None:
        p0 = [0.17, 0.057, 0.35] + [0.02, -0.003, 0.12]*3 + [e['tc0'] for e in ev]
    lo = [0.05, 0.01, 0.05] + [0.0, -0.1, -0.4]*3 + [e['tc0'] - 0.08 for e in ev]
    hi = [0.40, 0.20, 5.0] + [0.3, 0.1, 0.4]*3 + [e['tc0'] + 0.08 for e in ev]
    xs = [1e-3, 1e-3, 0.01] + [3e-3, 1e-3, 3e-3]*3 + [3e-4]*len(ev)
    for it in range(2):
        r = least_squares(resid, p0, args=(ev, sig), bounds=(lo, hi), x_scale=xs, max_nfev=200)
        parts = resid(r.x, ev, sig, parts=True)
        sig = np.array([np.std(parts[1 + j])*sig[j] for j in range(len(ev))]); p0 = r.x
    C = np.linalg.pinv(r.jac.T @ r.jac); err = np.sqrt(np.diag(C))
    return r, err, sig


def times_fixed(ev, shape):
    """mid-time per eclipse with the shape (r1, r2, J and the sector's cos i, e cos w, e sin w) fixed; also a free depth scale"""
    r1, r2, J = shape[:3]; epo = np.reshape(shape[3:12], (3, 3)); out = []
    for e in ev:
        ci, ecw, esw = epo[e['epoch']]
        def chi(tc, amp=False):
            dt = e['t'] - tc; m = flux(dt, e['kind'], ci, ecw, esw, r1, r2, J, e['cad'])
            if amp:
                A = np.vstack([m - 1, np.ones_like(dt), dt, dt**2]).T; c = np.linalg.lstsq(A, e['y'], rcond=None)[0]
                return np.sum((e['y'] - A @ c)**2), c[0]/c[1]
            mm, _ = base(dt, m, e['y']); return np.sum((e['y'] - mm)**2)
        g = e['tc0'] + np.linspace(-0.06, 0.06, 121); c2 = np.array([chi(x) for x in g]); j = int(np.argmin(c2)); j = min(max(j, 2), len(g) - 3)
        a, b, c0 = np.polyfit(g[j-2:j+3] - g[j], c2[j-2:j+3], 2); tc = g[j] - b/(2*a); n = len(e['t'])
        s2 = chi(tc)/(n - 4); _, amp = chi(tc, True)
        out.append((tc, math.sqrt(s2/a), math.sqrt(s2), amp))
    return out


def bisector(e, tc, shape):
    """shape-free check: mid-point of the chords at 30-70 % of the eclipse's own depth after dividing by the fitted baseline"""
    r1, r2, J = shape[:3]; epo = np.reshape(shape[3:12], (3, 3)); ci, ecw, esw = epo[e['epoch']]
    dt = e['t'] - tc; m = flux(dt, e['kind'], ci, ecw, esw, r1, r2, J, e['cad']); mm, c = base(dt, m, e['y'])
    y = e['y']/(mm/m) ; d0 = 1 - np.median(y[np.abs(dt) < 0.05]) if (np.abs(dt) < 0.05).sum() > 2 else 1 - m.min()
    mids, wid = [], []
    for lev in (0.3, 0.4, 0.5, 0.6, 0.7):
        yl = 1 - lev*d0; xs = []
        for side in (-1, 1):
            w = (side*dt > 0.03) & (side*dt < 0.3); o = np.argsort(dt[w]); x, v = dt[w][o], y[w][o]
            if len(x) < 4: xs.append(np.nan); continue
            if side < 0: cr = np.where((v[:-1] > yl) & (v[1:] <= yl))[0]
            else: cr = np.where((v[:-1] <= yl) & (v[1:] > yl))[0]
            if len(cr) == 0: xs.append(np.nan); continue
            i = cr[len(cr)//2]; xs.append(x[i] + (yl - v[i])/(v[i+1] - v[i])*(x[i+1] - x[i]))
        mids.append(0.5*(xs[0] + xs[1])); wid.append(xs[1] - xs[0])
    return tc + np.nanmean(mids), np.nanstd(mids), wid[2], d0


def main():
    z = np.load(os.path.join(CACHE, 'lc.npz')); log = []
    def pr(*a):
        s = ' '.join(str(x) for x in a); print(s, flush=True); log.append(s)
    for s in SEC:                                              # QLP clock against the cube frame times moved to the star
        d = (z[f'qlp{s}_t'] - z[f'cube{s}_t'])*86400; t = z[f'cube{s}_t']
        if s == 85:
            for nm, m in (('orbit 1', t < 3623.4), ('orbit 2', t > 3623.4)): pr(f'QLP TIME minus cube time, s85 {nm}: median {np.nanmedian(d[m]):+.1f} s (range {np.nanmin(d[m]):+.1f} to {np.nanmax(d[m]):+.1f})')
        else: pr(f'QLP TIME minus cube time, s{s}: median {np.nanmedian(d):+.1f} s (range {np.nanmin(d):+.1f} to {np.nanmax(d):+.1f})')
    ev = events(z, 'cube5'); pr(f'{len(ev)} eclipses in cube 5x5 photometry')
    r, err, sig = fit_shape(ev)
    r1, r2, J = r.x[:3]; epo = np.reshape(r.x[3:12], (3, 3)); E = np.reshape(err[3:12], (3, 3)); tcs = r.x[12:]
    pr(f'chi2 {np.sum(r.fun**2):.0f} for {len(r.fun)} points, {len(r.x)} parameters; median noise {1e3*np.median(sig):.2f} ppt')
    pr(f'shared: r1 {r1:.4f} +- {err[0]:.4f}  r2 {r2:.4f} +- {err[1]:.4f}  k {r2/r1:.4f}  r1+r2 {r1+r2:.4f}  J {J:.3f} +- {err[2]:.3f}  (u {U}, L3 0)')
    rows = []
    for k, s in enumerate(SEC):
        ci, ecw, esw = epo[k]; e = math.hypot(ecw, esw); w = math.degrees(math.atan2(esw, ecw)) % 360
        bp = ci*(1 - e*e)/(1 + esw)/r1; bs = ci*(1 - e*e)/(1 - esw)/r1
        mi = measured_interval(ev, tcs, k)
        rows.append(dict(sector=s, year=round(2000 + (np.mean([x['tc0'] for x in ev if x['sector'] == s]) + 2457000 - 2451545)/365.25, 2), cos_i=ci, cos_i_err=E[k, 0], incl_deg=math.degrees(math.acos(ci)),
                         ecosw=ecw, ecosw_err=E[k, 1], esinw=esw, esinw_err=E[k, 2], e=e, w_deg=w, b_pri=bp, b_sec=bs, sec_minus_pri_d=mi, sec_phase=mi/P))
        pr(f's{s}: cos i {ci:.4f} +- {E[k,0]:.4f} (i {math.degrees(math.acos(ci)):.2f})  e cos w {ecw:+.5f} +- {E[k,1]:.5f}  e sin w {esw:+.4f} +- {E[k,2]:.4f}  e {e:.4f} w {w:.1f}  b_pri {bp:.3f} b_sec {bs:.3f}  S-P {mi:.5f} d (phase {mi/P:.5f})')
    ep = pd.DataFrame(rows)
    json.dump(dict(P=P, T0=T0, r1=r1, r2=r2, J=J, U=U, epochs=epo.tolist(), errors=err[:12].tolist(), shape=r.x[:12].tolist()), open(os.path.join(HERE, 'model.json'), 'w'), indent=1)
    # events table: joint-fit times; fixed-shape scan for depth scale; bisector
    tf = times_fixed(ev, r.x[:12]); out = []
    for j, e in enumerate(ev):
        ci, ecw, esw = epo[e['epoch']]; dmod = 1 - flux(np.array([0.0]), e['kind'], ci, ecw, esw, r1, r2, J, e['cad'])[0]
        tb, eb, w50, d0 = bisector(e, tcs[j], r.x[:12]) if 'no-' not in e['flags'] else (np.nan, np.nan, np.nan, np.nan)
        # model T14 for this epoch/kind
        g = np.linspace(-0.35, 0.35, 7001); dd = sep(g, e['kind'], ci, ecw, esw); ins = g[dd < r1 + r2]; t14 = (ins.max() - ins.min())*24
        out.append(dict(sector=e['sector'], product='cube5x5', kind=e['kind'], cycle=e['cycle'], t_mid=round(tcs[j], 6), t_err_min=round(max(err[12+j], tf[j][1])*1440, 3),
                        depth_ppt=round(1e3*dmod*tf[j][3], 2), depth_err=round(1e3*sig[j]/math.sqrt(max((np.abs(e['t'] - tcs[j]) < 0.1).sum(), 1))*1.5, 2), T14_h=round(t14, 3), T14_err=np.nan,
                        w50_h=round(w50*24, 3) if np.isfinite(w50) else np.nan, t_bisector=round(tb, 6) if np.isfinite(tb) else np.nan, bis_minus_model_min=round((tb - tcs[j])*1440, 2) if np.isfinite(tb) else np.nan,
                        noise_ppt=round(1e3*sig[j], 3), n=len(e['t']), flags=e['flags']))
    ev_df = pd.DataFrame(out)
    # T14 error per sector from the cos i / e sin w errors (numerical)
    for k, s in enumerate(SEC):
        for kind in 'PS':
            def t14(ci, esw):
                g = np.linspace(-0.35, 0.35, 7001); dd = sep(g, kind, ci, epo[k, 1], esw); ins = g[dd < r1 + r2]; return (ins.max() - ins.min())*24
            d1 = (t14(epo[k, 0] + E[k, 0], epo[k, 2]) - t14(epo[k, 0] - E[k, 0], epo[k, 2]))/2; d2 = (t14(epo[k, 0], epo[k, 2] + E[k, 2]) - t14(epo[k, 0], epo[k, 2] - E[k, 2]))/2
            ev_df.loc[(ev_df.sector == s) & (ev_df.kind == kind), 'T14_err'] = round(math.hypot(d1, d2), 3)
    ev_df.to_csv(os.path.join(HERE, 'events.csv'), index=False)
    for k, s in enumerate(SEC):
        for kind in 'PS':
            m = (ev_df.sector == s) & (ev_df.kind == kind) & ~ev_df['flags'].str.contains('no-')
            ep.loc[k, f'depth_{kind}_ppt'] = ev_df[m].depth_ppt.mean(); ep.loc[k, f'depth_{kind}_err'] = ev_df[m].depth_ppt.std(ddof=1)/math.sqrt(m.sum()) if m.sum() > 1 else np.nan
            ep.loc[k, f'T14_{kind}_h'] = ev_df[m].T14_h.mean(); ep.loc[k, f'T14_{kind}_err'] = ev_df[m].T14_err.mean(); ep.loc[k, f'w50_{kind}_h'] = ev_df[m].w50_h.mean(); ep.loc[k, f'n_{kind}'] = m.sum()
    ep.to_csv(os.path.join(HERE, 'epochs.csv'), index=False, float_format='%.6g')
    pr(ev_df.to_string())
    pr(ep.T.to_string())
    # checks: other products timed with the same fixed shape
    chk = []
    for prod in ('cube3', 'qlp', 'tspoc'):
        e2 = events(z, prod); t2 = times_fixed(e2, r.x[:12])
        for e, x in zip(e2, t2):
            m = ev_df[(ev_df.sector == e['sector']) & (ev_df.kind == e['kind']) & (ev_df.cycle == e['cycle'])]
            if len(m): chk.append(dict(sector=e['sector'], product=prod, kind=e['kind'], cycle=e['cycle'], t_mid=round(x[0], 6), t_err_min=round(x[1]*1440, 3),
                                        depth_ppt=round(m.depth_ppt.iloc[0]*x[3]/tf[m.index[0]][3], 2), minus_cube5_min=round((x[0] - m.t_mid.iloc[0])*1440, 2), flags=e['flags']))
    chk = pd.DataFrame(chk); chk.to_csv(os.path.join(HERE, 'events-checks.csv'), index=False)
    pr('other products minus cube 5x5 (min), mean by sector and kind; QLP times are raw TIME (clock offset above not removed):')
    pr(chk.groupby(['product', 'sector', 'kind']).agg(n=('minus_cube5_min', 'size'), mean=('minus_cube5_min', 'mean'), sd=('minus_cube5_min', 'std'), depth=('depth_ppt', 'mean')).round(2).to_string())
    open(os.path.join(HERE, 'events-output.txt'), 'w').write('\n'.join(log) + '\n')


if __name__ == '__main__':
    main()
