"""TIC 422151460: the time of each eclipse event, from the physical model of tic422151460_model.py with one time shift
per event.

The model of tic422151460_model.py (batman on Gaia's P, e and omega; whole-sector tide of order N = 2 and 4; linear baseline
per event) is fitted first with one transit time; then every event gets its own shift (the shape, a/R1, R2/R1, b and the
occultation depth held at the joint fit, baselines refitted), and the shift's error is where chi2 (scaled to the
residual rms) rises by 1, and from the spread of the shift over three baseline half-widths (2.5, 3.5, 4.5 d). Event times are what a
joint radial-velocity and eclipse fit (tic422151460_rv_joint.py) uses.

Run from the repository root: python3 reviews/duet-findings/yield/tic422151460_times.py
Needs numpy, scipy, pandas, astropy, tess-point, batman-package. Writes tic422151460-times.csv and -times-output.txt."""

import importlib.util, sys
import numpy as np, pandas as pd, batman
from scipy.optimize import least_squares

HERE = 'reviews/duet-findings/yield/'
spec = importlib.util.spec_from_file_location('slt', HERE + 'shallow_leads_tide.py')
slt = importlib.util.module_from_spec(spec); a_ = sys.argv; sys.argv = a_[:1]; spec.loader.exec_module(slt); sys.argv = a_
TIC = 422151460
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)

g = pd.read_csv(slt.ROWS).set_index('tic').loc[TIC]; ge = pd.read_csv(slt.GE).set_index('tic').loc[TIC]
P, e, w = g.period, g.eccentricity, g.arg_periastron
cen = slt.centres(g)
T, F, S = [], [], []
for s in slt.sectors(g):
    z = slt.glb.load(TIC, s)
    if z is None: continue
    T.append(z[0]); F.append(z[1]); S.append(np.full(len(z[0]), s))
T, F, S = np.concatenate(T), np.concatenate(F), np.concatenate(S)
D = P/np.pi*np.arcsin(min(1, (ge.R1 + max(ge.M2, 0.08)**0.8)/ge.a_Rsun)); hw = 2.97
K1 = g.semi_amplitude_primary
fM = 1.0361e-7*(1 - e**2)**1.5*K1**3*P                        # mass function, Msun
a1 = 1.9758e-2*np.sqrt(1 - e**2)*K1*P                         # a1 sin i, Rsun
P_(f'TIC {TIC}: P {P:.5f} d, e {e:.3f}, omega {w:.1f} deg, K1 {K1:.2f} km/s, f(M) {fM:.4f} Msun, a1 sin i {a1:.2f} Rsun, '
   f'photometric R1 {ge.R1:.2f} Rsun, edge-table M2 {ge.M2:.2f} Msun, a {ge.a_Rsun:.1f} Rsun (a/R1 {ge.a_Rsun/ge.R1:.2f})')


def events(R, hwb=3.5):
    out = []
    for k, c0 in (('A', cen['A']), ('B', cen['B'])):
        for n in np.arange(np.round((T.min() - c0)/P) - 1, np.round((T.max() - c0)/P) + 2):
            c = c0 + n*P; m = np.abs(T - c + 0.5) < hwb
            if m.sum() > 100 and (np.abs(T - c + 0.5) < 0.5).sum() > 10: out.append((k, int(S[m][0]), T[m], R[m]))
    return out


def model(p, ev, which=('A', 'B')):
    t0, aR, k, b, fp = p[:5]
    inc = np.degrees(np.arccos(min(0.999, b/aR*(1 + e*np.sin(np.radians(w)))/(1 - e**2))))
    bp = batman.TransitParams(); bp.t0 = t0; bp.per = P; bp.rp = k; bp.a = aR; bp.inc = inc; bp.ecc = e; bp.w = w
    bp.u = [0.55, 0.15]; bp.limb_dark = 'quadratic'; bp.fp = fp
    m0 = batman.TransitModel(bp, np.array([t0])); bp.t_secondary = m0.get_t_secondary(bp)
    res = []
    for i, (kind, s, t, y) in enumerate(ev):
        base = p[5 + 2*i] + p[6 + 2*i]*(t - t.mean())
        if kind == 'A':
            f = batman.TransitModel(bp, t, supersample_factor=3, exp_time=0.0208).light_curve(bp) - 1 if 'A' in which else 0*t
        else:
            f = (batman.TransitModel(bp, t, transittype='secondary', supersample_factor=3, exp_time=0.0208).light_curve(bp) - 1 - fp
                 if 'B' in which else 0*t)
        res.append(y - base - f)
    return np.concatenate(res)



def model_shift(q, ev, base, sh):
    """base: global params (t0, aR, k, b, fp); q: per-event baselines (2 each); sh: per-event shifts"""
    t0, aR, k, b, fp = base
    inc = np.degrees(np.arccos(min(0.999, b/aR*(1 + e*np.sin(np.radians(w)))/(1 - e**2))))
    res = []
    for i, (kind, s, t, y) in enumerate(ev):
        bp = batman.TransitParams(); bp.t0 = t0 + sh[i]; bp.per = P; bp.rp = k; bp.a = aR; bp.inc = inc; bp.ecc = e; bp.w = w
        bp.u = [0.55, 0.15]; bp.limb_dark = 'quadratic'; bp.fp = fp
        m0 = batman.TransitModel(bp, np.array([bp.t0])); bp.t_secondary = m0.get_t_secondary(bp)
        bl = q[2*i] + q[2*i + 1]*(t - t.mean())
        if kind == 'A': f = batman.TransitModel(bp, t, supersample_factor=3, exp_time=0.0208).light_curve(bp) - 1
        else: f = batman.TransitModel(bp, t, transittype='secondary', supersample_factor=3, exp_time=0.0208).light_curve(bp) - 1 - fp
        res.append(y - bl - f)
    return np.concatenate(res)

