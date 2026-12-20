"""R2502 (TIC 334486349, 13.80 d): the physical eclipse model of r2347_model.py (two limb-darkened spheres, linear
limb darkening 0.45, Keplerian orbit) over all its QLP eclipses, to measure how the pair's inclination and periastron move.
Data: QLP SAP flux of sectors 16, 17, 18, 24, 57, 58, 77, 78, 83 and 84 (quality 0), every primary and secondary with
points on both sides, each divided by a line fitted 0.36-0.60 d from its centre (T14 9-12 h). Epochs: 2019.8 (16-18),
2020.3 (24), 2022.8 (57-58), 2024.3 (77-78), 2024.8 (83-84). Shared: r1, r2, J, L3; per epoch: cos i, e sin w, and e cos w
tied to the epoch's mean secondary-minus-primary interval; per eclipse: its own mid-time.
Run from the repository root:  python3 reviews/duet-findings/triples/r2502_model.py > reviews/duet-findings/triples/r2502-model-output.txt
Writes r2502-model-events.csv and r2502-model-epochs.csv next to this script. Needs numpy, scipy, astropy; network."""
import os, sys, math, json
import numpy as np, pandas as pd
from astropy.io import fits
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'timing'))
import r2347_model as M, ruwe_all_sectors as ra

TIC = 334486349; P = 13.801377756; T0 = 3137.4152398; PH2 = 0.44670
M.P = P
SECTORS = {16: 0, 17: 0, 18: 0, 24: 1, 57: 2, 58: 2, 77: 3, 78: 3, 83: 4, 84: 4}
EPOCH = ['2019.8', '2020.3', '2022.8', '2024.3', '2024.8']; NE = len(EPOCH)
HWIN, OOT = 0.60, 0.36


def load():
    ks = {ra.sector(k): k for k in ra.keys(TIC) if ra.product(k) == 'qlp'}; ev = []
    for s, ep in SECTORS.items():
        if s not in ks: continue
        ra.load(ks[s]); d = fits.open(os.path.join(ra.CACHE, ks[s].split('/')[-1]))[1].data
        t, f = np.array(d['TIME'], float), np.array(d['SAP_FLUX'], float)
        m = np.isfinite(t) & np.isfinite(f) & (np.array(d['QUALITY']) == 0); t, f = t[m], f[m]; cad = float(np.median(np.diff(t)))
        for kind, ph in (('P', 0.0), ('S', PH2)):
            for n in range(int((t.min() - T0)/P) - 2, int((t.max() - T0)/P) + 2):
                tc = T0 + (n + ph)*P; w = np.abs(t - tc) < HWIN; dt = t[w] - tc
                if (dt < -OOT).sum() < 5 or (dt > OOT).sum() < 5 or ((dt > -0.25) & (dt < -0.05)).sum() < 3 or ((dt > 0.05) & (dt < 0.25)).sum() < 3: continue
                oot = np.abs(dt) > OOT; c = np.polyfit(dt[oot], f[w][oot], 1)
                ev.append(dict(sector=s, epoch=ep, kind=kind, cycle=n, tc0=tc, t=t[w], y=f[w]/np.polyval(c, dt), cad=cad))
    return ev


def measured_interval(ev, tcs, k):
    s = [tcs[j] - (T0 + e['cycle']*P) for j, e in enumerate(ev) if e['epoch'] == k and e['kind'] == 'S']
    q = [tcs[j] - (T0 + e['cycle']*P) for j, e in enumerate(ev) if e['epoch'] == k and e['kind'] == 'P']
    return (np.mean(s) - np.mean(q)) if s and q else None


def resid(p, ev, sig):
    r1, r2, J, L3 = p[:4]; epo = np.reshape(p[4:4 + 3*NE], (NE, 3)); tcs = p[4 + 3*NE:]
    out = []
    for k in range(NE):
        mi = measured_interval(ev, tcs, k)
        out.append(np.array([(mi - M.interval(epo[k, 1], epo[k, 2]))/M.SIG_INT if mi is not None else 0.0]))
    for j, e in enumerate(ev):
        ci, ecw, esw = epo[e['epoch']]
        out.append((e['y'] - M.flux(e['t'] - tcs[j], e['kind'], ci, ecw, esw, r1, r2, J, L3, e['cad']))/sig[j])
    return np.concatenate(out)


