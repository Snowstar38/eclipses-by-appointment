"""The long-box sweep's four shallow leads (TIC 429609973, 144394868, 38463534, 422151460) measured against a
whole-sector tide model instead of one P/2 harmonic per sector.

Light: QLP SAP flux, 30-min bins, every sector that tess-point lists and the public bucket holds (giant_long_box.load).
Tide model: harmonics 1..N of Gaia's orbital period with one shape for all sectors, a scale factor and a quadratic in
time per sector, fitted with conjunctions A and B masked and, for any other window tested (the controls A + P/4 and B + P/4, and
random windows), that window masked too, refitted for each; iterated six times. Masks reach D/2 + 0.5 d + 2 n sigma_P
beyond the predicted time (D the central duration (P/pi) arcsin((R1+R2)/a), n cycles from Gaia's reference epoch),
plus the search half-width for the extra window. The search half-width is 0.75 D + 2 n sigma_P, at least 1.5 d. In each window of each sector the
residual is scanned with a box of the central duration (centre within the window, step 0.05 d) on a linear
baseline over +-(D/2 + 1.5 d): depth and its error (residual rms). A conjunction counts as eclipsing when its boxes
in two or more sectors agree in depth within a factor of 2 with a false-alarm probability of 5% or less against random windows of the same sector (same box, same centre range, at least one duration from either conjunction), share one centre on a period within 3
sigma_P of Gaia's, and the controls' boxes are under half that depth. Every window is scored the same way, and the
same scan on 50 random windows per star (away from the four) gives the false-alarm depth distribution.

Run from the repository root: python3 reviews/duet-findings/yield/shallow_leads_tide.py [TIC ...]
(with TIC ids, those stars instead, written to shallow-leads-tide-<ids>.csv / -output.txt)
Needs numpy, pandas, astropy, tess-point. Writes shallow-leads-tide.csv and shallow-leads-tide-output.txt."""
import importlib.util, os, sys
import numpy as np, pandas as pd
from tess_stars2px import tess_stars2px_function_entry as s2p

HERE = 'reviews/duet-findings/yield/'
spec = importlib.util.spec_from_file_location('glb', HERE + 'giant_long_box.py')
glb = importlib.util.module_from_spec(spec); spec.loader.exec_module(glb)
STARS = [int(a) for a in sys.argv[1:]] or [429609973, 144394868, 38463534, 422151460]
TAG = '' if not sys.argv[1:] else '-' + '-'.join(sys.argv[1:])
ROWS = 'reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv'
GE = 'reviews/duet-findings/circularisation/giant-edge.csv'
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)
rng = np.random.default_rng(7)


def t_of_nu(r, nu):
    e = r.eccentricity; E = 2*np.arctan(np.sqrt((1 - e)/(1 + e))*np.tan(nu/2)); M = E - e*np.sin(E)
    return r.t_periastron + 389.0 + M/(2*np.pi)*r.period


def centres(r):
    """reference times (BTJD) of A, B and the two controls; controls a quarter period on in mean anomaly"""
    w = np.radians(r.arg_periastron); tA = t_of_nu(r, np.pi/2 - w); tB = t_of_nu(r, 3*np.pi/2 - w)
    return {'A': tA, 'B': tB, 'Actl': tA + r.period/4, 'Bctl': tB + r.period/4}


def sectors(r):
    out = s2p(1, r.ra, r.dec)
    return sorted(set(int(s) for s in out[3] if s > 0))


def tide_fit(T, F, S, ref, P, masks, N):
    ph = 2*np.pi*(T - ref)/P
    H = np.array([f(k*ph) for k in range(1, N + 1) for f in (np.cos, np.sin)]).T
    m = np.ones(len(T), bool)
    for c, hw in masks:
        x = ((T - c)/P + 0.5) % 1 - 0.5; m &= np.abs(x*P) > hw
    secs = np.unique(S); scale = {s: 1.0 for s in secs}; B = np.zeros(len(T)); shape = np.zeros(len(T))
    for _ in range(6):
        sc = np.array([scale[s] for s in S])
        c = np.linalg.lstsq((H*sc[:, None])[m], (F - B)[m], rcond=None)[0]; shape = H @ c
        B = np.zeros(len(T))
        for s in secs:
            k = S == s; tau = (T[k] - T[k].mean())/10
            A = np.vstack([shape[k], np.ones(k.sum()), tau, tau**2]).T
            q = np.linalg.lstsq(A[m[k]], F[k][m[k]], rcond=None)[0]
            scale[s] = q[0]; B[k] = q[1] + q[2]*tau + q[3]*tau**2
    sc = np.array([scale[s] for s in S])
    return F - B - sc*shape, sc*shape, scale


def box_scan(t, y, c, hw, D):
    best = None
    for tc in np.arange(c - hw, c + hw + 1e-9, 0.05):
        sel = np.abs(t - tc) < D/2 + 1.5
        if sel.sum() < 40: continue
        tt, yy = t[sel], y[sel]; inb = np.abs(tt - tc) < D/2
        if inb.sum() < 0.6*D*48 or (tt < tc - D/2).sum() < 15 or (tt > tc + D/2).sum() < 15: continue
        A = np.vstack([np.ones_like(tt), tt - tc, -inb.astype(float)]).T
        q, *_ = np.linalg.lstsq(A, yy, rcond=None); res = yy - A @ q
        rms = np.std(res[~inb]); err = rms/np.sqrt(inb.sum()/4)        # 2-h correlated blocks
        if best is None or q[2]/err > best[2]: best = (tc, q[2], q[2]/err, err)
    return best


