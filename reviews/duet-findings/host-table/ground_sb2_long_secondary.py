"""Long secondaries in R1827, R1828 and R1832, the ground-survey hosts called eccentric at P because no secondary is seen.
At P an eccentric orbit puts the hidden secondary near apastron, where it lasts longer than the primary (by
(1 + e sin w)/(1 - e sin w) for the same impact parameter), so it is sought with boxes of 1, 2, 3 and 4 times the
primary's T14 against a baseline 0.5-1.5 box widths beyond each edge, measured in each orbital cycle and combined as the median over
cycles (at least two), so one bad stretch cannot make a secondary. Light curves: every sector on MAST's public
bucket, one product per sector (SPOC > TESS-SPOC > QLP), QLP as SAP_FLUX (its detrended flux removes long eclipses),
each divided by a running median of 3 d with the primaries masked. Primaries (ephemerides from ground-sb2-summary.csv)
are masked to +-0.75 T14. The error of each box is the scatter of the same box at all phases (robust), so red noise
counts. Coverage: the fraction of phases each box size reaches in two or more cycles.
Needs numpy, pandas, astropy. Run from the repository root:
  python3 reviews/duet-findings/host-table/ground_sb2_long_secondary.py > reviews/duet-findings/host-table/ground-sb2-long-secondary-output.txt
"""
import sys, numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
import ruwe_all_sectors as RA

RANK = {'spoc': 0, 'tess-spoc': 1, 'qlp': 2}
ROWS = {'R1827': (138711084, 20.232938, 1905.66810, 3.05), 'R1828': (239048252, 21.235848, 1818.04691, 5.76),
        'R1832': (464342678, 14.527846, 1658.39081, 3.98)}


def lcs(tic, P, t0, T14):
    by = {}
    for k in RA.keys(tic):
        s, pr = RA.sector(k), RA.product(k)
        if s not in by or RANK[pr] < RANK[by[s][1]]: by[s] = (k, pr)
    out = []
    for s in sorted(by):
        k, pr = by[s]; L = RA.load(k, raw=True)
        if L is None: continue
        t, f = L; ph = ((t - t0) / P + 0.5) % 1 - 0.5
        prim = np.abs(ph) * P < 0.75 * T14
        tr = np.array([np.median(f[(~prim) & (np.abs(t - x) < 1.5)]) if ((~prim) & (np.abs(t - x) < 1.5)).sum() > 20 else np.nan for x in t])
        y = f / tr - 1; ok = np.isfinite(y) & ~prim
        out.append((s, pr, t[ok], y[ok]))
    return out


def scan(T, Y, P, t0, W, nph=500):
    """per phase: the box depth in each orbital cycle that covers it (half the box's cadences at least, baseline on
    both sides), then the median over cycles, so one bad stretch cannot make a secondary; needs 2 cycles"""
    cyc = np.floor((T - t0) / P); ph = ((T - t0) / P) % 1; g = np.linspace(0, 1, nph, endpoint=False)
    dep = np.full(nph, np.nan); ncy = np.zeros(nph, int); dtc = np.median(np.diff(np.sort(T)))
    for i, x in enumerate(g):
        d = (((ph - x + 0.5) % 1) - 0.5) * P; c = cyc + np.round(ph - x)
        inn = np.abs(d) < W / 2; out = (np.abs(d) > W) & (np.abs(d) < 2 * W)
        per = []
        for k in np.unique(c[inn]):
            a = inn & (c == k); b = out & (c == k)
            if a.sum() >= max(3, 0.5 * W / dtc) and (b & (d < 0)).sum() >= 3 and (b & (d > 0)).sum() >= 3:
                per.append(np.median(Y[b]) - np.mean(Y[a]))
        if len(per) >= 2:
            dep[i] = np.median(per); ncy[i] = len(per)
    return g, dep, ncy


def main():
    for rid, (tic, P, t0, T14) in ROWS.items():
        L = lcs(tic, P, t0, T14 / 24)
        T = np.concatenate([x[2] for x in L]); Y = np.concatenate([x[3] for x in L])
        print(f'{rid} (TIC {tic}): P {P} d, primary T14 {T14} h; sectors ' + ', '.join(f's{s} {pr}' for s, pr, _, _ in L) +
              f'; out-of-primary rms {1.4826*np.median(np.abs(Y-np.median(Y)))*1e3:.2f} ppt')
        for m in (1, 2, 3, 4):
            W = m * T14 / 24
            g, dep, ncy = scan(T, Y, P, t0, W)
            ok = np.isfinite(dep)
            if ok.sum() < 20:
                print(f'   box {m} x T14: too little coverage'); continue
            sd = 1.4826 * np.median(np.abs(dep[ok] - np.median(dep[ok])))
            i = np.nanargmax(dep)
            gaps = g[~ok]
            print(f'   box {m} x T14 ({W*24:.1f} h): covers {ok.mean()*100:.0f}% of phases; deepest {dep[i]*1e3:.2f} ppt at phase {g[i]:.3f} '
                  f'(median of {ncy[i]} cycles; {dep[i]/sd:.1f} x the box scatter {sd*1e3:.2f} ppt); phases with under 2 cycles ' +
                  (f'{gaps.min():.2f}-{gaps.max():.2f} ({len(gaps)} of {len(g)})' if len(gaps) else 'none'))
        print()


if __name__ == '__main__':
    main()
