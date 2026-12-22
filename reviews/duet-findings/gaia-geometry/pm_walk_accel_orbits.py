"""Light-travel orbits for the clean proper-motion-walk candidates fitted together with three Gaia measurements of the same
pull: the eclipse times (sector-mean primary O-C), the DR3->DR4 proper-motion change (house walk, frame-corrected) and DR4's
epoch-astrometry acceleration (house run82, errata's epochbatch.py: epoch-acceleration-82.csv, acc_ra*/acc_dec with errors).
The grid and the walk are pm_walk_ltt_orbits.py's (P3 1.5-40 yr, e 0-0.8, w and Tp steps; cos i and Omega scanned; dark third
body, so the photocentre is the pair's centre). New here: each orbit and orientation also predicts the acceleration a single
quadratic takes up over DR4's window (2014.569-2020.054, even sampling), compared with the measured vector. Parallax: the
epoch fit's own (DR4 epochs). Rows: every candidate timed in >= 5 sectors over > 1 yr (the timing file with the most sectors). With ACC_SCAN=epoch-acceleration-scan.csv
the same fit runs on the house's first 24 epoch-tested sources (writes pm-walk-accel-orbits-scan24.csv).
For each row: P3 ranges within chi2 4 of the best for the times alone and for times + walk + acceleration, |cos i|, e,
the third body's minimum mass (pair 2 Msun; orientations needing a dark third body above 3 Msun excluded) and the chi2 of each part at the joint best.
Run from the repository root:  python3 reviews/duet-findings/gaia-geometry/pm_walk_accel_orbits.py [row ...]"""
import os, sys, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
from pm_walk_ltt_orbits import XY, slope, yr, m3_min, AU_MIN, P3S, ES, WS, PHS, CI, OM, TS3, TS4
import glob
TIM = os.path.join(ROOT, 'reviews/duet-findings/timing')
MMAX = 3.0   # Msun, the heaviest dark third body allowed


def quad(t, v):
    tt = t - t.mean(); X = np.c_[np.ones_like(tt), tt, tt*tt]
    return 2*np.linalg.lstsq(X, v, rcond=None)[0][2]


def star(g, obs, err, acc, aerr, plx, bit11):
    """Per grid node the timing fit is linear in (c0, c1, K): chi_t(K) = chi_min + (K - Khat)^2/sK^2 after c0, c1 are profiled.
    The walk and acceleration are linear in K too (photocentre a = K c / sin i at parallax plx), so for each orientation K is
    profiled analytically over times + walk + acceleration together."""
    t = yr(g.btjd.values) - 2022.0; y = g.oc_min.values; e = g.err_min.values
    o = np.r_[obs, acc]; sg = np.r_[err, aerr]
    nodes = []
    for P3 in P3S:
        for ee in ES:
            for ph in PHS:
                tp = ph*P3
                X, Y = XY(t + 2022.0, P3, ee, tp + 2022.0)
                X3, Y3 = XY(TS3, P3, ee, tp + 2022.0); X4, Y4 = XY(TS4, P3, ee, tp + 2022.0)
                sx3, sy3, sx4, sy4 = slope(TS3, X3), slope(TS3, Y3), slope(TS4, X4), slope(TS4, Y4)
                qx, qy = quad(TS4, X4), quad(TS4, Y4)
                for w in (WS if ee > 0 else WS[:1]):
                    s = X*np.sin(w) + Y*np.cos(w)
                    A = np.c_[np.ones_like(t), t, s]/e[:, None]
                    c, *_ = np.linalg.lstsq(A, y/e, rcond=None)
                    chi = float(np.sum((y/e - A @ c)**2)); cov = np.linalg.inv(A.T @ A)
                    nodes.append((P3, ee, w, tp, c[2], np.sqrt(cov[2, 2]), chi, sx3, sy3, sx4, sy4, qx, qy))
    N = np.array(nodes); best_t = N[:, 6].min()
    ci = CI[:, None]; si = np.sqrt(1 - ci**2); Om = OM[None, :]
    res = []
    for P3, ee, w, tp, Kh, sK, chi, sx3, sy3, sx4, sy4, qx, qy in N:
        a1 = AU_MIN/si*plx   # photocentre mas per minute of K
        Ac = a1*(np.cos(w)*np.cos(Om) - np.sin(w)*np.sin(Om)*ci); Bc = a1*(np.cos(w)*np.sin(Om) + np.sin(w)*np.cos(Om)*ci)
        Fc = a1*(-np.sin(w)*np.cos(Om) - np.cos(w)*np.sin(Om)*ci); Gc = a1*(-np.sin(w)*np.sin(Om) + np.cos(w)*np.cos(Om)*ci)
        dx, dy = (-sx3, -sy3) if bit11 else (sx4 - sx3, sy4 - sy3)
        U = [Bc*dx + Gc*dy, Ac*dx + Fc*dy, Bc*qx + Gc*qy, Ac*qx + Fc*qy]
        num = Kh/sK**2 + sum(o[j]*U[j]/sg[j]**2 for j in range(4)); den = 1/sK**2 + sum(U[j]**2/sg[j]**2 for j in range(4))
        K = num/den
        ct = chi + ((K - Kh)/sK)**2
        cw = sum(((o[j] - K*U[j])/sg[j])**2 for j in range(2)); ca = sum(((o[j] - K*U[j])/sg[j])**2 for j in (2, 3))
        tot = ct + cw + ca
        # a dark third body of at most MMAX: a = |K| c / sin i about the centre needs m3^3/(M12+m3)^2 = a^3/P3^2
        tot = np.where((np.abs(K)*AU_MIN/si)**3/P3**2 > MMAX**3/(2.0 + MMAX)**2, np.inf, tot)
        if not np.isfinite(tot).any(): continue
        k = np.unravel_index(np.argmin(tot), tot.shape)
        res.append((P3, ee, w, tp, abs(K[k]), ct[k], cw[k], ca[k], CI[k[0]], np.degrees(OM[k[1]]), tot.min(axis=1)))
    okt = N[N[:, 6] <= best_t + 4, 0]
    return best_t, res, (okt.min(), okt.max())


