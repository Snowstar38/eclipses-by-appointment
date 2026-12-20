"""R3241 (TIC 198181362, 11.14 d, a December 20 addition): its eclipses switch on between 2021 and 2025. One physical
eclipse model, the one of r2347_model.py (two limb-darkened spheres on a Keplerian orbit, linear limb darkening 0.45,
exposures averaged over 7 sub-steps), fitted to every QLP eclipse of sectors 41-86, to measure how the pair's inclination
and eccentricity vector move.
Data: QLP SAP flux (MAST public bucket), quality 0, times through timing/time_offsets.py (sector 80 and 85 clock faults);
each eclipse divided by a line fitted to the points 0.17-0.32 d from its predicted centre.
Shared: r1, r2 (star 2 in front at primary), surface-brightness ratio J, third light L3. Per epoch (about two sectors):
cos i. e cos w and e sin w per epoch from sectors 75-86, where the secondary is deep enough to time; one shared pair for
sectors 41-59. Mid-times: free for every primary and for the secondaries of sectors 75-86; the shallow secondaries of
sectors 41-59 sit at their epoch's mean primary offset plus the model's Keplerian interval. Each epoch's free
secondary-minus-primary interval is tied to its e cos w, e sin w (0.5-min weight). Sectors 14-25 (2019-20): the same
model, with the shared shape, gives the largest |cos i| allowed by the flat light there (no eclipse within 1 ppt).
Run from the repository root:  python3 reviews/duet-findings/triples/r3241_model.py > reviews/duet-findings/triples/r3241-model-output.txt
Writes r3241-model-events.csv, r3241-model-epochs.csv and r3241-model-best.json next to this script. Needs numpy, scipy,
astropy, pandas; network (QLP files are cached in ~/.cache/eba-tess)."""
import os, sys, math, json
import numpy as np, pandas as pd
from astropy.io import fits
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'timing'))
import ruwe_all_sectors as ra
import time_offsets as to

TIC = 198181362; P = 11.142122770616709; T0 = 3473.670705625133; PH2 = 0.538147; U = 0.45
RA, DEC = 244.803775493338, 61.0877773063225
GROUPS = [(41,), (48, 49), (50, 51, 52), (54, 55), (56, 57), (58, 59), (75, 76), (77, 78), (79, 80), (81, 82), (83, 84), (85, 86)]
SECTORS = {s: k for k, g in enumerate(GROUPS) for s in g}
NE = len(GROUPS)
LATE = 6                       # epochs >= LATE time their secondaries and have their own e cos w, e sin w
ECC = [0]*LATE + list(range(1, NE - LATE + 1))   # eccentricity-vector index per epoch
NECC = max(ECC) + 1
WIN, OOT = 0.32, 0.17


def load_sector(s, k=None):
    ks = {ra.sector(x): x for x in ra.keys(TIC) if ra.product(x) == 'qlp'}
    ra.load(ks[s]); d = fits.open(os.path.join(ra.CACHE, ks[s].split('/')[-1]))[1].data
    t, f = np.array(d['TIME'], float), np.array(d['SAP_FLUX'], float)
    m = np.isfinite(t) & np.isfinite(f) & (np.array(d['QUALITY']) == 0); t, f = t[m], f[m]
    t = t - to.correction_min(s, t, RA, DEC, tic=TIC)/1440
    return t, f, float(np.median(np.diff(t)))


def windows(t, f, cad, s, ep):
    out = []
    for kind, ph in (('P', 0.0), ('S', PH2)):
        for n in range(int((t.min() - T0)/P) - 2, int((t.max() - T0)/P) + 2):
            tc = T0 + (n + ph)*P
            w = np.abs(t - tc) < WIN; dt = t[w] - tc
            if (dt < -OOT).sum() < 5 or (dt > OOT).sum() < 5 or (np.abs(dt) < 0.06).sum() < 4: continue
            oot = np.abs(dt) > OOT; c = np.polyfit(dt[oot], f[w][oot], 1)
            out.append(dict(sector=s, epoch=ep, kind=kind, cycle=n, tc0=tc, t=t[w], y=f[w]/np.polyval(c, dt), cad=cad))
    return out


def load():
    ev = []
    for s, ep in SECTORS.items():
        t, f, cad = load_sector(s); ev += windows(t, f, cad, s, ep)
    for e in ev:
        e['free'] = e['kind'] == 'P' or e['epoch'] >= LATE
    return ev


