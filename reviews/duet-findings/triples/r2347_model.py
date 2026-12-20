"""R2347 (TIC 234527336, 13.28 d): one physical eclipse model for all its eclipsing epochs (2020.6, 2023.6, 2025.6), to
measure how the pair's inclination and periastron move, instead of reading the impact parameter from T14 alone.
Data: QLP SAP flux (MAST public bucket) of sectors 28, 29 (10-min cadence), 68, 69, 95, 96 (200 s), quality 0; every
primary and secondary with points on both sides, each divided by a line fitted to the points 0.21-0.40 d from its centre.
Model: two limb-darkened spheres (linear law, u = 0.45 for both stars, TESS band) on a Keplerian orbit; the occulted flux is
integrated over annuli of the occulted star (400 annuli). Shared: r1 = R1/a, r2 = R2/a, surface-brightness ratio J, third
light L3 (fraction of the total out of eclipse). Per epoch: cos i, e cos w, e sin w. Per eclipse: its own mid-time (so the
times carry the timing variations; the shape carries the geometry). Exposures are averaged over 7 sub-steps.
Each epoch's e cos w is tied to its mean secondary-minus-primary interval (exact Keplerian conjunction times, 0.5-min weight).\nThen the run of cos i with time.
Run from the repository root:  python3 reviews/duet-findings/triples/r2347_model.py > reviews/duet-findings/triples/r2347-model-output.txt
Writes r2347-model-events.csv, r2347-model-epochs.csv and r2347-model-best.json next to this script. Needs numpy, scipy, astropy; network."""
import os, sys, math
import numpy as np, pandas as pd
from astropy.io import fits
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'timing'))
import ruwe_all_sectors as ra

TIC = 234527336; P = 13.282427766; T0 = 3026.2948215; PH2 = 0.57326; U = 0.45
SECTORS = {28: 0, 29: 0, 68: 1, 69: 1, 95: 2, 96: 2}
EPOCH = ['2020.6', '2023.6', '2025.6']


def load():
    ks = {ra.sector(k): k for k in ra.keys(TIC) if ra.product(k) == 'qlp'}
    ev = []
    for s, ep in SECTORS.items():
        ra.load(ks[s]); d = fits.open(os.path.join(ra.CACHE, ks[s].split('/')[-1]))[1].data
        t, f = np.array(d['TIME'], float), np.array(d['SAP_FLUX'], float)
        m = np.isfinite(t) & np.isfinite(f) & (np.array(d['QUALITY']) == 0); t, f = t[m], f[m]
        cad = float(np.median(np.diff(t)))
        for kind, ph in (('P', 0.0), ('S', PH2)):
            for n in range(int((t.min() - T0)/P) - 2, int((t.max() - T0)/P) + 2):
                tc = T0 + (n + ph)*P
                w = np.abs(t - tc) < 0.40; dt = t[w] - tc
                if (dt < -0.21).sum() < 5 or (dt > 0.21).sum() < 5 or (np.abs(dt) < 0.1).sum() < 5: continue
                oot = np.abs(dt) > 0.21; c = np.polyfit(dt[oot], f[w][oot], 1)
                ev.append(dict(sector=s, epoch=ep, kind=kind, cycle=n, tc0=tc, t=t[w], y=f[w]/np.polyval(c, dt), cad=cad))
    return ev


RG = (np.arange(400) + 0.5)/400


def blocked(rs, rc, d):
    """fraction of the limb-darkened flux of a star of radius rs hidden by a disc of radius rc at separation d (arrays)"""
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
    """sky separation (units of a) and which star is in front, dt days from the conjunction"""
    e = math.hypot(ecw, esw); w = math.atan2(esw, ecw); si = math.sqrt(1 - ci**2)
    nuc = math.pi/2 - w if kind == 'P' else 3*math.pi/2 - w
    Ec = 2*math.atan2(math.sqrt(1 - e)*math.sin(nuc/2), math.sqrt(1 + e)*math.cos(nuc/2)); Mc = Ec - e*math.sin(Ec)
    E = kepler(Mc + 2*math.pi*dt/P, e); nu = 2*np.arctan2(np.sqrt(1 + e)*np.sin(E/2), np.sqrt(1 - e)*np.cos(E/2))
    r = (1 - e**2)/(1 + e*np.cos(nu)); x = r*np.cos(nu + w); y = r*np.sin(nu + w)*ci
    return np.hypot(x, y)


def flux(dt, kind, ci, ecw, esw, r1, r2, J, L3, cad):
    sub = (np.arange(7) - 3)/7*cad
    dd = sep((dt[:, None] + sub[None, :]).ravel(), kind, ci, ecw, esw)
    F1, F2 = 1.0, J*(r2/r1)**2
    if kind == 'P': lost = F1*blocked(r1, r2, dd)       # star 2 in front of star 1
    else: lost = F2*blocked(r2, r1, dd)
    f = 1 - (1 - L3)*lost/(F1 + F2)
    return f.reshape(len(dt), 7).mean(1)


def unpack(p, ev):
    r1, r2, J, L3 = p[:4]; epo = np.reshape(p[4:13], (3, 3)); tcs = p[13:]
    return r1, r2, J, L3, epo, tcs


def interval(ecw, esw):
    """time from a primary conjunction to the next secondary conjunction (d)"""
    e = math.hypot(ecw, esw); w = math.atan2(esw, ecw); Ms = []
    for nu in (math.pi/2 - w, 3*math.pi/2 - w):
        E = 2*math.atan2(math.sqrt(1 - e)*math.sin(nu/2), math.sqrt(1 + e)*math.cos(nu/2)); Ms.append(E - e*math.sin(E))
    return ((Ms[1] - Ms[0]) % (2*math.pi))/(2*math.pi)*P


