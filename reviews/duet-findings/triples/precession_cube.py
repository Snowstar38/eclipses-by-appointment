"""Second photometry and 2025-26 light for precession_budget.py's rows, from TESS's full-frame-image cubes.

For every row in precession-budget.csv: the QLP sectors behind a drift above 3 sigma, and every sector 92-110 where the
cube WCS (ffi-pixels/ffi_wcs.py) puts the star on silicon and an eclipse falls. 11 x 11 cutouts, aperture r <= 1.6 px,
background the median of pixels r >= 3.5 px, quality 0, no binning; the same per-event line and exposure-averaged
trapezoid as precession_budget.py (ingress fraction from its QLP fit, ephemeris from the switch search plus the mean
QLP shift). Then per row a weighted line through the cube T14s alone (where two or more sectors), and through QLP plus
the 2025-26 cube sectors scaled by the cube/QLP T14 ratio in shared sectors (only where there is one: cube and QLP
T14 differ by up to 0.2 h for the same eclipses, R344 and R1602).
  run [workers]   writes precession-cube-sectors.csv
  summary         writes precession-cube.csv and precession-cube-output.txt"""
import os, sys, csv, math, collections
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '..', 'ffi-pixels')); sys.path.insert(0, os.path.join(H, '..', 'novelty')); sys.path.insert(0, H)
import ffi_wcs as W, tess_cube as TC
import precession_budget as PB
R = os.path.join(H, '..', '..', '..')
SZ = 11


def cad(s): return 30 / 1440 if s <= 26 else (10 / 1440 if s <= 55 else 200 / 86400)


def targets():
    pos = {x['review_id']: (float(x['ra_deg']), float(x['dec_deg'])) for x in csv.DictReader(open(os.path.join(R, 'overview', 'systems.csv')))}
    S = {x['row_id']: x for x in csv.DictReader(open(os.path.join(H, 'precession-budget.csv')))}
    Q = collections.defaultdict(list)
    for x in csv.DictReader(open(os.path.join(H, 'precession-budget-sectors.csv'))): Q[x['row_id']].append(x)
    sw = {}
    for x in csv.DictReader(open(PB.SW)):
        if x['row_id'] in S and x['row_id'] not in sw: sw[x['row_id']] = x
    jobs = []
    for k, s in S.items():
        q = Q[k]; P = float(sw[k]['P_fit']); T0 = float(sw[k]['T0']) + np.mean([float(z['shift_min']) for z in q]) / 1440
        f = float(q[0]['f_ing']); T14 = float(s['T14_h']) / 24
        flag = abs(float(s['drift_pct_yr'])) > 3 * 1.2 * float(s['drift_pct_err'])
        secs = set(range(92, 111)) | ({int(z['sector']) for z in q} if flag else set())
        jobs.append((k, int(s['tic']), pos[k], P, T0, T14, f, sorted(secs), q))
    return jobs


def one(job):
    k, tic, (ra, dec), P, T0, T14, f, secs, q = job
    out = []
    for s in secs:
        try: loc = W.locate(s, ra, dec)
        except Exception: continue
        for cam, ccd, col, row in loc[:1]:
            try:
                t0, t1 = W.span(s, cam, ccd)
                if math.floor((t1 - T0) / P) < math.ceil((t0 - T0) / P): continue
                r0, c0 = int(round(row)) - 5, int(round(col)) - 5
                d = TC.cached_cutout(s, cam, ccd, r0, c0, SZ, f'pb{tic}')
            except Exception as e:
                continue
            t = (d['TSTART'] + d['TSTOP']) / 2; qq = d.get('DQUALITY', d.get('QUALITY'))
            fl = d['flux'].astype(float); ok = (qq == 0) & np.isfinite(fl).all(axis=(0, 1))
            fl, t = fl[:, :, ok], t[ok]
            yy, xx = np.mgrid[:SZ, :SZ]; rr = np.hypot(yy - (row - r0), xx - (col - c0))
            fl = fl - np.nanmedian(fl[rr >= 3.5], axis=0)
            ap = fl[rr <= 1.6].sum(axis=0); g = np.isfinite(ap) & (ap > 0)
            if g.sum() < 200: continue
            lc = dict(TIME=t[g], SAP_FLUX=ap[g] / np.median(ap[g]), QUALITY=np.zeros(g.sum()))
            ev = PB.events(lc, P, T0, T14, s)
            if ev is None: continue
            d0 = float(np.median([float(z['depth_ppt']) for z in q])) / 1000
            r = PB.fitsec(ev, T14, d0, f, cad(s))
            if r is None: continue
            (tc, dep, T), (etc, edep, eT), c2 = r
            out.append(dict(row_id=k, tic=tic, sector=s, cam=cam, ccd=ccd, n_events=ev[3], T14_h=round(T * 24, 4), T14_err_h=round(eT * 24, 4),
                            depth_ppt=round(dep * 1000, 2), depth_err_ppt=round(edep * 1000, 2), shift_min=round(tc * 1440, 2), chi2nu=round(c2, 2)))
    return out


