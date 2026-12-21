"""Held-out test of the eclipse-duration drifts with TESS sector 111 (2026 November 26 to December 9), whose full-frame
cubes came out after precession_cube.py was run. For every row of precession-budget.csv that sector 111 holds with an
eclipse, the sector is measured exactly as precession_cube.one measures sectors 92-110 (11 x 11 cube cutout at the cube
WCS position, r <= 1.6 px aperture, ring background, the same per-event line and exposure-averaged trapezoid). Its T14,
scaled to the QLP level by the row's cube/QLP ratio in shared sectors, is set against the line through the QLP sectors
and the 2025-26 cube sectors (precession_cube.summary's 'all' line), extrapolated to sector 111.
Run from the repository root (network; numpy, astropy):
  python3 reviews/duet-findings/triples/precession_s111.py > reviews/duet-findings/triples/precession-s111-output.txt
Writes precession-s111.csv next to this script."""
import os, sys, csv, math, collections
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import precession_cube as PC
from multiprocessing import Pool


def job(j):
    j = list(j); j[7] = [111]
    try: return PC.one(tuple(j))
    except Exception as e: return []


if __name__ == '__main__':
    J = PC.targets()
    with Pool(4) as p: res = p.map(job, J, chunksize=1)
    new = [r for x in res for r in x]
    if not new: print('no sector-111 fits'); sys.exit()
    with open(os.path.join(H, 'precession-s111.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, new[0].keys()); w.writeheader(); w.writerows(new)
    S = {x['row_id']: x for x in csv.DictReader(open(os.path.join(H, 'precession-budget.csv')))}
    Q = collections.defaultdict(list); Cb = collections.defaultdict(list)
    for x in csv.DictReader(open(os.path.join(H, 'precession-budget-sectors.csv'))): Q[x['row_id']].append(x)
    for x in csv.DictReader(open(os.path.join(H, 'precession-cube-sectors.csv'))): Cb[x['row_id']].append(x)
    yr = lambda s: (1338.5 + 27.4 * (s - 1)) / 365.25
    print(f'Sector 111 cube fits: {len(new)} rows of {len(S)} in precession-budget.csv.')
    print('row     QLP drift (min/yr)   line through QLP + 2025-26 cube   s111 T14 (h, QLP level)   forecast (h)   z')
    zs = []
    for r in sorted(new, key=lambda r: -abs(float(S[r['row_id']]['drift_min_yr'])) / max(float(S[r['row_id']]['drift_err']), 1e-3)):
        k = r['row_id']
        q = [(int(z['sector']), float(z['T14_h']), float(z['T14_err_h'])) for z in Q[k]]
        cb = [(int(z['sector']), float(z['T14_h']), float(z['T14_err_h'])) for z in Cb[k] if float(z['T14_err_h']) > 0]
        qs = {p[0] for p in q}; same = [p for p in cb if p[0] in qs]; nw = [p for p in cb if p[0] >= 92 and p[0] not in qs]
        if not same or len(q) < 2 or float(r['T14_err_h']) <= 0:
            print(f'{k:6s}  no cube fit in a QLP sector (uncalibrated) or too few sectors; s111 T14 {float(r["T14_h"]):.3f} +- {float(r["T14_err_h"]):.3f} h'); continue
        ratio = np.median([p[1] / [z for z in q if z[0] == p[0]][0][1] for p in same])
        comb = q + [(p[0], p[1] / ratio, p[2] / ratio) for p in nw]
        tt = np.array([yr(p[0]) for p in comb]); y = np.array([p[1] for p in comb]); e = np.array([p[2] for p in comb]); w = 1 / e**2
        A = np.vstack([np.ones_like(tt), tt - tt.mean()]).T; C = np.linalg.inv(A.T @ (A * w[:, None])); b = C @ (A.T @ (w * y))
        chi2 = float(((y - A @ b)**2 * w).sum()); dof = len(y) - 2; sc = math.sqrt(max(1, chi2 / dof)) if dof > 0 else 1
        x = np.array([1, yr(111) - tt.mean()]); pred = x @ b; ep = math.sqrt(x @ C @ x) * sc
        T = float(r['T14_h']) / ratio; eT = float(r['T14_err_h']) / ratio; z = (T - pred) / math.hypot(ep, eT); zs.append((k, z))
        print(f'{k:6s}  {float(S[k]["drift_min_yr"]):+7.2f} +- {float(S[k]["drift_err"]):5.2f}   {b[1]*60:+7.2f} +- {math.sqrt(C[1,1])*60*sc:5.2f} min/yr ({len(nw)} cube sectors)'
              f'      {T:7.3f} +- {eT:.3f}        {pred:7.3f} +- {ep:.3f}   {z:+.1f}')
    zz = np.array([z for _, z in zs])
    print(f'{len(zz)} rows tested: sum z^2 {np.sum(zz**2):.1f} for {len(zz)}; |z| > 3: ' + (', '.join(f'{k} {z:+.1f}' for k, z in zs if abs(z) > 3) or 'none'))