def main():
    walk = pd.read_csv(os.path.join(HERE, 'pm-walk-corrected.csv'))
    cat = pd.read_csv(os.path.join(ROOT, 'catalogue/systems-table.csv'))[['row_id', 'gaia_dr3_source_id']]
    SCAN = os.environ.get('ACC_SCAN', 'epoch-acceleration-82.csv')   # or epoch-acceleration-scan.csv (house's first 24)
    acc = pd.read_csv(os.path.join(HERE, SCAN))
    if 'row_id' not in acc:
        acc = acc.merge(cat.rename(columns={'gaia_dr3_source_id': 'source_id'}), on='source_id')
    S = []
    for f in sorted(glob.glob(os.path.join(TIM, '*etv*sectors.csv'))):
        d = pd.read_csv(f)
        if not {'review_id', 'btjd', 'oc_min', 'err_min'} <= set(d.columns): continue
        if 'kind' in d: d = d[d.kind == 'pri']
        d = d[['review_id', 'btjd', 'oc_min', 'err_min']].dropna(); d['src'] = os.path.basename(f); S.append(d)
    S = pd.concat(S)
    only = sys.argv[1:]
    rows = []
    for rid in acc.row_id:
        if only and rid not in only: continue
        d = S[S.review_id == rid]
        if not len(d): continue
        k = d.groupby('src').size().idxmax(); g = d[d.src == k].sort_values('btjd')
        if len(g) < 5 or np.ptp(g.btjd) < 365: continue
        a = acc[acc.row_id == rid].iloc[0]
        wr = walk[walk.gaia_dr3_source_id == int(cat[cat.row_id == rid].gaia_dr3_source_id.iloc[0])]
        if not len(wr): continue
        wr = wr.iloc[0]
        bit11 = (int(wr.dr4_astrometric_params) & 2048) > 0 if np.isfinite(wr.dr4_astrometric_params) else False
        obs = np.array([wr.dpmra_corrected, wr.dpmdec_corrected]); err = np.array([wr.err_pmra_inflated, wr.err_pmdec_inflated])
        av = np.array([a.acc_ra, a.acc_dec]); ae = np.array([a.acc_ra_err, a.acc_dec_err])
        bt, res, p3t = star(g, obs, err, av, ae, float(a.parallax), bit11)
        if not res:
            rows.append(dict(row_id=rid, n_sectors=len(g), chi_t_best=round(bt, 1), chi_joint=np.inf)); print(f'{rid}: no orbit with a dark third body below {MMAX} Msun', flush=True); continue
        R = pd.DataFrame([x[:10] for x in res], columns=['P3', 'e', 'w', 'tp', 'K', 'chi_t', 'chi_w', 'chi_a', 'cosi', 'Om'])
        R['tot'] = R.chi_t + R.chi_w + R.chi_a
        R = R[np.isfinite(R.tot)]
        if not len(R):
            rows.append(dict(row_id=rid, n_sectors=len(g), plx=round(float(a.parallax), 3), acc_sigma=a.acc_sigma, chi_t_best=round(bt, 1), chi_joint=np.inf))
            print(f'{rid}: no orbit with a dark third body below {MMAX} Msun', flush=True); continue
        okt = R[R.chi_t <= bt + 4]; bj = R.tot.min(); okj = R[R.tot <= bj + 4]; b = R.loc[R.tot.idxmin()]
        prof = np.min(np.array([x[10] for x in res]), axis=0); cig = CI[prof <= bj + 4]
        mmin = min(m3_min(x.K*AU_MIN/np.sqrt(1 - x.cosi**2), x.P3) for x in okj.itertuples())
        rows.append(dict(row_id=rid, n_sectors=len(g), plx=round(float(a.parallax), 3), acc_sigma=a.acc_sigma, walk_chi2=round(float(wr.chi2_corrected), 1),
                         chi_t_best=round(bt, 1), P3_times=f'{p3t[0]:.1f}-{p3t[1]:.1f}', chi_joint=round(bj, 1),
                         parts_at_best=f't {b.chi_t:.1f} w {b.chi_w:.1f} a {b.chi_a:.1f}', P3_joint=f'{okj.P3.min():.1f}-{okj.P3.max():.1f}',
                         e_joint=f'{okj.e.min():.1f}-{okj.e.max():.1f}', K_min=f'{okj.K.min():.1f}-{okj.K.max():.1f}',
                         abs_cosi=f'{np.abs(cig).min():.2f}-{np.abs(cig).max():.2f}' if len(cig) else 'none', m3_min=round(mmin, 2),
                         best=f'P3 {b.P3:.1f} e {b.e:.1f} cosi {b.cosi:.2f}'))
        print(pd.DataFrame(rows[-1:]).to_string(index=False, header=len(rows) == 1), flush=True)
    out = 'pm-walk-accel-orbits.csv' if SCAN == 'epoch-acceleration-82.csv' else 'pm-walk-accel-orbits-scan24.csv'
    pd.DataFrame(rows).to_csv(os.path.join(HERE, out) if not only else '/tmp/pm-walk-accel-orbits-test.csv', index=False)


if __name__ == '__main__':
    main()
