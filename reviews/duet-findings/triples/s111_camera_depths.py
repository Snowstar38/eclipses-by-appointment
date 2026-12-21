"""Do sector 111's full-frame depths read low on camera 4? A110's tilt fit (a110_l3.py) finds its sector-111 depth
4-5% below the line through its other sectors when camera 4's depth scale is left free. This measures steady eclipsers
with the same photometry (precession_cube.one: 11 x 11 cube cutout at the cube WCS position, r <= 1.6 px aperture,
background the median of pixels r >= 3.5 px, per-event line, exposure-averaged trapezoid) in sector 111 and in their
other sectors from 85 on, and sets each row's sector-111 depth against the weighted mean of its earlier cube depths.
Rows: every row of catalogue-s111.csv whose QLP depths (switch-search-sectors.csv, depth/err >= 8) number three or
more with a scatter under 6% and a median of 10 ppt or more, and that is not in precession-budget.csv; plus A110.
Ingress fraction: a grid 0.05-0.50 on the row's strongest cube sector, then held for every sector.
  run      (network; numpy, scipy, astropy) writes s111-camera-depths-sectors.csv
  summary  writes s111-camera-depths.csv and s111-camera-depths-output.txt
  followup ROW [ROW ...]  the same photometry for those rows in their QLP sectors and sectors 85-111 (s111-camera-depths-followup.csv)
Run from the repository root."""
import os, sys, csv, math, collections
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import precession_cube as PC, precession_budget as PB
from multiprocessing import Pool
R = os.path.join(H, '..', '..', '..')
OUTS = os.path.join(H, 's111-camera-depths-sectors.csv')


def targets():
    pos = {x['review_id']: (float(x['ra_deg']), float(x['dec_deg'])) for x in csv.DictReader(open(os.path.join(R, 'overview', 'systems.csv')))}
    budget = {x['row_id'] for x in csv.DictReader(open(os.path.join(H, 'precession-budget.csv')))}
    s111 = {x['row_id'] for x in csv.DictReader(open(os.path.join(H, 'catalogue-s111.csv')))}
    Q = collections.defaultdict(list)
    for x in csv.DictReader(open(os.path.join(H, 'switch-search-sectors.csv'))):
        if float(x['depth_ppt']) / float(x['err_ppt']) >= 8: Q[x['row_id']].append(x)
    jobs = []
    for k in sorted(s111):
        q = Q.get(k, [])
        if len(q) < 3 or k not in pos: continue
        d = np.array([float(z['depth_ppt']) for z in q]); med = np.median(d)
        if k != 'A110' and (k in budget or med < 10 or np.std(d) / med > 0.06): continue
        P = float(q[0]['P_fit']); T0 = float(q[0]['T0']) + np.mean([float(z['shift_h'] or 0) for z in q]) / 24
        secs = sorted({int(z['sector']) for z in q if int(z["sector"]) >= 85} | set(range(85, 112)))
        jobs.append((k, int(q[0]['tic']), pos[k], P, T0, float(q[0]['T14_h']) / 24, secs, med / 1000))
    return jobs


def one(job):
    k, tic, (ra, dec), P, T0, T14, secs, d0 = job
    import ffi_wcs as W, tess_cube as TC
    evs = []
    for s in secs:
        try: loc = W.locate(s, ra, dec)
        except Exception: continue
        for cam, ccd, col, row in loc[:1]:
            try:
                t0, t1 = W.span(s, cam, ccd)
                if math.floor((t1 - T0) / P) < math.ceil((t0 - T0) / P): continue
                r0, c0 = int(round(row)) - 5, int(round(col)) - 5
                d = TC.cached_cutout(s, cam, ccd, r0, c0, PC.SZ, f'pb{tic}')
            except Exception: continue
            t = (d['TSTART'] + d['TSTOP']) / 2; qq = d.get('DQUALITY', d.get('QUALITY'))
            fl = d['flux'].astype(float); ok = (qq == 0) & np.isfinite(fl).all(axis=(0, 1)); fl, t = fl[:, :, ok], t[ok]
            yy, xx = np.mgrid[:PC.SZ, :PC.SZ]; rr = np.hypot(yy - (row - r0), xx - (col - c0))
            fl = fl - np.nanmedian(fl[rr >= 3.5], axis=0); ap = fl[rr <= 1.6].sum(axis=0); g = np.isfinite(ap) & (ap > 0)
            if g.sum() < 200: continue
            ev = PB.events(dict(TIME=t[g], SAP_FLUX=ap[g] / np.median(ap[g]), QUALITY=np.zeros(g.sum())), P, T0, T14, s)
            if ev is not None and ev[3] >= 1: evs.append((s, cam, ccd, ev))
    if not evs: return []
    best = max(evs, key=lambda z: len(z[3][0]) * (1 if z[0] != 111 else 0.5))
    bf, bc = 0.25, 1e99
    for f in np.arange(0.05, 0.51, 0.05):
        r = PB.fitsec(best[3], T14, d0, f, PC.cad(best[0]))
        if r is None: continue
        x_, y_, e_, _ = best[3]; c2 = (((y_ - PB.trap(x_, r[0][0], r[0][1], r[0][2], f, PC.cad(best[0]))) / e_) ** 2).sum()
        if c2 < bc: bc, bf = c2, f
    out = []
    for s, cam, ccd, ev in evs:
        r = PB.fitsec(ev, T14, d0, bf, PC.cad(s))
        if r is None: continue
        (tc, dep, T), (etc, edep, eT), c2 = r
        out.append(dict(row_id=k, tic=tic, sector=s, cam=cam, ccd=ccd, n_events=ev[3], f_ing=round(bf, 2), T14_h=round(T * 24, 4), T14_err_h=round(eT * 24 * math.sqrt(max(1, c2)), 4),
                        depth_ppt=round(dep * 1000, 2), depth_err_ppt=round(edep * 1000, 2), chi2nu=round(c2, 2)))
    return out