rows = []
for N in (2, 4):
    masks = [(cen['A'] - 0.5, D/2 + 0.5 + hw), (cen['B'] - 0.5, D/2 + 0.5 + hw)]
    R, _, _ = slt.tide_fit(T, F, S, cen['A'], P, masks, N)
    ev = events(R); nb = 2*len(ev)
    p0 = [cen['A'] - 0.5 + P*np.round((3525 - cen['A'])/P), ge.a_Rsun/ge.R1, 0.055, 0.3, 0.002] + [0.0]*nb
    lo = [p0[0] - 1.0, 2.0, 0.01, 0.0, 0.0] + [-1]*nb; hi = [p0[0] + 1.0, 20.0, 0.2, 1.1, 0.02] + [1]*nb
    best = None
    for b0 in (0.1, 0.4, 0.7):
        for a0 in (5.0, 7.0, 9.0):
            q = list(p0); q[3] = b0; q[1] = a0
            r = least_squares(lambda p: model(p, ev), q, bounds=(lo, hi))
            if best is None or r.cost < best.cost: best = r
    base = best.x[:5]
    P_(f'N={N}: joint transit time {base[0]:.3f}, a/R1 {base[1]:.2f}, R2/R1 {base[2]:.4f}, b {base[3]:.2f}, share {1e3*base[4]:.2f} ppt')
    for hwb in (2.5, 3.5, 4.5):
        evh = events(R, hwb)
        for i, (kind, s, t, y) in enumerate(evh):
            A = np.vstack([np.ones_like(t), t - t.mean()]).T
            def chi(g):
                f = model_shift([0, 0], [evh[i]], base, [g])          # y minus eclipse
                c = np.linalg.lstsq(A, f, rcond=None)[0]; return np.sum((f - A @ c)**2)
            grid = np.arange(-1.5, 1.5001, 0.01); c2 = np.array([chi(g_) for g_ in grid])
            j = int(np.argmin(c2)); fine = np.arange(grid[j] - 0.02, grid[j] + 0.02001, 0.001)
            cf = np.array([chi(g_) for g_ in fine]); k = int(np.argmin(cf)); sh0 = fine[k]
            n = len(t); s2 = cf[k]/(n - 3)
            c0 = np.linalg.lstsq(A, y, rcond=None)[0]; dchi = (np.sum((y - A @ c0)**2) - cf[k])/s2
            # 1-sigma: where chi2/s2 rises by 1 (grid of 0.001 d either side)
            wide = np.arange(sh0 - 0.6, sh0 + 0.6001, 0.002); cw = np.array([chi(g_) for g_ in wide])/s2 - cf[k]/s2
            inside = wide[cw <= 1.0]; er = 0.5*(inside.max() - inside.min()) if len(inside) else np.nan
            class _R: pass
            rr = _R(); rr.x = [sh0]
            # absolute time of this event
            if kind == 'A': tref = base[0] + P*np.round((t.mean() - base[0])/P)
            else:
                bp = batman.TransitParams(); bp.t0 = base[0]; bp.per = P; bp.rp = base[2]; bp.a = base[1]; bp.ecc = e; bp.w = w
                bp.inc = 89.9; bp.u = [0.55, 0.15]; bp.limb_dark = 'quadratic'; bp.fp = base[4]
                ts = batman.TransitModel(bp, np.array([base[0]])).get_t_secondary(bp)
                tref = ts + P*np.round((t.mean() - ts)/P)
            tev = tref + rr.x[0]
            rows.append(dict(N=N, hw=hwb, kind=kind, sector=s, t_event=tev, err=er, shift=rr.x[0], dchi2=dchi,
                             cover=int((np.abs(t - tev) < 0.5).sum())))
            P_(f'  hw {hwb}: {kind} s{s}: BTJD {tev:.3f} +- {er:.3f} (shift {rr.x[0]:+.3f} d), Delta chi2 vs flat {dchi:.1f}, '
               f'{rows[-1]["cover"]} bins within 0.5 d')
df = pd.DataFrame(rows); df.to_csv(HERE + 'tic422151460-times.csv', index=False, float_format='%.4f')
P_('summary (median over N and baseline width; spread = half the range):')
for (k, s), g_ in df.groupby(['kind', 'sector']):
    P_(f'  {k} s{s}: BTJD {g_.t_event.median():.3f}, formal +- {g_.err.median():.3f}, spread {0.5*(g_.t_event.max() - g_.t_event.min()):.3f}, '
       f'Delta chi2 {g_.dchi2.min():.0f}-{g_.dchi2.max():.0f}')
open(HERE + 'tic422151460-times-output.txt', 'w').write('\n'.join(OUT) + '\n')