def main():
    g = pd.read_csv(ROWS).set_index('tic'); ge = pd.read_csv(GE).set_index('tic')
    rows = []
    for tic in STARS:
        r = g.loc[tic]; e = ge.loc[tic]; P = r.period
        R2 = max(e.M2, 0.08)**0.8; D = P/np.pi*np.arcsin(min(1, (e.R1 + R2)/e.a_Rsun))
        cen = centres(r); secs = sectors(r)
        T, F, S = [], [], []
        for s in secs:
            z = glb.load(tic, s)
            if z is None: continue
            T.append(z[0]); F.append(z[1]); S.append(np.full(len(z[0]), s))
        T, F, S = np.concatenate(T), np.concatenate(F), np.concatenate(S)
        got = sorted(set(S.tolist()))
        P_(f'TIC {tic}: P {P:.4f} +- {r.period_error:.4f} d, e {r.eccentricity:.3f}, sig {r.significance:.1f}, R1 {e.R1:.1f}, '
           f'M2 {e.M2:.2f}, central duration {24*D:.1f} h; sectors {got} (tess-point {secs})')
        def hw_at(t, c):
            n = abs(round((t - c)/P)); return max(1.5, 0.75*D + 2*n*r.period_error)
        tmid = np.median(T)
        def mhw(c0):   # mask half-width about a window centre: half the duration, 0.5 d, and the period drift
            return D/2 + 0.5 + 2*abs(round((tmid - c0)/P))*r.period_error
        base = [(cen['A'], mhw(cen['A'])), (cen['B'], mhw(cen['B']))]
        hwr = hw_at(tmid, cen['A'])
        for N in (2, 4):
            R0, tide, _ = tide_fit(T, F, S, cen['A'], P, base, N)
            amp = 1e3*(np.percentile(tide, 95) - np.percentile(tide, 5))/2
            def one(kind, s, c, hw, n):
                ks = S == s
                R, _, _ = tide_fit(T, F, S, cen['A'], P, base + [(c, D/2 + hw)], N) if kind not in ('A', 'B') else (R0, 0, 0)
                b = box_scan(T[ks], R[ks], c, hw, D)
                if b is not None:
                    rows.append(dict(tic=tic, N=N, kind=kind, sector=s, cycle=int(n), pred=c, tc=b[0], depth_ppt=1e3*b[1],
                                     snr=b[2], err_ppt=1e3*b[3], tide_ppt=amp))
            for k, c0 in cen.items():
                for n in np.arange(np.round((T.min() - c0)/P), np.round((T.max() - c0)/P) + 1):
                    c = c0 + n*P; k_ = (T > c - 2) & (T < c + 2)
                    if k_.sum() < 40: continue
                    one(k, int(np.bincount(S[k_]).argmax()), c, hw_at(c, c0), n)
            for s in got:
                ks = S == s; tried = kept = 0
                while kept < 40 and tried < 400:
                    tried += 1; t0 = rng.uniform(T[ks].min() + hwr, T[ks].max() - hwr)
                    if any(abs(((t0 - c)/P + 0.5) % 1 - 0.5)*P < D for c in (cen['A'], cen['B'])): continue
                    kept += 1; one('rand', s, t0, hwr, 0)
    d = pd.DataFrame(rows); d.to_csv(HERE + f'shallow-leads-tide{TAG}.csv', index=False, float_format='%.4f')
    for tic in STARS:
        P = g.loc[tic].period; sp = g.loc[tic].period_error
        P_(f'TIC {tic}')
        for N in (2, 4):
            q = d[(d.tic == tic) & (d.N == N)]
            P_(f'  N={N} (tide half-range {q.tide_ppt.iloc[0]:.1f} ppt)')
            rq = q[q.kind == 'rand']
            def fap(a):
                r = rq[rq.sector == a.sector].depth_ppt
                return np.mean(r >= a.depth_ppt) if len(r) else np.nan
            q = q.assign(fap=[fap(a) for a in q.itertuples()])
            for k in ('A', 'B', 'Actl', 'Bctl'):
                z = q[q.kind == k]
                P_(f'    {k:4s}: ' + '; '.join(f's{int(a.sector)} {a.depth_ppt:+.1f} ppt ({a.tc - a.pred:+.2f} d; random-window FAP {a.fap:.2f})' for a in z.itertuples()))
            P_('    random windows per sector, 90th percentile depth: ' + ', '.join(f's{s} {np.percentile(g.depth_ppt, 90):.1f}' for s, g in rq.groupby('sector')))
            for k in ('A', 'B'):
                z = q[(q.kind == k) & (q.fap <= 0.05)]
                ctl = q[q.kind == k + 'ctl']
                if len(z) >= 2:
                    ratio = z.depth_ppt.max()/z.depth_ppt.min()
                    # one period through the significant centres
                    tcs = z.tc.values; cyc = np.round((tcs - tcs[0])/P); i = np.argmax(np.abs(cyc))
                    Pfit = (tcs[i] - tcs[0])/cyc[i] if cyc[i] else np.nan
                    resid = tcs - (tcs[0] + cyc*Pfit) if np.isfinite(Pfit) else tcs*0
                    ok = (ratio <= 2) & (abs(Pfit - P) < 3*sp + 1e-9) & (np.abs(resid).max() < 0.3) & (ctl.depth_ppt < z.depth_ppt.median()/2).all()
                    P_(f'    {k}: {len(z)} boxes with random-window FAP <= 0.05, depth ratio {ratio:.2f}, period {Pfit:.4f} (Gaia {P:.4f} +- {sp:.4f}), '
                       f'centre scatter {24*np.abs(resid).max():.1f} h, controls {", ".join(f"{x:+.1f}" for x in ctl.depth_ppt)} -> {"PASS" if ok else "fail"}')
                else:
                    P_(f'    {k}: {len(z)} boxes with random-window FAP <= 0.05 -> fail')
    open(HERE + f'shallow-leads-tide{TAG}-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