RG = (np.arange(160) + 0.5)/160


def blocked(rs, rc, d):
    r = RG[None, :]*rs; d = np.asarray(d)[:, None]
    I = 1 - U*(1 - np.sqrt(np.clip(1 - (r/rs)**2, 0, 1)))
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


def flux(dt, kind, ci, ecw, esw, r1, r2, J, L3, cad):
    sub = (np.arange(7) - 3)/7*cad
    dd = sep((dt[:, None] + sub[None, :]).ravel(), kind, ci, ecw, esw)
    lost = np.zeros(dd.size); near = dd < r1 + r2
    F1, F2 = 1.0, J*(r2/r1)**2
    if near.any():
        lost[near] = F1*blocked(r1, r2, dd[near]) if kind == 'P' else F2*blocked(r2, r1, dd[near])
    f = 1 - (1 - L3)*lost/(F1 + F2)
    return f.reshape(len(dt), 7).mean(1)


def interval(ecw, esw):
    e = math.hypot(ecw, esw); w = math.atan2(esw, ecw); Ms = []
    for nu in (math.pi/2 - w, 3*math.pi/2 - w):
        E = 2*math.atan2(math.sqrt(1 - e)*math.sin(nu/2), math.sqrt(1 + e)*math.cos(nu/2)); Ms.append(E - e*math.sin(E))
    return ((Ms[1] - Ms[0]) % (2*math.pi))/(2*math.pi)*P


NS = 4 + NE + 2*NECC          # shared + per-epoch parameters before the mid-times


def unpack(p, ev):
    r1, r2, J, L3 = p[:4]; ci = p[4:4 + NE]; ecc = np.reshape(p[4 + NE:NS], (NECC, 2)); tf = p[NS:]
    return r1, r2, J, L3, ci, ecc, tf


def times(ev, tf, ecc):
    """mid-time of every eclipse: free ones from the parameters, tied ones from their epoch's primaries"""
    out = np.empty(len(ev)); j = 0
    for i, e in enumerate(ev):
        if e['free']: out[i] = tf[j]; j += 1
    for k in range(NE):
        pr = [out[i] - (T0 + e['cycle']*P) for i, e in enumerate(ev) if e['epoch'] == k and e['kind'] == 'P']
        off = np.mean(pr) if pr else 0.0
        a, b = ecc[ECC[k]]
        for i, e in enumerate(ev):
            if e['epoch'] == k and not e['free']:
                out[i] = T0 + e['cycle']*P + off + interval(a, b)
    return out


def measured_interval(ev, tm, k):
    s = [tm[i] - (T0 + e['cycle']*P) for i, e in enumerate(ev) if e['epoch'] == k and e['kind'] == 'S']
    q = [tm[i] - (T0 + e['cycle']*P) for i, e in enumerate(ev) if e['epoch'] == k and e['kind'] == 'P']
    return np.mean(s) - np.mean(q) if s and q else None


SIG_INT = 0.5/1440


def resid(p, ev, sig):
    r1, r2, J, L3, ci, ecc, tf = unpack(p, ev); tm = times(ev, tf, ecc)
    out = []
    for k in range(LATE, NE):
        a, b = ecc[ECC[k]]; mi = measured_interval(ev, tm, k)
        out.append(0.0 if mi is None else (mi - interval(a, b))/SIG_INT)
    out = [np.array(out)]
    for i, e in enumerate(ev):
        a, b = ecc[ECC[e['epoch']]]
        out.append((e['y'] - flux(e['t'] - tm[i], e['kind'], ci[e['epoch']], a, b, r1, r2, J, L3, e['cad']))/sig[i])
    return np.concatenate(out)


def sparsity(ev, npar):
    nrow = (NE - LATE) + sum(len(e['t']) for e in ev)
    S = lil_matrix((nrow, npar), dtype=int)
    S[:, :4] = 1
    fidx = {}; j = 0
    for i, e in enumerate(ev):
        if e['free']: fidx[i] = NS + j; j += 1
    for k in range(LATE, NE):
        S[k - LATE, 4 + NE + 2*ECC[k]:4 + NE + 2*ECC[k] + 2] = 1
        for i, e in enumerate(ev):
            if e['epoch'] == k and e['free']: S[k - LATE, fidx[i]] = 1
    row = NE - LATE
    for i, e in enumerate(ev):
        m = len(e['t']); k = e['epoch']; sl = slice(row, row + m)
        S[sl, 4 + k] = 1; S[sl, 4 + NE + 2*ECC[k]:4 + NE + 2*ECC[k] + 2] = 1
        if e['free']: S[sl, fidx[i]] = 1
        else:   # tied: depends on its epoch's free primaries
            for i2, e2 in enumerate(ev):
                if e2['epoch'] == k and e2['free'] and e2['kind'] == 'P': S[sl, fidx[i2]] = 1
        row += m
    return S


