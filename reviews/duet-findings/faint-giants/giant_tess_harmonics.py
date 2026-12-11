"""The faint giants' TESS eclipses with the orbit's light variation taken out first.
giant_tess.py fits each eclipse on a straight-line baseline over +-2.5 T14. These giants nearly fill a/R1 of 3-15 and
their companions are 0.3-1 times their mass, so the light varies with the orbit (ellipsoidal, at P/2, with minima at
both conjunctions; reflection and beaming at P), by up to several per cent. At a conjunction the ellipsoidal minimum
curves the baseline down under the eclipse, and a straight line across it hands that curvature to the eclipse.

Here, per QLP sector (giant_tess.qlp: SAP_FLUX, quality 0), the light outside both eclipse windows (|t - t_conj| >
0.75 T14 + 0.1 d, at the event times giant_tess.py measured) is fitted with the first two orbital harmonics (common
to the sector) and a straight line per TESS orbit (split at the sector's largest gap); the harmonics are divided out
and every event is then fitted exactly as giant_tess.py does (its model, window and free scale/shift/line).
The second harmonic's amplitude (half peak to peak, cos 2 phi from conjunction A) is set against the ellipsoidal
amplitude the eclipse fit predicts, alpha (M2/M1) (R1/a)^3 sin^2 i with alpha = 1.15 (giant-eclipse-fits.csv; none
where the fit's masses are not both positive).
A sector fit is kept where it spans at least 0.6 P outside the windows.

Run from the repository root (numpy, pandas, scipy, network for uncached QLP):
  python3 reviews/duet-findings/faint-giants/giant_tess_harmonics.py
Writes giant-tess-harmonics-events.csv, giant-tess-harmonics.csv and giant-tess-harmonics-output.txt here.
With EBA_FITS=giant-eclipse-fits-mask.csv (giant_eclipse_fit.py with EBA_MASK_T14=1) the predicted depths come from
that fit and the files end in -mask."""
import os, importlib.util, warnings
import numpy as np, pandas as pd
from scipy.optimize import least_squares
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/faint-giants/'
spec = importlib.util.spec_from_file_location('gt', HERE + 'giant_tess.py')
GT = importlib.util.module_from_spec(spec); spec.loader.exec_module(GT); gf = GT.gf
ALPHA = 1.15
FITS = os.environ.get('EBA_FITS', 'giant-eclipse-fits.csv'); SUF = '' if FITS == 'giant-eclipse-fits.csv' else '-' + FITS[len('giant-eclipse-fits-'):-4]
OUT = []
def P_(s=''): print(s, flush=True); OUT.append(str(s))


def fit_event(tt, ff, fr, Jt, kind, tc, e, w, smax):
    def mod(p):
        sc, sh, c0, c1 = p
        return c0 + c1 * (tt - tc) + sc * GT.one_event(fr.aR, fr.b0, fr.k, Jt, kind, tc + sh, tt, fr.P, e, w)
    sig = 1.4826 * np.median(np.abs(np.diff(ff))) / np.sqrt(2)
    best = None
    for sh0 in (-smax / 2, 0.0, smax / 2):
        res = least_squares(lambda p: (ff - 1 - mod(p)) / sig, [1.0, sh0, 0.0, 0.0], bounds=([-5, -smax, -1, -1], [5, smax, 1, 1]))
        if best is None or res.cost < best.cost: best = res
    rr = (ff - 1 - mod(best.x)) / sig; s2 = max(np.mean(rr ** 2), 1.0)
    try: er = np.sqrt(np.diag(np.linalg.pinv(best.jac.T @ best.jac) * s2))
    except Exception: er = [np.nan] * 4
    return best.x[0], er[0]