def measured_interval(ev, tcs, k):
    """mean secondary - primary interval of epoch k from the eclipses' own mid-times"""
    s = [tcs[j] - (T0 + e['cycle']*P) for j, e in enumerate(ev) if e['epoch'] == k and e['kind'] == 'S']
    q = [tcs[j] - (T0 + e['cycle']*P) for j, e in enumerate(ev) if e['epoch'] == k and e['kind'] == 'P']
    return np.mean(s) - np.mean(q) if s and q else None


SIG_INT = 0.5/1440


def resid(p, ev, sig):
    r1, r2, J, L3, epo, tcs = unpack(p, ev)
    out = [np.array([(measured_interval(ev, tcs, k) - interval(epo[k, 1], epo[k, 2]))/SIG_INT for k in range(3)])]
    for j, e in enumerate(ev):
        ci, ecw, esw = epo[e['epoch']]
        out.append((e['y'] - flux(e['t'] - tcs[j], e['kind'], ci, ecw, esw, r1, r2, J, L3, e['cad']))/sig[j])
    return np.concatenate(out)


def main():
    ev = load()
    print(f'R2347 / TIC 234527336: {len(ev)} eclipses in QLP sectors {sorted(SECTORS)}')
    sig = np.ones(len(ev))*1e-3
    p0 = [0.040, 0.038, 0.95, 0.05] + [0.050, 0.12, 0.0, 0.013, 0.115, 0.0, -0.053, 0.11, 0.0] + [e['tc0'] for e in ev]
    lo = [0.01, 0.01, 0.3, 0.0] + [-0.2, -0.3, -0.3]*3 + [e['tc0'] - 0.1 for e in ev]
    hi = [0.10, 0.10, 2.0, 0.8] + [0.2, 0.3, 0.3]*3 + [e['tc0'] + 0.1 for e in ev]
    xs = [1e-3, 1e-3, 0.01, 0.01] + [1e-3, 1e-3, 3e-3]*3 + [3e-4]*len(ev)
    for it in range(2):
        r = least_squares(resid, p0, args=(ev, sig), bounds=(lo, hi), x_scale=xs, max_nfev=400)
        # per-eclipse noise from its own residuals, then refit
        k = 0; nsig = []
        for j, e in enumerate(ev):
            m = len(e['t']); nsig.append(np.std(r.fun[3+k:3+k+m])*sig[j]); k += m
        sig = np.array(nsig); p0 = r.x
    J_ = r.jac; C = np.linalg.pinv(J_.T @ J_); err = np.sqrt(np.diag(C))
    r1, r2, J, L3, epo, tcs = unpack(r.x, ev); E = np.reshape(err[4:13], (3, 3))
    print(f'chi2 {np.sum(r.fun**2):.0f} for {len(r.fun)} points ({len(r.x)} parameters); per-eclipse noise {1e3*np.median(sig):.2f} ppt (median)')
    print(f'shared: r1 {r1:.4f} +- {err[0]:.4f}, r2 {r2:.4f} +- {err[1]:.4f}, (r1+r2) {r1+r2:.4f}, J {J:.3f} +- {err[2]:.3f}, L3 {L3:.3f} +- {err[3]:.3f}')
    rows = []
    for k in range(3):
        ci, ecw, esw = epo[k]
        rows.append(dict(epoch=EPOCH[k], cos_i=ci, cos_i_err=E[k, 0], ecosw=ecw, ecosw_err=E[k, 1], esinw=esw, esinw_err=E[k, 2],
                         e=math.hypot(ecw, esw), w_deg=math.degrees(math.atan2(esw, ecw)) % 360))
        print(f'  {EPOCH[k]}: |cos i| {abs(ci):.4f} +- {E[k,0]:.4f} (impact {abs(ci)/(r1+r2):.2f} of r1+r2)  e cos w {ecw:+.4f} +- {E[k,1]:.4f}  e sin w {esw:+.4f} +- {E[k,2]:.4f}')
    pd.DataFrame(rows).to_csv(os.path.join(HERE, 'r2347-model-epochs.csv'), index=False)
    er = [dict(sector=e['sector'], epoch=EPOCH[e['epoch']], kind=e['kind'], cycle=e['cycle'], t_mid=round(tcs[j], 6),
               t_err_min=round(err[13 + j]*1440, 3), noise_ppt=round(sig[j]*1e3, 3), n=len(e['t'])) for j, e in enumerate(ev)]
    er = pd.DataFrame(er); er.to_csv(os.path.join(HERE, 'r2347-model-events.csv'), index=False)
    import json; json.dump(dict(r1=r1, r2=r2, J=J, L3=L3, epochs=epo.tolist(), errors=err[:13].tolist()), open(os.path.join(HERE, 'r2347-model-best.json'), 'w'))
    # timing: primaries against a line; secondary - primary interval per epoch
    pr = er[er.kind == 'P']; w = 1/pr.t_err_min**2
    A = np.c_[np.ones(len(pr)), pr.cycle]; c = np.linalg.lstsq(A*np.sqrt(w.values)[:, None], pr.t_mid*np.sqrt(w.values), rcond=None)[0]
    print(f'primaries on one line: P {c[1]:.6f} d; O - C (min) by sector: ' + ' '.join(f's{s} {(t - c[0] - c[1]*n)*1440:+.1f}' for s, t, n in zip(pr.sector, pr.t_mid, pr.cycle)))
    for k in range(3):
        mi = measured_interval(ev, tcs, k)
        print(f'  {EPOCH[k]}: secondary - primary interval {mi:.5f} d (phase {mi/P:.5f}); model {interval(epo[k,1], epo[k,2]):.5f} d')
    return r.x, ev


if __name__ == '__main__':
    main()
