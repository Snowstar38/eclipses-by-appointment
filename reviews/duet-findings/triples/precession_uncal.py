"""The eight rows of precession_cube.py whose 2025-26 cube sectors could not be set against their QLP line, because no cube
sector shared a QLP sector (precession-cube-output.txt: 'uncalibrated'): every sector holding the star, QLP's and 92-111,
measured on the cubes with precession_cube.one unchanged, so each row's durations come from one photometry. Errors scaled
by sqrt(chi2nu) of each sector's trapezoid. Per row: a line and a parabola in time through the cube T14s and depths.
A110 has its own entry and script (a110_tilt.py); it is rerun here as the comparison.
Run from the repository root (network; numpy, astropy):
  python3 reviews/duet-findings/triples/precession_uncal.py > reviews/duet-findings/triples/precession-uncal-output.txt
Writes precession-uncal-sectors.csv next to this script."""
import os, sys, csv, math, collections
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import precession_cube as PC
from multiprocessing import Pool
ROWS = ('A110', 'R1590', 'R371', 'R225', 'R1519', 'R635', 'R344', 'R663')
JJ = {j[0]: j for j in PC.targets() if j[0] in ROWS}


def one(a):
    k, s = a; j = list(JJ[k]); j[7] = [s]
    try: return PC.one(tuple(j))
    except Exception: return []


def fit(t, y, e, deg):
    w = 1 / e**2; A = np.vstack([(t - 2023)**d for d in range(deg + 1)]).T
    C = np.linalg.inv(A.T @ (A * w[:, None])); b = C @ (A.T @ (w * y)); return b, C, float(((y - A @ b)**2 * w).sum())


if __name__ == '__main__':
    Q = collections.defaultdict(list)
    for x in csv.DictReader(open(os.path.join(H, 'precession-budget-sectors.csv'))): Q[x['row_id']].append(int(x['sector']))
    jobs = [(k, s) for k in ROWS for s in sorted(set(Q[k]) | set(range(92, 112)))]
    with Pool(4) as p: res = p.map(one, jobs, chunksize=1)
    rows = [r for x in res for r in x]
    with open(os.path.join(H, 'precession-uncal-sectors.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, rows[0].keys()); w.writeheader(); w.writerows(rows)
    print(f'{len(rows)} cube sector fits for {len({r["row_id"] for r in rows})} of {len(ROWS)} rows (all QLP sectors and 92-111, one photometry per row)')
    for k in ROWS:
        rr = sorted([r for r in rows if r['row_id'] == k and float(r['T14_err_h']) > 0], key=lambda r: r['sector'])
        if len(rr) < 3: print(f'{k}: {len(rr)} cube sector(s), too few'); continue
        t = np.array([2018.57 + 27.4 * (r['sector'] - 1) / 365.25 for r in rr]); T = np.array([float(r['T14_h']) for r in rr])
        e = np.array([float(r['T14_err_h']) * math.sqrt(max(1.0, float(r['chi2nu']))) for r in rr]); D = np.array([float(r['depth_ppt']) for r in rr])
        b1, C1, c1 = fit(t, T, e, 1); b2, C2, c2 = fit(t, T, e, 2)
        print(f'{k}: ' + ', '.join(f's{r["sector"]} {float(r["T14_h"]):.3f}+-{ee:.3f} h {float(r["depth_ppt"]):.1f} ppt' for r, ee in zip(rr, e)))
        print(f'   T14 line {b1[1]*60:+.2f} +- {math.sqrt(C1[1,1])*60:.2f} min/yr ({100*b1[1]/b1[0]:+.2f}%/yr), chi2 {c1:.1f} for {len(t)-2}; '
              f'parabola chi2 {c2:.1f} for {len(t)-3}, curvature {b2[2]*60:+.2f} +- {math.sqrt(C2[2,2])*60:.2f} min/yr^2; depth {D[0]:.0f} -> {D[-1]:.0f} ppt')