def main():
    ev = load()
    nf = sum(e['free'] for e in ev)
    print(f'R3241 / TIC 198181362: {len(ev)} eclipse windows in QLP sectors {sorted(SECTORS)} ({nf} with free mid-times)')
    sig = np.ones(len(ev))*1.5e-3
    ci0 = [0.060, 0.058, 0.056, 0.054, 0.052, 0.050, 0.040, 0.038, 0.036, 0.034, 0.032, 0.030]
    p0 = [0.030, 0.025, 0.6, 0.05] + ci0 + [0.06, 0.0]*NECC + [e['tc0'] for e in ev if e['free']]
    lo = [0.005, 0.005, 0.05, 0.0] + [-0.2]*NE + [-0.3, -0.3]*NECC + [e['tc0'] - 0.08 for e in ev if e['free']]
    hi = [0.12, 0.12, 3.0, 0.9] + [0.2]*NE + [0.3, 0.3]*NECC + [e['tc0'] + 0.08 for e in ev if e['free']]
    xs = [1e-3, 1e-3, 0.02, 0.01] + [1e-3]*NE + [1e-3, 3e-3]*NECC + [5e-4]*nf
    S = sparsity(ev, len(p0))
    for it in range(3):
        r = least_squares(resid, np.clip(p0, np.array(lo) + 1e-9, np.array(hi) - 1e-9), args=(ev, sig), bounds=(lo, hi),
                          x_scale=xs, jac_sparsity=S, max_nfev=60 if it < 2 else 150)
        k = NE - LATE; nsig = []
        for i, e in enumerate(ev):
            m = len(e['t']); nsig.append(max(np.std(r.fun[k:k + m])*sig[i], 3e-4)); k += m
        sig = np.array(nsig); p0 = r.x
        print(f'  pass {it}: chi2 {np.sum(r.fun**2):.0f}', flush=True)
    J_ = r.jac.toarray(); C = np.linalg.pinv(J_.T @ J_); err = np.sqrt(np.diag(C))
    r1, r2, J, L3, ci, ecc, tf = unpack(r.x, ev); tm = times(ev, tf, ecc)
    print(f'chi2 {np.sum(r.fun**2):.0f} for {len(r.fun)} points ({len(r.x)} parameters); per-eclipse noise {1e3*np.median(sig):.2f} ppt (median)')
    print(f'shared: r1 {r1:.4f} +- {err[0]:.4f}, r2 {r2:.4f} +- {err[1]:.4f}, (r1+r2) {r1+r2:.4f}, J {J:.3f} +- {err[2]:.3f}, L3 {L3:.3f} +- {err[3]:.3f}')
    rows = []
    for k in range(NE):
        ts = [e['tc0'] for e in ev if e['epoch'] == k]
        a, b = ecc[ECC[k]]; ea, eb = err[4 + NE + 2*ECC[k]], err[4 + NE + 2*ECC[k] + 1]
        dP = [1e3*(1 - flux(np.array([0.0]), 'P', ci[k], a, b, r1, r2, J, L3, 1e-6)[0])]
        dS = [1e3*(1 - flux(np.array([0.0]), 'S', ci[k], a, b, r1, r2, J, L3, 1e-6)[0])]
        rows.append(dict(epoch=k, sectors='-'.join(map(str, GROUPS[k])), btjd=round(float(np.mean(ts)), 1), year=round(2014.94 + np.mean(ts)/365.25, 2),
                         cos_i=ci[k], cos_i_err=err[4 + k], ecosw=a, ecosw_err=ea, esinw=b, esinw_err=eb,
                         e=math.hypot(a, b), w_deg=math.degrees(math.atan2(b, a)) % 360, primary_ppt=dP[0], secondary_ppt=dS[0],
                         n_primary=sum(1 for e in ev if e['epoch'] == k and e['kind'] == 'P'), n_secondary=sum(1 for e in ev if e['epoch'] == k and e['kind'] == 'S')))
        print(f"  {rows[-1]['year']:.2f} (s{rows[-1]['sectors']}): |cos i| {abs(ci[k]):.4f} +- {err[4+k]:.4f} (impact {abs(ci[k])/(r1+r2):.2f} of r1+r2)  "
              f"e cos w {a:+.4f} +- {ea:.4f}  e sin w {b:+.4f} +- {eb:.4f}  model depths {dP[0]:.1f} / {dS[0]:.1f} ppt")
    pd.DataFrame(rows).to_csv(os.path.join(HERE, 'r3241-model-epochs.csv'), index=False)
    terr = {}; j = 0
    for i, e in enumerate(ev):
        if e['free']: terr[i] = err[NS + j]*1440; j += 1
    er = pd.DataFrame([dict(sector=e['sector'], epoch=e['epoch'], kind=e['kind'], cycle=e['cycle'], free=int(e['free']), t_mid=round(tm[i], 6),
                            t_err_min=round(terr.get(i, np.nan), 3), noise_ppt=round(sig[i]*1e3, 3), n=len(e['t'])) for i, e in enumerate(ev)])
    er.to_csv(os.path.join(HERE, 'r3241-model-events.csv'), index=False)
    json.dump(dict(r1=r1, r2=r2, J=J, L3=L3, cos_i=list(ci), ecc=ecc.tolist(), errors=err[:NS].tolist(), groups=GROUPS, ecc_index=ECC),
              open(os.path.join(HERE, 'r3241-model-best.json'), 'w'))
    # timing: free primaries against a line; per-epoch secondary - primary interval
    pr = er[(er.kind == 'P') & (er.t_err_min < 30)]; w = 1/np.hypot(pr.t_err_min, 0.3)**2
    A = np.c_[np.ones(len(pr)), pr.cycle]; c = np.linalg.lstsq(A*np.sqrt(w.values)[:, None], pr.t_mid*np.sqrt(w.values), rcond=None)[0]
    print(f'free primaries on one line: P {c[1]:.6f} d, T0 {c[0]:.5f}')
    for k in range(NE):
        q = pr[pr.epoch == k]
        mi = measured_interval(ev, tm, k)
        print(f"  s{'-'.join(map(str, GROUPS[k]))}: primary O - C (min) " + ' '.join(f'{(t - c[0] - c[1]*n)*1440:+.1f}' for t, n in zip(q.t_mid, q.cycle))
              + (f'   interval {mi:.5f} d (model {interval(*ecc[ECC[k]]):.5f})' if (mi is not None and k >= LATE) else ''))
    # sectors 14-25: the largest |cos i| still allowed (eclipse model depth under the flat light)
    return r.x, ev