def run(nw=8):
    J = targets(); print(len(J), 'rows', flush=True)
    with Pool(nw) as p: res = p.map(one, J, chunksize=1)
    rows = [r for x in res for r in x]
    with open(OUTS, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def summary():
    Z = collections.defaultdict(list)
    for x in csv.DictReader(open(OUTS)): Z[x['row_id']].append(x)
    L = []; out = []
    def P_(s): print(s); L.append(s)
    P_('Sector 111 depth against each row\'s earlier cube depths (sectors 85-110), one photometry (precession_cube.one)')
    P_(f"{'row':6s} {'s111 cam/ccd':>12s} {'s111 depth':>16s} {'earlier (n, cams)':>22s} {'mean':>8s} {'ratio':>15s}  chi2/dof earlier")
    for k, v in sorted(Z.items()):
        a = [x for x in v if x['sector'] == '111']; b = [x for x in v if x['sector'] != '111']
        if not a or len(b) < 1: continue
        a = a[0]; d = np.array([float(x['depth_ppt']) for x in b]); e = np.array([float(x['depth_err_ppt']) for x in b])
        e = np.hypot(e, 0.003 * d); w = 1 / e ** 2; m = (w * d).sum() / w.sum(); em = 1 / math.sqrt(w.sum())
        c2 = ((d - m) ** 2 * w).sum(); dof = max(len(d) - 1, 1); em *= math.sqrt(max(1, c2 / dof)) if len(d) > 1 else 1
        da, ea = float(a['depth_ppt']), float(a['depth_err_ppt']); rat = da / m; er = rat * math.hypot(ea / da, em / m)
        cams = ''.join(sorted({x['cam'] for x in b}))
        out.append(dict(row_id=k, cam=a['cam'], ccd=a['ccd'], s111_depth_ppt=da, s111_err=ea, earlier_n=len(d), earlier_cams=cams,
                        earlier_mean_ppt=round(m, 2), earlier_err=round(em, 2), ratio=round(rat, 4), ratio_err=round(er, 4),
                        earlier_chi2nu=round(c2 / dof, 2)))
        P_(f"{k:6s} {a['cam']+'/'+a['ccd']:>12s} {da:8.2f} +- {ea:5.2f} {len(d):>6d} cams {cams:<10s} {m:8.2f} {rat:7.4f} +- {er:.4f}  {c2/dof:6.2f}")
    with open(os.path.join(H, 's111-camera-depths.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    P_('')
    for cam in '1234':
        o = [x for x in out if x['cam'] == cam and x['row_id'] != 'A110']
        if not o: continue
        r = np.array([x['ratio'] for x in o]); er = np.array([x['ratio_err'] for x in o])
        ww = 1 / np.hypot(er, 0.01) ** 2; m = (ww * r).sum() / ww.sum()
        P_(f"camera {cam}: {len(o)} rows, median ratio {np.median(r):.4f}, weighted mean {m:.4f} +- {1/math.sqrt(ww.sum()):.4f} (1% floor per row), 16-84% {np.percentile(r,16):.3f}-{np.percentile(r,84):.3f}")
        for ccd in '1234':
            oc = [x for x in o if x['ccd'] == ccd]
            if oc: P_(f"   ccd {ccd}: " + ', '.join(f"{x['row_id']} {x['ratio']:.3f}" for x in oc))
    P_('')
    P_('Steady rows only (two or more earlier sectors agreeing to chi2/dof < 10), weighted with a 1% floor per row:')
    for cam in '1234':
        o = [x for x in out if x['cam'] == cam and x['row_id'] != 'A110' and x['earlier_n'] >= 2 and x['earlier_chi2nu'] < 10]
        if not o: continue
        r = np.array([x['ratio'] for x in o]); er = np.hypot([x['ratio_err'] for x in o], 0.01); ww = 1 / er ** 2
        m = (ww * r).sum() / ww.sum(); c2 = (ww * (r - m) ** 2).sum()
        P_(f"camera {cam}: {len(o)} rows, weighted mean {m:.4f} +- {1/math.sqrt(ww.sum()):.4f} (chi2 {c2:.1f} for {len(o)-1}); " + ', '.join(f"{x['row_id']} {x['ratio']:.3f}" for x in o))
    a = [x for x in out if x['row_id'] == 'A110']
    if a: P_(f"A110 (tilting; not in the camera means): s111 {a[0]['s111_depth_ppt']} ppt, ratio to its own earlier mean {a[0]['ratio']}")
    P_('')
    P_('Durations: sector-111 T14 against the weighted mean of each row\'s earlier cube T14 (errors scaled by sqrt(chi2nu), with a')
    P_('fractional floor set so that sectors of the same row before 111 scatter as their errors say):')
    pairs = []
    for k, v in Z.items():
        b = [x for x in v if x['sector'] != '111']
        for i in range(len(b)):
            for j in range(i + 1, len(b)):
                T1, T2 = float(b[i]['T14_h']), float(b[j]['T14_h']); e1, e2 = float(b[i]['T14_err_h']), float(b[j]['T14_err_h'])
                pairs.append(((T1 - T2)/((T1 + T2)/2), math.hypot(e1, e2)/((T1 + T2)/2)))
    pairs = np.array(pairs); fl = 0.0
    for fl in np.arange(0, 0.05, 0.0005):
        z = pairs[:, 0]/np.hypot(pairs[:, 1], fl*math.sqrt(2))
        if 1.4826*np.median(np.abs(z)) <= 1: break
    P_(f'  {len(pairs)} earlier sector pairs; floor {fl*100:.2f}% per sector')
    flag = []
    for k, v in sorted(Z.items()):
        a = [x for x in v if x['sector'] == '111']; b = [x for x in v if x['sector'] != '111']
        if not a or not b: continue
        T = np.array([float(x['T14_h']) for x in b]); e = np.hypot([float(x['T14_err_h']) for x in b], fl*T); w = 1/e**2
        m = (w*T).sum()/w.sum(); em = 1/math.sqrt(w.sum()); Ta = float(a[0]['T14_h']); ea = math.hypot(float(a[0]['T14_err_h']), fl*Ta)
        z = (Ta - m)/math.hypot(ea, em)
        if abs(z) > 3: flag.append(f"{k} {m:.3f} -> {Ta:.3f} h (z {z:+.1f}; depth ratio {[x['ratio'] for x in out if x['row_id'] == k][0]})")
    P_('  |z| > 3: ' + ('; '.join(flag) if flag else 'none'))
    open(os.path.join(H, 's111-camera-depths-output.txt'), 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    sys.path.insert(0, os.path.join(H, '..', 'ffi-pixels')); sys.path.insert(0, os.path.join(H, '..', 'novelty'))
    if sys.argv[1] == 'run': run(int(sys.argv[2]) if len(sys.argv) > 2 else 8)
    elif sys.argv[1] == 'followup':
        QS = collections.defaultdict(set)
        for x in csv.DictReader(open(os.path.join(H, 'switch-search-sectors.csv'))): QS[x['row_id']].add(int(x['sector']))
        J = [tuple(list(j[:6]) + [sorted(QS[j[0]] | set(j[6]))] + [j[7]]) for j in targets() if j[0] in sys.argv[2:]]
        with Pool(4) as p: res = p.map(one, J, chunksize=1)
        rows = [r for x in res for r in x]
        with open(os.path.join(H, 's111-camera-depths-followup.csv'), 'w', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        for r in rows: print(r['row_id'], r['sector'], f"camera {r['cam']} CCD {r['ccd']}, {r['n_events']} eclipses: T14 {r['T14_h']} +- {r['T14_err_h']} h, depth {r['depth_ppt']} +- {r['depth_err_ppt']} ppt")
    else: summary()
