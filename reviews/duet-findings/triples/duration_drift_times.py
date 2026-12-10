"""Sector eclipse times of the duration-drift rows: does the timing also show the third body?
Per sector, the best light curve on MAST's public bucket (SPOC 2-min > TESS-SPOC > QLP; QLP not used in sectors
14-15 or 100 on, whose clock is not barycentric), events on the survey's ephemeris with a common shift scanned
within +-0.6 T14, then the survey's trapezoid (ingress fraction fixed) with depth, T14 and centre free; the
sector's mid-time is the reference eclipse nearest the sector's middle plus the fitted centre, its error the
larger of the formal error and the event scatter over sqrt(n). A line through the sector times gives the
residuals and chi2; a parabola is tried where there are four or more sectors.
Run from the repository root:  python3 reviews/duet-findings/triples/duration_drift_times.py ROW [ROW ...]
Writes duration-drift-times.csv next to this script and prints the residuals.
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'timing'))
import duration_drift_survey as dds, duration_drift_vet as vet
import ruwe_all_sectors as ra

RANK = {'spoc': 0, 'tess-spoc': 1, 'qlp': 2}


def main():
    sw = pd.read_csv(os.path.join(HERE, 'switch-search-sectors.csv')); dr = pd.read_csv(os.path.join(HERE, f'duration-drift{dds.SFX}-sectors.csv'))
    out = []
    for rid in sys.argv[1:]:
        g = sw[sw.row_id == rid]; d = dr[dr.row_id == rid]; tic = int(g.tic.iloc[0])
        P, T0 = float(g.P_fit.iloc[0]), float(g.T0.iloc[0]); f12 = float(d.f12.iloc[0])
        T14 = float(np.median(d.T14_h)) / 24; D0 = float(np.median(d.depth_ppt)) / 1e3
        best = {}
        for k in ra.keys(tic):
            s, p = ra.sector(k), ra.product(k)
            if p == 'qlp' and (s in (14, 15) or s >= 100): continue
            if s not in best or RANK[p] < RANK[best[s][1]]: best[s] = (k, p)
        rows = []
        for s, (k, p) in sorted(best.items()):
            try:
                x = ra.load(k, raw=True)
            except Exception:
                continue
            if x is None: continue
            t, f = x; cad = float(np.median(np.diff(t)))
            evs = dds.events(t, f, P, T0, T14 * 1.6)
            if not evs: continue
            s0 = vet.shift_scan(evs, T14); ev2 = dds.events(t, f, P, T0 + s0, T14)
            if not ev2: continue
            try:
                q, e = dds.fit(ev2, cad, D0, T14, f12)
            except Exception:
                continue
            if not np.all(np.isfinite(e)) or q[0] < 3 * e[0]: continue
            et = e[2]
            if len(ev2) > 2:
                o = []
                for v in ev2:
                    try: o.append(dds.fit([v], cad, q[0], q[1], f12)[0][2])
                    except Exception: pass
                if len(o) > 2: et = max(et, np.std(o, ddof=1) / np.sqrt(len(o)))
            n = np.round((np.mean(t) - T0 - s0) / P)
            rows.append(dict(row_id=rid, tic=tic, sector=s, product=p, cycle=int(n), t_mid=T0 + s0 + n * P + q[2], err_d=et, n_events=len(ev2)))
        r = pd.DataFrame(rows)
        if len(r) < 3:
            print(f'{rid}: {len(r)} timed sectors'); out += rows; continue
        W = 1 / r.err_d**2
        A = np.vstack([np.ones(len(r)), r.cycle]).T; c = np.linalg.lstsq(A * np.sqrt(W.values)[:, None], r.t_mid * np.sqrt(W), rcond=None)[0]
        res = r.t_mid - A @ c; chi = float(np.sum(W * res**2))
        r['oc_min'] = res * 1440
        print(f'{rid} (TIC {tic}): P {c[1]:.7f} d; chi2 about a line {chi:.1f} for {len(r)-2}')
        if len(r) >= 4:
            A2 = np.vstack([np.ones(len(r)), r.cycle, r.cycle**2]).T
            c2 = np.linalg.lstsq(A2 * np.sqrt(W.values)[:, None], r.t_mid * np.sqrt(W), rcond=None)[0]
            print(f'   parabola: chi2 {float(np.sum(W*(r.t_mid-A2@c2)**2)):.1f} for {len(r)-3}')
        for _, x in r.iterrows():
            print(f'   s{x.sector:3d} {x["product"]:9s} n={x.n_events:2d} O-C {x.oc_min:+7.2f} +- {x.err_d*1440:.2f} min')
        out += r.to_dict('records')
    pd.DataFrame(out).to_csv(os.path.join(HERE, f'duration-drift{dds.SFX}-times.csv'), index=False)


if __name__ == '__main__':
    main()
