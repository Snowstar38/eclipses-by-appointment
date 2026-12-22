"""Eclipse-timing light-travel orbits joined with Gaia's DR3->DR4 proper-motion change, for the timing departures.
Timing (as timing/additions_dec20_ltt.py): sector-mean O-C = c0 + c1 t + K [X sin w + Y cos w] on an outer orbit
(P3 1.5-40 yr, 40 log steps; e 0-0.8; w 30-deg steps; Tp 12 phases), X = cos E - e, Y = sqrt(1-e^2) sin E; c0, c1, K
linear. K = a sin i / c fixes the eclipsing pair's orbit about the triple's centre (a, au) up to sin i, and its phase.
Astrometry: the pair's centre on that orbit (photocentre with a dark third body), projected with inclination i and node
Omega (Thiele-Innes), sampled evenly over DR3's span (2014.569-2017.405) and DR4's (2014.569-2020.054); each release
takes the least-squares slope; the walk's DR4 - DR3 change (gaia-geometry/pm-walk-corrected.csv, frame-corrected,
errors inflated) is compared with slope4 - slope3, or with -slope3 when DR4's astrometric_params has bit 11 (DR4's
astrometry from an orbital solution). Parallax: Gaia DR3 (gaia-dr3-timing-departures.csv, from the HATS copy on MAST's
bucket via gaia_dr3_by_id.py). For each star: the P3 range within chi2 4 of the best for the times alone and for times
plus walk, the |cos i| range and the third body's minimum mass (pair 2 Msun assumed; scale (M/2)^(2/3) roughly).
Run from the repository root:  python3 reviews/duet-findings/gaia-geometry/pm_walk_ltt_orbits.py > reviews/duet-findings/gaia-geometry/pm-walk-ltt-orbits-output.txt"""
import os, sys, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
TIM = os.path.join(ROOT, 'reviews/duet-findings/timing')
AU_MIN = 0.120242   # light-minute in au
P3S = np.exp(np.linspace(np.log(1.5), np.log(40.0), 40)); ES = np.arange(0.0, 0.81, 0.1)
WS = np.radians(np.arange(0, 360, 30)); PHS = np.arange(12)/12
CI = np.linspace(-0.995, 0.995, 80); OM = np.radians(np.arange(0, 360, 5))
W3, W4 = (2014.569, 2017.405), (2014.569, 2020.054)
TS3, TS4 = np.linspace(*W3, 300), np.linspace(*W4, 300)
M12 = 2.0


def XY(t, P3, e, tp):
    M = 2*np.pi*(((t - tp)/P3) % 1.0); E = M.copy()
    for _ in range(40): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    return np.cos(E) - e, np.sqrt(1 - e*e)*np.sin(E)


def slope(t, v):
    tt = t - t.mean(); return float(np.sum(tt*v)/np.sum(tt*tt))


def yr(btjd): return 2014.94 + btjd/365.25


def m3_min(a12, P3):
    """smallest m3 with the pair (M12) on an orbit of semi-major axis a12 (au) about the centre: m3^3/(M12+m3)^2 = a12^3/P3^2."""
    f = a12**3/P3**2; m = 0.3
    for _ in range(200): m = (f*(M12 + m)**2)**(1/3)
    return m


def star(g, obs, err, plx, bit11):
    t = yr(g.btjd.values) - 2022.0; y = g.oc_min.values; e = g.err_min.values
    nodes = []
    for P3 in P3S:
        for ee in ES:
            for ph in PHS:
                tp = ph*P3
                X, Y = XY(t + 2022.0, P3, ee, tp + 2022.0)
                X3, Y3 = XY(TS3, P3, ee, tp + 2022.0); X4, Y4 = XY(TS4, P3, ee, tp + 2022.0)
                sx3, sy3, sx4, sy4 = slope(TS3, X3), slope(TS3, Y3), slope(TS4, X4), slope(TS4, Y4)
                for w in (WS if ee > 0 else WS[:1]):
                    s = X*np.sin(w) + Y*np.cos(w)
                    A = np.c_[np.ones_like(t), t, s]/e[:, None]
                    c, *_ = np.linalg.lstsq(A, y/e, rcond=None)
                    chi = float(np.sum((y/e - A @ c)**2))
                    K = c[2]; ww = w if K >= 0 else w + np.pi
                    nodes.append((P3, ee, ww, tp, abs(K), chi, sx3, sy3, sx4, sy4))
    N = np.array(nodes); best_t = N[:, 5].min()
    N = N[N[:, 5] <= best_t + 25]
    # astrometry for every kept node and orientation, vectorised over (cos i, Omega)
    ci = CI[:, None]; si = np.sqrt(1 - ci**2); Om = OM[None, :]
    res = []
    for P3, ee, w, tp, K, chi, sx3, sy3, sx4, sy4 in N:
        a_mas = K*AU_MIN/si*plx
        Ac = a_mas*(np.cos(w)*np.cos(Om) - np.sin(w)*np.sin(Om)*ci); Bc = a_mas*(np.cos(w)*np.sin(Om) + np.sin(w)*np.cos(Om)*ci)
        Fc = a_mas*(-np.sin(w)*np.cos(Om) - np.cos(w)*np.sin(Om)*ci); Gc = a_mas*(-np.sin(w)*np.sin(Om) + np.cos(w)*np.cos(Om)*ci)
        if bit11: dx, dy = -sx3, -sy3
        else: dx, dy = sx4 - sx3, sy4 - sy3
        pra = Bc*dx + Gc*dy; pde = Ac*dx + Fc*dy
        ca = ((obs[0] - pra)/err[0])**2 + ((obs[1] - pde)/err[1])**2
        k = np.unravel_index(np.argmin(ca), ca.shape)
        prof = ca.min(axis=1)
        res.append((P3, ee, w, tp, K, chi, ca[k], CI[k[0]], prof))
    return best_t, res


