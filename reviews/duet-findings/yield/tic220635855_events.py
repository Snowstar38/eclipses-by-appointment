"""TIC 220635855 (Gaia DR3 5358947728797966592; SB1, P = 55.5131 +- 0.0163 d, e = 0.027, K1 = 32.6 km/s, significance 85.5;
G 11.91, BP-RP 1.50, parallax 0.620 mas): its eclipses in QLP.
Each event is fitted on QLP SAP_FLUX (quality 0, 30-min bins) with a trapezoid (depth, centre, total duration T14, ingress
tau) on a quadratic baseline over +-(T14/2 + 2.5 d), by least squares over a grid in centre, T14 and tau with the
depth and baseline linear. Events: the flat-bottomed dips the conjunction fits found at Gaia's conjunction B
(sectors 10, 36, 63) and the shallower ones at conjunction A (sectors 9, 37, 90). A linear ephemeris is fitted to the B
centres; the A centres are compared with it at half a period, and both with Gaia's period and conjunction times
(Gaia's elements sampled with their errors, independently).
Run from the repository root (numpy, pandas, astropy; QLP files from the public bucket via conjunction_transits.load):
python3 reviews/duet-findings/yield/tic220635855_events.py. Writes tic220635855-events.csv and -output.txt here.
"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/yield')
import conjunction_transits as C

HERE = 'reviews/duet-findings/yield'; TIC = 220635855
GAIA = dict(P=55.513117677807045, eP=0.01629981, e=0.027222493279955462, ee=0.012836425, w=13.972724879506288, ew=32.79118,
            Tp=-14.115198500193035, eTp=5.076166)   # T_p in days from J2016.0 (BTJD = JD - 2457000; J2016.0 = JD 2457389.0)
EVENTS = [('B', 10, 1579.75), ('B', 36, 2301.20), ('B', 63, 3022.75), ('A', 9, 1552.06), ('A', 37, 2329.0), ('A', 90, 3772.06)]


def model(t, t0, D, tau):
    x = np.abs(t - t0); m = np.zeros_like(t)
    m[x <= D/2 - tau] = 1.0
    sl = (x > D/2 - tau) & (x < D/2); m[sl] = (D/2 - x[sl])/tau
    return m


def fit(t, y, tc, Ds, taus, span=1.0):
    best = None
    for t0 in np.arange(tc - span, tc + span + 1e-9, 0.01):
        for D in Ds:
            sel = np.abs(t - t0) < D/2 + 2.5
            tt, yy = t[sel], y[sel]
            if np.sum((tt - t0) < -D/2) < 20 or np.sum((tt - t0) > D/2) < 20 or np.sum(np.abs(tt - t0) < D/2) < 0.6*D*48: continue
            x = tt - t0
            for tau in taus:
                if tau >= D/2: continue
                A = np.vstack([np.ones_like(x), x, x*x, -model(tt, t0, D, tau)]).T
                c, res, *_ = np.linalg.lstsq(A, yy, rcond=None)
                r = yy - A@c; chi = np.sum(r*r)
                if best is None or chi < best[0]:
                    s2 = chi/(len(yy) - 4); cov = s2*np.linalg.inv(A.T@A)
                    best = (chi, t0, D, tau, c[3], np.sqrt(cov[3, 3]), np.sqrt(s2), len(yy))
    return best


def conj_times(n=20000, seed=1):
    rng = np.random.default_rng(seed); g = GAIA
    P = rng.normal(g['P'], g['eP'], n); e = np.abs(rng.normal(g['e'], g['ee'], n)); w = np.radians(rng.normal(g['w'], g['ew'], n))
    Tp = rng.normal(g['Tp'], g['eTp'], n) + 389.0    # to BTJD
    out = {}
    for k, nu in (('A', np.pi/2 - w), ('B', 3*np.pi/2 - w)):
        E = 2*np.arctan(np.sqrt((1 - e)/(1 + e))*np.tan(nu/2)); M = E - e*np.sin(E)
        out[k] = (Tp + P*M/(2*np.pi), P)
    return out


def main():
    a, keys = C.meta(TIC); lcs = {}
    for k in keys:
        s = int(k.split('/s00')[1][:2]) if '/s00' in k else int(k.split('/s0')[1][:3])
        try: L = C.load(k)
        except Exception: continue
        if L is not None: lcs[s] = L
    out = open(os.path.join(HERE, 'tic220635855-events-output.txt'), 'w')
    print(f'QLP sectors on the bucket: {sorted(lcs)}; the search\'s windows: ' +
          ', '.join(f'{w["kind"]} s{w["sector"]} {w["tc"]:.2f}+-{w["hw"]:.1f}' for w in a['windows']), file=out)
    rows = []
    for kind, s, tc in EVENTS:
        t, y, bk = lcs[s]
        b = fit(t, y, tc, np.arange(1.8, 3.41, 0.05), np.arange(0.1, 0.71, 0.05))
        if b is None: print(f'{kind} s{s}: no fit', file=out); continue
        chi, t0, D, tau, dep, edep, rms, n = b
        sel = np.abs(t - t0) < D/2 + 2.5
        bb = fit(t[sel], bk[sel], t0, [D], [tau], span=0.0)
        # centre error: chi2 + 1 along t0 at the best D, tau
        grid = np.arange(t0 - 0.3, t0 + 0.3001, 0.002); chis = []
        for tt0 in grid:
            ss = np.abs(t - tt0) < D/2 + 2.5; tt, yy = t[ss], y[ss]; x = tt - tt0
            A = np.vstack([np.ones_like(x), x, x*x, -model(tt, tt0, D, tau)]).T
            c, *_ = np.linalg.lstsq(A, yy, rcond=None); chis.append(np.sum((yy - A@c)**2)/rms**2)
        chis = np.array(chis); ok = grid[chis < chis.min() + 1]
        rows.append(dict(kind=kind, sector=s, t0=round(t0, 4), et0=round((ok.max() - ok.min())/2, 4), T14_h=round(D*24, 1), tau_h=round(tau*24, 1),
                         depth_ppt=round(dep*1e3, 2), edepth_ppt=round(edep*1e3, 2), rms_ppt=round(rms*1e3, 2), bkg_box=round(bb[4], 1) if bb else np.nan))
    d = pd.DataFrame(rows); print(d.to_string(index=False), file=out)
    B = d[d.kind == 'B'].sort_values('t0'); Pg = GAIA['P']
    n = np.round((B.t0 - B.t0.iloc[0])/Pg).values
    W = 1/np.maximum(B.et0.values, 0.005)**2
    A_ = np.vstack([np.ones_like(n), n]).T; cov = np.linalg.inv(A_.T@(A_*W[:, None])); c = cov@A_.T@(W*B.t0.values)
    res = B.t0.values - A_@c
    print(f'\nB ephemeris: T0 = {c[0]:.4f} +- {np.sqrt(cov[0,0]):.4f} BTJD, P = {c[1]:.4f} +- {np.sqrt(cov[1,1]):.4f} d '
          f'(Gaia {Pg:.4f} +- {GAIA["eP"]:.4f}, {(c[1]-Pg)/GAIA["eP"]:+.1f} sigma); residuals (min): {", ".join(f"{x*1440:+.0f}" for x in res)}', file=out)
    for _, r in d[d.kind == 'A'].iterrows():
        m = np.round((r.t0 - c[0])/c[1] - 0.5); ph = (r.t0 - c[0])/c[1] - m
        print(f'A s{r.sector}: phase after B {ph:.4f} ({(ph - 0.5)*c[1]:+.3f} d from half a period)', file=out)
    ct = conj_times()
    for k in 'AB':
        T, P = ct[k]; ev = d[d.kind == k]
        for _, r in ev.iterrows():
            m = np.round((r.t0 - np.median(T))/Pg); pred = T + m*P
            print(f'Gaia conjunction {k}, cycle of s{r.sector}: predicted {np.median(pred):.2f} +- {np.std(pred):.2f} BTJD; '
                  f'observed {r.t0:.2f} ({(r.t0 - np.median(pred))/np.std(pred):+.2f} sigma)', file=out)
    d.to_csv(os.path.join(HERE, 'tic220635855-events.csv'), index=False, lineterminator='\n')


if __name__ == '__main__':
    main()
