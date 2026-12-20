"""R2347 (TIC 234527336): were the eclipses grazing, rather than absent, in 2018 (sectors 1 and 2)?
The physical model of r2347-model-best.json (r1, r2, J, L3; e sin w -0.004) is fitted to the 2018 light curves with one
|cos i| for both sectors, e cos w 0.124 (the 2020-25 secondary intervals extrapolated) and one time shift for the
primaries and one for the secondaries (each against the 2020-25 primary line, P 13.282375 d); depth then follows from
|cos i| alone. Light curves: TESS-SPOC PDCSAP (30-min; QLP's 30-min SAP gives the same dips but holds fewer complete windows), quality 0, each eclipse window (+-0.5 d)
divided by a line fitted to its points 0.15-0.5 d from the predicted centre. Sector 1's TESS-SPOC and QLP scatter (pointing
jitter, 6.9 ppt in the cubes) is kept but weighted by its own rms.
Run from the repository root:  python3 reviews/duet-findings/triples/r2347_2018.py > reviews/duet-findings/triples/r2347-2018-output.txt"""
import os, sys, json
import numpy as np
from astropy.io import fits
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'timing'))
import r2347_model as M, ruwe_all_sectors as ra
b = json.load(open(os.path.join(HERE, 'r2347-model-best.json')))
P, TP = 13.282375, 3159.121007 - 10*13.282375     # primary line of the 2020-25 QLP fit
ECW, ESW = 0.124, -0.004
DS = M.interval(ECW, ESW)
keys = {(ra.sector(k), ra.product(k)): k for k in ra.keys(M.TIC)}


def windows(prod):
    out = []
    for s in (1, 2):
        k = keys.get((s, prod))
        if not k: continue
        ra.load(k); d = fits.open(os.path.join(ra.CACHE, k.split('/')[-1]))[1].data
        col = 'PDCSAP_FLUX' if prod == 'tess-spoc' else 'SAP_FLUX'
        t, f = np.array(d['TIME'], float), np.array(d[col], float)
        m = np.isfinite(t) & np.isfinite(f) & (np.array(d['QUALITY']) == 0); t, f = t[m], f[m]/np.nanmedian(f[m])
        cad = float(np.median(np.diff(t)))
        for kind, off in (('P', 0.0), ('S', DS)):
            for n in range(int((t.min() - TP)/P) - 1, int((t.max() - TP)/P) + 2):
                tc = TP + n*P + off; w = np.abs(t - tc) < 0.5; dt = t[w] - tc
                oot = np.abs(dt) > 0.15
                if (dt[oot] < 0).sum() < 4 or (dt[oot] > 0).sum() < 4 or (np.abs(dt) < 0.08).sum() < 2: continue
                y = f[w]/np.polyval(np.polyfit(dt[oot], f[w][oot], 1), dt)
                out.append(dict(s=s, kind=kind, n=n, tc=tc, t=t[w], y=y, cad=cad, rms=float(np.std(y[oot]))))
    return out


def fit(ev, fixed_ci=None, start=None):
    def R(p):
        ci = fixed_ci if fixed_ci is not None else p[0]; r = []
        for e in ev:
            sh = p[1] if e['kind'] == 'P' else p[2]
            mdl = M.flux(e['t'] - e['tc'] - sh, e['kind'], ci, ECW, ESW, b['r1'], b['r2'], b['J'], b['L3'], e['cad'])
            r.append((e['y'] - mdl)/e['rms'])
        return np.concatenate(r)
    best = None
    starts = [start] if start is not None else [(c0, s0) for c0 in (0.080, 0.084, 0.087, 0.089) for s0 in (-0.05, 0.0, 0.05)]
    for c0, s0 in starts:
        if True:
            z = least_squares(R, [c0, s0, s0] if not isinstance(s0, tuple) else [c0, *s0], bounds=([0.05, -0.15, -0.15], [0.12, 0.15, 0.15]), x_scale=[1e-3, 3e-3, 3e-3])
            if best is None or z.cost < best.cost: best = z
    return best


if __name__ == '__main__':
    for prod in ('tess-spoc',):
        ev = windows(prod)
        print(f'{prod}: {len(ev)} eclipse windows: ' + ', '.join(f"s{e['s']} {e['kind']}{e['n']} (rms {e['rms']*1e3:.2f} ppt)" for e in ev))
        for label, sel in (('sectors 1+2', lambda e: True), ('sector 1 only', lambda e: e['s'] == 1), ('sector 2 only', lambda e: e['s'] == 2)):
            E = [e for e in ev if sel(e)]
            z = fit(E); flat = sum(np.sum(((e['y'] - 1)/e['rms'])**2) for e in E)
            ci, sp, ss = z.x
            dt = np.linspace(-0.2, 0.2, 801)
            dp = 1 - M.flux(dt, 'P', ci, ECW, ESW, b['r1'], b['r2'], b['J'], b['L3'], 0.0007).min()
            dsc = 1 - M.flux(dt, 'S', ci, ECW, ESW, b['r1'], b['r2'], b['J'], b['L3'], 0.0007).min()
            # 1-sigma range of |cos i| from the chi2 profile
            prof = []
            for c in np.arange(ci - 0.0012, ci + 0.00121, 0.0002):
                zz = fit(E, fixed_ci=c, start=(c, (sp, ss))); prof.append((c, 2*zz.cost))
            prof = np.array(prof); okc = prof[prof[:, 1] <= min(prof[:, 1].min(), 2*z.cost) + 1, 0]
            print(f'  {label}: chi2 {2*z.cost:.1f} against {flat:.1f} with no eclipse (delta {flat - 2*z.cost:.1f}, 3 parameters); '
                  f'|cos i| {ci:.4f} (1-sigma {okc.min():.4f}-{okc.max():.4f}; eclipses vanish at {b["r1"]+b["r2"]:.4f}); '
                  f'primary {dp*1e3:.1f} ppt, secondary {dsc*1e3:.1f} ppt deep; shifts P {sp*1440:+.0f} min, S {ss*1440:+.0f} min')