def main():
    ev = load(); print(f'R2502 / TIC 334486349: {len(ev)} eclipses in QLP sectors {sorted(set(e["sector"] for e in ev))}; '
                       + ', '.join(f'{EPOCH[k]}: {sum(1 for e in ev if e["epoch"] == k and e["kind"] == "P")} P + {sum(1 for e in ev if e["epoch"] == k and e["kind"] == "S")} S' for k in range(NE)))
    ecw0 = (math.pi/2)*(PH2 - 0.5)
    best = None
    for esw0 in (-0.09, 0.09):
        sig = np.ones(len(ev))*1e-3
        p0 = [0.035, 0.035, 0.6, 0.05] + [0.04, ecw0, esw0]*NE + [e['tc0'] for e in ev]
        lo = [0.005, 0.005, 0.05, 0.0] + [-0.2, -0.3, -0.3]*NE + [e['tc0'] - 0.1 for e in ev]
        hi = [0.12, 0.12, 3.0, 0.8] + [0.2, 0.3, 0.3]*NE + [e['tc0'] + 0.1 for e in ev]
        xs = [1e-3, 1e-3, 0.01, 0.01] + [1e-3, 1e-3, 3e-3]*NE + [3e-4]*len(ev)
        for it in range(2):
            r = least_squares(resid, p0, args=(ev, sig), bounds=(lo, hi), x_scale=xs, max_nfev=300)
            k = NE; nsig = []
            for j, e in enumerate(ev):
                m = len(e['t']); nsig.append(np.std(r.fun[k:k + m])*sig[j]); k += m
            sig = np.array(nsig); p0 = r.x
        print(f'  start e sin w {esw0:+.2f}: chi2 {np.sum(r.fun**2):.0f}')
        if best is None or np.sum(r.fun**2) < np.sum(best[0].fun**2): best = (r, sig)
    r, sig = best
    err = np.sqrt(np.diag(np.linalg.pinv(r.jac.T @ r.jac)))
    r1, r2, J, L3 = r.x[:4]; epo = np.reshape(r.x[4:4 + 3*NE], (NE, 3)); E = np.reshape(err[4:4 + 3*NE], (NE, 3)); tcs = r.x[4 + 3*NE:]
    print(f'chi2 {np.sum(r.fun**2):.0f} for {len(r.fun)} points; per-eclipse noise {1e3*np.median(sig):.2f} ppt (median)')
    print(f'shared: r1 {r1:.4f} +- {err[0]:.4f}, r2 {r2:.4f} +- {err[1]:.4f}, r1+r2 {r1+r2:.4f}, J {J:.3f} +- {err[2]:.3f}, L3 {L3:.3f} +- {err[3]:.3f}')
    rows = []
    for k in range(NE):
        ci, ecw, esw = epo[k]
        print(f'  {EPOCH[k]}: |cos i| {abs(ci):.4f} +- {E[k,0]:.4f} (impact {abs(ci)/(r1+r2):.2f} of r1+r2)  e cos w {ecw:+.4f}  e sin w {esw:+.4f} +- {E[k,2]:.4f}  e {math.hypot(ecw, esw):.3f}  w {math.degrees(math.atan2(esw, ecw))%360:.1f}')
        rows.append(dict(epoch=EPOCH[k], cos_i=abs(ci), cos_i_err=E[k, 0], ecosw=ecw, esinw=esw, esinw_err=E[k, 2]))
    pd.DataFrame(rows).to_csv(os.path.join(HERE, 'r2502-model-epochs.csv'), index=False)
    er = pd.DataFrame([dict(sector=e['sector'], epoch=EPOCH[e['epoch']], kind=e['kind'], cycle=e['cycle'], t_mid=round(tcs[j], 6),
                            t_err_min=round(err[4 + 3*NE + j]*1440, 3), noise_ppt=round(sig[j]*1e3, 3), n=len(e['t'])) for j, e in enumerate(ev)])
    er.to_csv(os.path.join(HERE, 'r2502-model-events.csv'), index=False)
    pr = er[er.kind == 'P']; c = np.polyfit(pr.cycle, pr.t_mid, 1, w=1/pr.t_err_min)
    er['oc_min'] = (er.t_mid - np.polyval(c, er.cycle) - np.where(er.kind == 'S', PH2*P, 0))*1440
    print(f'primaries on one line, P {c[0]:.6f} d; O - C (min; secondaries against the line plus {PH2} P):')
    for k in range(NE):
        g = er[er.epoch == EPOCH[k]].sort_values('t_mid')
        print(f'  {EPOCH[k]}: ' + ' '.join(f"{kd}{cy} {oc:+.1f}" for kd, cy, oc in zip(g.kind, g.cycle, g.oc_min)))
    json.dump(dict(r1=r1, r2=r2, J=J, L3=L3, epochs=epo.tolist()), open(os.path.join(HERE, 'r2502-model-best.json'), 'w'))


if __name__ == '__main__':
    main()