def early_limit():
    b = json.load(open(os.path.join(HERE, 'r3241-model-best.json')))
    r1, r2, J, L3 = b['r1'], b['r2'], b['J'], b['L3']; a, e2 = b['ecc'][0]
    ev = []
    for s in range(14, 26):
        if s == 20: continue
        try: t, f, cad = load_sector(s)
        except Exception: continue
        ev += windows(t, f, cad, s, -1)
    print(f'sectors 14-25: {len(ev)} eclipse windows ({sum(e["kind"] == "P" for e in ev)} primaries)')
    y = np.concatenate([e['y'] for e in ev]); noise = np.std(y)
    for ci in (0.090, 0.089, 0.088, 0.087, 0.086, 0.085, 0.084, 0.082, 0.080, 0.075):
        mod = np.concatenate([flux(e['t'] - e['tc0'], e['kind'], ci, a, e2, r1, r2, J, L3, e['cad']) for e in ev])
        # best common depth scale of the model shape in the data
        sh = 1 - mod
        if sh.sum() == 0: print(f'  |cos i| {ci:.3f}: no eclipse in the model'); continue
        amp = np.sum((1 - y)*sh)/np.sum(sh*sh); aerr = noise/np.sqrt(np.sum(sh*sh))
        dchi = (np.sum((1 - y)**2) - np.sum((1 - y - sh)**2))/noise**2
        print(f'  |cos i| {ci:.3f}: model primary {1e3*sh.max():.1f} ppt; data/model amplitude {amp:+.2f} +- {aerr:.2f}; chi2 change for the full model {dchi:+.0f}')


if __name__ == '__main__':
    if '--early' in sys.argv: early_limit()
    else: main()