def harmonics(t, f, tA, P, mask):
    """f ~ line per TESS orbit + sum_{n=1,2} (a_n cos n phi + b_n sin n phi), phi = 2 pi (t - tA) / P, fitted where mask."""
    gap = np.argmax(np.diff(t)); orb = (np.arange(len(t)) > gap).astype(float) if np.diff(t)[gap] > 0.5 else np.zeros(len(t))
    ph = 2 * np.pi * (t - tA) / P; tm = t - t.mean()
    H = np.column_stack([np.cos(ph), np.sin(ph), np.cos(2 * ph), np.sin(2 * ph)])
    L = np.column_stack([1 - orb, (1 - orb) * tm, orb, orb * tm])
    A = np.column_stack([L, H])
    c, *_ = np.linalg.lstsq(A[mask], f[mask], rcond=None)
    model_h = H @ c[4:]
    r = f[mask] - A[mask] @ c; s = 1.4826 * np.median(np.abs(r - np.median(r)))
    cov = np.linalg.pinv(A[mask].T @ A[mask]) * s ** 2
    return model_h, c[4:], np.sqrt(np.diag(cov))[4:]


def main():
    T = pd.read_csv(HERE + 'giant-targets.csv').set_index('source_id')
    F = pd.read_csv(HERE + FITS).set_index('source_id')
    tic = pd.read_csv(HERE + 'giant-tess-tic.csv').set_index('source_id')
    EV0 = pd.read_csv(HERE + 'giant-tess-events.csv')
    EV, HS = [], []
    for sid, g in EV0.groupby('source_id'):
        fr = F.loc[sid]; tr = T.loc[sid]
        e = fr.e; w = tr.arg_periastron if np.isfinite(tr.arg_periastron) else 90.0
        fit = pd.Series(dict(aR=fr.aR, b0=fr.b0, k=fr.k, e=e, w=w, P=fr.P))
        T2 = np.sqrt(fr.T2_g * fr.T2_r) if np.isfinite(fr.T2_g * fr.T2_r) else 6000.0
        Jt = gf.bb(800e-9, T2) / gf.bb(800e-9, fr.T1)
        dur = GT.t14(fit); hw = 2.5 * dur; smax = max(0.3, 0.3 * dur)
        inc = np.arccos(np.clip(fr.b0 / fr.aR, -1, 1))
        ell_pred = ALPHA * (fr.M2 / fr.M1) * fr.aR ** -3 * np.sin(inc) ** 2 if (fr.M1 > 0 and fr.M2 > 0) else np.nan
        # conjunction times as TESS saw them (seen events' shifts; else the ZTF times)
        seen = g[g.scale > 3 * g.scale_err]
        tconj = {}
        for k, t0 in (('A', fr.tA), ('B', fr.tB)):
            h = seen[seen.kind == k]
            tconj[k] = (t0 + np.median(h.t_pred + h.shift_d - t0 - h.cycle * fr.P)) if len(h) else t0
        for s, gs in g.groupby('sector'):
            lc = GT.qlp(int(tic.loc[sid, 'tic']), int(s))
            if lc is None: continue
            t, f = lc
            mask = np.ones(len(t), bool)
            for k in 'AB':
                d = (t - tconj[k] + 0.5 * fr.P) % fr.P - 0.5 * fr.P
                mask &= np.abs(d) > 0.75 * dur + 0.1
            if mask.sum() < 50 or np.ptp(t[mask]) < 0.6 * fr.P: continue
            mh, c, ce = harmonics(t, f, tconj['A'], fr.P, mask)
            fh = f / (1 + mh)
            HS.append(dict(source_id=sid, sector=s, a1=c[0], b1=c[1], a2=c[2], b2=c[3], a2_err=ce[2], ell_pred=ell_pred,
                           amp2=np.hypot(c[2], c[3])))
            for r in gs.itertuples():
                m = np.abs(t - r.t_pred) < hw
                if m.sum() < 30: continue
                sc, se = fit_event(t[m], fh[m], fr, Jt, r.kind, r.t_pred, e, w, smax)
                EV.append(dict(source_id=sid, sector=s, kind=r.kind, cycle=r.cycle, scale_lin=r.scale, scale_lin_err=r.scale_err,
                               scale=sc, scale_err=se, clean=r.clean, ell_pred=ell_pred))
    EV = pd.DataFrame(EV); HS = pd.DataFrame(HS)
    EV.to_csv(HERE + 'giant-tess-harmonics-events' + SUF + '.csv', index=False, float_format='%.6g')
    HS.to_csv(HERE + 'giant-tess-harmonics' + SUF + '.csv', index=False, float_format='%.6g')
    P_(f'QLP sectors with a harmonic fit: {len(HS)} on {HS.source_id.nunique()} stars; events refitted {len(EV)}')
    # ellipsoidal amplitude: -a2 is the cos 2phi term's depth at conjunction (minimum at phi = 0, pi)
    hs = HS.groupby('source_id').apply(lambda h: pd.Series(dict(a2=np.average(h.a2, weights=h.a2_err ** -2),
                                                                 a2_err=(h.a2_err ** -2).sum() ** -0.5, ell_pred=h.ell_pred.iloc[0])))
    ok = hs[np.isfinite(hs.ell_pred) & (hs.ell_pred > 0)]
    rat = -ok.a2 / ok.ell_pred
    P_(f'second harmonic: minima at the conjunctions (a2 < 0) on {(ok.a2 < 0).sum()} of {len(ok)} stars '
       f'(beyond 3 sigma: {(ok.a2 < -3 * ok.a2_err).sum()}); measured / predicted ellipsoidal amplitude median {rat.median():.2f} '
       f'(16-84% {rat.quantile(.16):.2f}-{rat.quantile(.84):.2f})')
    P_()
    seen = EV[EV.scale_lin > 3 * EV.scale_lin_err]
    P_('depth scale (scale 1 = the ZTF fit\'s depth in TESS), events seen at > 3 sigma on the straight-line baseline:')
    for lab, h in (('all', seen), ('clean fits', seen[seen.clean])):
        for k in 'AB':
            hk = h[h.kind == k]
            per = hk.groupby('source_id').apply(lambda g: pd.Series(dict(
                lin=np.average(g.scale_lin, weights=g.scale_lin_err ** -2), harm=np.average(g.scale, weights=g.scale_err ** -2))))
            P_(f'  {lab:10s} {k}: {len(per)} stars, {len(hk)} events; per-star median: straight line {per.lin.median():.2f}, '
               f'harmonics out {per.harm.median():.2f} (16-84% {per.harm.quantile(.16):.2f}-{per.harm.quantile(.84):.2f})')
    P_()
    seen = seen[np.isfinite(seen.ell_pred)].copy(); seen['eg'] = pd.qcut(seen.ell_pred, 3)
    P_('by predicted ellipsoidal amplitude, thirds of the events (event medians):')
    for gname, h in seen.groupby('eg'):
        P_(f'  {gname}: straight line {h.scale_lin.median():.2f}, harmonics out {h.scale.median():.2f} ({len(h)})')
    per = seen.groupby('source_id').apply(lambda g: pd.Series(dict(lin=np.average(g.scale_lin, weights=g.scale_lin_err ** -2),
        harm=np.average(g.scale, weights=g.scale_err ** -2), ell=g.ell_pred.iloc[0])))
    per['eg'] = pd.qcut(per.ell, 3)
    P_('by predicted ellipsoidal amplitude, thirds of the stars (A and B together, per-star weighted means):')
    for gname, h in per.groupby('eg'):
        P_(f'  {gname}: {len(h)} stars; straight line {h.lin.median():.2f}, harmonics out {h.harm.median():.2f} '
           f'(16-84% {h.harm.quantile(.16):.2f}-{h.harm.quantile(.84):.2f})')
    cl = F[(F.k_err / F.k < 0.2) & (F.aR_err / F.aR < 0.2)]
    P_(f'ZTF fits\' depth error (2 k_err / k): median {(2 * F.k_err / F.k).median():.2f}, clean fits {(2 * cl.k_err / cl.k).median():.2f}')
    open(HERE + 'giant-tess-harmonics-output' + SUF + '.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