def run(nw=8):
    from multiprocessing import Pool
    J = targets()
    with Pool(int(nw)) as p: res = p.map(one, J, chunksize=1)
    rows = [r for x in res for r in x]
    with open(os.path.join(H, 'precession-cube-sectors.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, rows[0].keys()); w.writeheader(); w.writerows(rows)
    print(len(rows), 'cube sector fits for', len({r['row_id'] for r in rows}), 'rows')


def line(pts):
    tt = np.array([1338.5 + 27.4 * (p[0] - 1) for p in pts]) / 365.25
    y = np.array([p[1] for p in pts]); e = np.array([p[2] for p in pts]); w = 1 / e ** 2
    A = np.vstack([np.ones_like(tt), tt - tt.mean()]).T
    C = np.linalg.inv(A.T @ (A * w[:, None])); b = C @ (A.T @ (w * y))
    chi2 = float(((y - A @ b) ** 2 * w).sum()); dof = len(y) - 2
    sc = math.sqrt(max(1, chi2 / dof)) if dof > 0 else 1
    return b[0], b[1] * 60, math.sqrt(C[1, 1]) * 60 * sc, chi2, dof, tt.max() - tt.min()


def summary():
    S = {x['row_id']: x for x in csv.DictReader(open(os.path.join(H, 'precession-budget.csv')))}
    Q = collections.defaultdict(list); Cb = collections.defaultdict(list)
    for x in csv.DictReader(open(os.path.join(H, 'precession-budget-sectors.csv'))): Q[x['row_id']].append(x)
    for x in csv.DictReader(open(os.path.join(H, 'precession-cube-sectors.csv'))): Cb[x['row_id']].append(x)
    out = []; L = []
    pr = lambda *a: L.append(' '.join(str(z) for z in a))
    pr('Cube fits:', sum(len(v) for v in Cb.values()), 'sectors for', len(Cb), 'of', len(S), 'rows.')
    pr('Columns: QLP drift (min/yr), cube-only drift in the QLP sectors, QLP + 2025-26 cube drift, and the 2025-26 cube T14 against the QLP line.')
    for k, s in sorted(S.items(), key=lambda kv: -abs(float(kv[1]['drift_min_yr'])) / max(float(kv[1]['drift_err']), 1e-3)):
        if k not in Cb: continue
        q = [(int(z['sector']), float(z['T14_h']), float(z['T14_err_h'])) for z in Q[k]]
        cb = [(int(z['sector']), float(z['T14_h']), float(z['T14_err_h'])) for z in Cb[k] if float(z['T14_err_h']) > 0]
        qs = {p[0] for p in q}
        same = [p for p in cb if p[0] in qs]; new = [p for p in cb if p[0] >= 92 and p[0] not in qs]
        a = line(q) if len(q) >= 2 else None
        c = line(same) if len(same) >= 2 else None
        # QLP plus the new cube sectors; cube sectors scaled to the QLP level by the median ratio where both exist
        ratio = np.median([p[1] / [z for z in q if z[0] == p[0]][0][1] for p in same]) if same else 1.0
        comb = q + [(p[0], p[1] / ratio, p[2] / ratio) for p in new]
        b = line(comb) if (len(new) and same) else None
        fz = '' if (same or not new) else 'uncalibrated (no cube fit in a QLP sector)'
        if a and new and same:
            T0, sl, es, *_ = a; tq = np.array([1338.5 + 27.4 * (p[0] - 1) for p in q]) / 365.25
            zs = []
            for p in new:
                tn = (1338.5 + 27.4 * (p[0] - 1)) / 365.25
                pred = T0 + sl / 60 * (tn - tq.mean()); ep = math.hypot(es / 60 * (tn - tq.mean()), p[2] / ratio)
                zs.append((p[1] / ratio - pred) / ep)
            fz = ' '.join(f'{z:+.1f}' for z in zs)
        row = dict(row_id=k, qlp_drift=round(a[1], 3), qlp_err=round(a[2], 3), n_cube_same=len(same),
                   cube_drift=round(c[1], 3) if c else '', cube_err=round(c[2], 3) if c else '',
                   n_new=len(new), all_drift=round(b[1], 3) if b else '', all_err=round(b[2], 3) if b else '',
                   all_pct=round(100 * b[1] / 60 / b[0], 3) if b else '', all_pct_err=round(100 * b[2] / 60 / b[0], 3) if b else '',
                   all_span=round(b[5], 2) if b else '', forecast_z=fz)
        out.append(row)
        pr(f"  {k:6s} QLP {a[1]:+7.2f} +- {a[2]:5.2f}  cube-same {('%+7.2f +- %5.2f' % (c[1], c[2])) if c else '      -        '}"
           f"  +2025-26 ({len(new)}) {('%+7.2f +- %5.2f' % (b[1], b[2])) if b else '      -        '}  z {fz}")
    with open(os.path.join(H, 'precession-cube.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, out[0].keys()); w.writeheader(); w.writerows(out)
    open(os.path.join(H, 'precession-cube-output.txt'), 'w').write('\n'.join(L) + '\n')
    print('\n'.join(L[:40]))



def products(rows=('R1602', 'R1066', 'R625', 'R1113', 'R952', 'R114', 'R1692')):
    """Every SPOC 2-min and TESS-SPOC light curve on MAST's bucket for the rows whose QLP drift the DR4 orbit cannot
    drive or that lead the drift list (timing/ruwe_all_sectors.py keys/load; PDCSAP), fitted as above.
    Writes precession-products.csv and appends a line per row to precession-cube-output.txt."""
    sys.path.insert(0, os.path.join(H, '..', 'timing'))
    import ruwe_all_sectors as RA
    J = {j[0]: j for j in targets()}
    out = []
    for k in rows:
        _, tic, _, P, T0, T14, f, _, q = J[k]
        d0 = float(np.median([float(z['depth_ppt']) for z in q])) / 1000
        for key in RA.keys(tic):
            pr = RA.product(key)
            if pr == 'qlp': continue
            s = RA.sector(key); r = RA.load(key)
            if r is None: continue
            ev = PB.events(dict(TIME=r[0], SAP_FLUX=r[1], QUALITY=np.zeros(len(r[0]))), P, T0, T14, s)
            if ev is None: continue
            c = 120 / 86400 if pr == 'spoc' else (1800 / 86400 if s <= 26 else (600 / 86400 if s <= 55 else 200 / 86400))
            fr = PB.fitsec(ev, T14, d0, f, c)
            if fr is None: continue
            (tc, dep, T), (etc, edep, eT), c2 = fr
            out.append(dict(row_id=k, product=pr, sector=s, n_events=ev[3], T14_h=round(T * 24, 4), T14_err_h=round(eT * 24, 4),
                            depth_ppt=round(dep * 1000, 2), depth_err_ppt=round(edep * 1000, 2)))
    with open(os.path.join(H, 'precession-products.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, out[0].keys()); w.writeheader(); w.writerows(out)
    L = ['', 'SPOC 2-min and TESS-SPOC (PDCSAP) drifts, min/yr (precession-products.csv):']
    for k in rows:
        for pr in ('spoc', 'tess-spoc'):
            p = [(int(z['sector']), z['T14_h'], z['T14_err_h']) for z in out if z['row_id'] == k and z['product'] == pr and z['T14_err_h'] > 0]
            if len(p) >= 2:
                a = line(p); L.append(f'  {k:6s} {pr:9s} {a[1]:+7.2f} +- {a[2]:5.2f} over {len(p)} sectors, {a[5]:.1f} yr')
    open(os.path.join(H, 'precession-cube-output.txt'), 'a').write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    {'run': lambda: run(*(sys.argv[2:3] or [8])), 'summary': summary, 'products': products}[sys.argv[1]]()
