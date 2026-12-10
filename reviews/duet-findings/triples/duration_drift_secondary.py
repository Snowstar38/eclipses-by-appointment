"""Secondary eclipses of the duration-drift rows: a change of inclination shortens or lengthens both eclipses
together (and moves both depths with them), while apsidal motion in an eccentric pair moves the two durations in
opposite senses. Per row: the secondary's phase from a box scan of all its light (phases 0.1-0.9, steps of 0.001,
the primary's duration), then in every sector and product (SPOC, TESS-SPOC, QLP SAP, and the FFI cube of every
sector tess-point lists through 110) the survey's trapezoid fit at that phase, ingress fraction free in the best sector and
then fixed. Printed beside the primary's sector durations from duration-drift-vet.csv / -two-vet.csv and the cube files.
Run from the repository root:  python3 reviews/duet-findings/triples/duration_drift_secondary.py ROW [ROW ...]
Appends to duration-drift-secondary.csv and duration-drift-secondary-output.txt (delete both for a fresh run).
A fit whose T14 sits at the fit's bound (twice the starting duration, as R692's at 3.774 h) is not a measurement.
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'timing'))
sys.path.insert(0, os.path.join(HERE, '..', 'novelty')); sys.path.insert(0, os.path.join(HERE, '..', 'ffi-pixels'))
import duration_drift_survey as dds, duration_drift_vet as vet, switch_ffi_2026 as sf, ffi_wcs as FW
import ruwe_all_sectors as ra
from tess_stars2px import tess_stars2px_function_entry as s2p


def phase_scan(series, P, T0, W):
    t = np.concatenate([s[2] for s in series]); f = np.concatenate([s[3] for s in series])
    ph = ((t - T0) / P) % 1
    best = (0, None)
    for p0 in np.arange(0.1, 0.9, 0.001):
        d = np.abs(ph - p0); d = np.minimum(d, 1 - d) * P
        inn = d < 0.25 * W; out = (d > 0.7 * W) & (d < 2.5 * W)
        if inn.sum() < 10 or out.sum() < 20: continue
        st = (np.median(f[out]) - np.mean(f[inn])) / (np.std(f[out]) / np.sqrt(inn.sum()))
        if st > best[0]: best = (st, p0)
    return best


def main():
    cat = pd.read_csv('catalogue/systems-table.csv')
    sw = pd.read_csv(os.path.join(HERE, 'switch-search-sectors.csv'))
    dr = pd.concat([pd.read_csv(os.path.join(HERE, 'duration-drift-sectors.csv')), pd.read_csv(os.path.join(HERE, 'duration-drift-two-sectors.csv'))])
    prim = pd.concat([pd.read_csv(os.path.join(HERE, f)) for f in ('duration-drift-vet.csv', 'duration-drift-two-vet.csv') if os.path.exists(os.path.join(HERE, f))])
    cubep = pd.concat([pd.read_csv(os.path.join(HERE, f)) for f in ('duration-drift-ffi.csv', 'duration-drift-two-ffi.csv')])
    out = []
    fo = open(os.path.join(HERE, 'duration-drift-secondary-output.txt'), 'a')
    def p(*a): print(*a); print(*a, file=fo); fo.flush()
    for rid in sys.argv[1:]:
        c = cat[cat.row_id == rid].iloc[0]; g = sw[sw.row_id == rid]; d = dr[dr.row_id == rid]
        tic = int(c.tic); P, T0 = float(g.P_fit.iloc[0]), float(g.T0.iloc[0]); W = float(np.median(d.T14_h)) / 24
        series = []
        for k in ra.keys(tic):
            x = ra.load(k, raw=True)
            if x is not None: series.append((ra.sector(k), ra.product(k), x[0], x[1], float(np.median(np.diff(x[0])))))
        o = s2p(tic, c.ra_deg, c.dec_deg)
        for s in sorted(set(int(v) for v in o[3] if 0 < v <= 110)):
            try:
                loc = FW.locate(s, c.ra_deg, c.dec_deg)
                if not loc: continue
                cam, ccd, col, row = loc[0]
                x = sf.lc(s, cam, ccd, col, row)
                if x is not None: series.append((s, 'cube', x[0], 1 + x[1], 30 / 1440))
            except Exception:
                pass
        st, ph = phase_scan([s for s in series if s[1] != 'cube'] or series, P, T0, W)
        if ph is None or st < 8:
            p(f'{rid}: no secondary found (best S/N {st:.1f})'); continue
        T2 = T0 + ph * P
        # shape from the product with the most secondary signal
        fits = []
        f12 = None; D0 = 0.01; Wd = W
        order = sorted(series, key=lambda s: -len(s[2]))
        for s, prod, t, f, cad in order:
            ev = dds.events(t, f, P, T2, Wd * 1.6)
            if not ev: continue
            sh = vet.shift_scan(ev, Wd); ev = dds.events(t, f, P, T2 + sh, Wd)
            if not ev: continue
            try:
                if f12 is None:
                    q0, _ = dds.fit(ev, cad, D0, Wd); f12 = float(np.clip(q0[2], 0.05, 0.5)); D0 = float(q0[0]); Wd = float(q0[1])
                q, e = dds.fit(ev, cad, D0, Wd, f12)
            except Exception:
                continue
            if not np.all(np.isfinite(e)) or q[0] < 3 * e[0]: continue
            eT = e[1]
            if len(ev) > 2:
                oo = []
                for v in ev:
                    try: oo.append(dds.fit([v], cad, q[0], q[1], f12)[0][1])
                    except Exception: pass
                if len(oo) > 2: eT = max(eT, np.std(oo, ddof=1) / np.sqrt(len(oo)))
            fits.append(dict(row_id=rid, sector=s, product=prod, btjd=round(float(np.mean(t)), 2), n_events=len(ev), depth_ppt=round(q[0] * 1e3, 3),
                             depth_err=round(e[0] * 1e3, 3), T14_h=round(q[1] * 24, 4), T14_err_h=round(eT * 24, 4), phase=round(ph, 4), f12=round(f12, 3)))
        out += fits
        p(f'{rid} (TIC {tic}): secondary at phase {ph:.3f} (scan S/N {st:.0f}), T14 {Wd*24:.2f} h, ingress fraction {f12}')
        F = pd.DataFrame(fits).sort_values(['sector', 'product']) if fits else pd.DataFrame()
        pp = prim[prim.row_id == rid]; pc = cubep[cubep.row_id == rid]
        for s in sorted(set(F.sector) if len(F) else []):
            a = F[F.sector == s]
            prim_s = '; '.join(f"{r['product']} {r.T14_h:.3f}" for _, r in pp[pp.sector == s].iterrows())
            if (pc.sector == s).any(): prim_s += f"; cube {pc[pc.sector == s].T14_h.iloc[0]:.3f}"
            p(f'   s{s:3d}  secondary: ' + '; '.join(f"{r['product']} {r.T14_h:.3f} +- {r.T14_err_h:.3f} h, {r.depth_ppt:.1f} ppt" for _, r in a.iterrows()) + f'   | primary: {prim_s}')
        if len(F) and F.sector.nunique() >= 2:
            L = vet.line(F)
            if L is not None:
                cc, C, chi = L
                p(f'   secondary drift, all products: {cc[1]*60:+.2f} +- {np.sqrt(C[1,1])*60:.2f} min/yr (chi2 {chi:.1f} for {len(F)-2})')
    pd.DataFrame(out).to_csv(os.path.join(HERE, 'duration-drift-secondary.csv'), mode='a', header=not os.path.exists(os.path.join(HERE, 'duration-drift-secondary.csv')), index=False)


if __name__ == '__main__':
    main()