def main():
    walk = pd.read_csv(os.path.join(HERE, 'pm-walk-corrected.csv'))
    cat = pd.read_csv(os.path.join(ROOT, 'catalogue/systems-table.csv'))[['row_id', 'gaia_dr3_source_id']]
    dr3 = pd.read_csv(os.path.join(HERE, 'gaia-dr3-timing-departures.csv'))
    tim = pd.read_csv(os.path.join(HERE, 'pm-walk-timing.csv')); tim = tim[tim.depart]
    sec = pd.concat([pd.read_csv(os.path.join(TIM, 'additions-etv-sectors.csv'))[['review_id', 'btjd', 'oc_min', 'err_min']],
                     pd.read_csv(os.path.join(TIM, 'additions-dec20-etv-sectors.csv'))[['review_id', 'btjd', 'oc_min', 'err_min']]])
    rows = []
    only = sys.argv[1:]
    for rid in tim.review_id:
        if only and rid not in only: continue
        g = sec[sec.review_id == rid].dropna().sort_values('btjd')
        sid = int(cat[cat.row_id == rid].gaia_dr3_source_id.iloc[0])
        wr = walk[walk.gaia_dr3_source_id == sid]; d3 = dr3[dr3.source_id == sid]
        if len(g) < 6 or not len(wr) or not len(d3) or not np.isfinite(d3.parallax.iloc[0]): continue
        wr = wr.iloc[0]; plx = float(d3.parallax.iloc[0])
        bit11 = (int(wr.dr4_astrometric_params) & 2048) > 0 if np.isfinite(wr.dr4_astrometric_params) else False
        obs = np.array([wr.dpmra_corrected, wr.dpmdec_corrected]); err = np.array([wr.err_pmra_inflated, wr.err_pmdec_inflated])
        bt, res = star(g, obs, err, plx, bit11)
        R = pd.DataFrame([r[:8] for r in res], columns=['P3', 'e', 'w', 'tp', 'K', 'chi_t', 'chi_a', 'cosi'])
        R['tot'] = R.chi_t + R.chi_a
        okt = R[R.chi_t <= bt + 4]; bj = R.tot.min(); okj = R[R.tot <= bj + 4]
        b = R.loc[R.tot.idxmin()]
        prof = np.min(np.array([r[8] + r[5] for r in res]), axis=0); cig = CI[prof <= bj + 4]
        si_hi = np.sqrt(1 - np.abs(cig).min()**2) if len(cig) else np.nan
        mmin = min(m3_min(r.K*AU_MIN, r.P3) for r in okj.itertuples())
        rows.append(dict(row_id=rid, n_sectors=len(g), plx=round(plx, 3), pm_chi2=round(float(wr.chi2_corrected), 1), bit11=bit11,
                         chi_t_best=round(bt, 1), P3_times=f'{okt.P3.min():.1f}-{okt.P3.max():.1f}',
                         chi_joint_best=round(bj, 1), chi_ast_at_best=round(b.chi_a, 1), P3_joint=f'{okj.P3.min():.1f}-{okj.P3.max():.1f}',
                         e_joint=f'{okj.e.min():.1f}-{okj.e.max():.1f}', K_joint=f'{okj.K.min():.1f}-{okj.K.max():.1f}',
                         abs_cosi=f'{np.abs(cig).min():.2f}-{np.abs(cig).max():.2f}' if len(cig) else 'none',
                         m3_min=round(mmin, 2), best_P3=round(b.P3, 1), best_e=round(b.e, 1), best_cosi=round(b.cosi, 2)))
        print(pd.DataFrame(rows[-1:]).to_string(index=False, header=len(rows) == 1), flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(HERE, 'pm-walk-ltt-orbits.csv' if not only else '/tmp/pm-walk-ltt-orbits-test.csv'), index=False)


if __name__ == '__main__':
    main()
