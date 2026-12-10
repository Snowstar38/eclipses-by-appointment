"""R952 (TIC 143021460) eclipse by eclipse: duration, depth and mid-time of every primary in its five TESS sectors
(31: SPOC 2-min; 97: QLP SAP; 105-107: FFI cubes, duration_drift_ffi's photometry; the cube for 31 and 97 as well).
Each event is divided by a line outside 0.65 T14 and fitted with the duration survey's trapezoid (ingress fraction
0.451 from the survey, exposure-smeared), depth, T14 and centre free. Mid-times then give a line per year (local
period) and the period between years, and the per-event T14 a slope inside each sector group.
Run from the repository root:  python3 reviews/duet-findings/triples/r952_events.py > reviews/duet-findings/triples/r952-events-output.txt
Writes r952-events.csv next to this script. Needs numpy, pandas, scipy, astropy, tess-point; network.
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'timing'))
sys.path.insert(0, os.path.join(HERE, '..', 'novelty')); sys.path.insert(0, os.path.join(HERE, '..', 'ffi-pixels'))
import duration_drift_survey as dds, duration_drift_vet as vet, switch_ffi_2026 as sf, ffi_wcs as FW
import ruwe_all_sectors as ra

TIC, RA, DEC = 143021460, 54.3090795636861, -35.958636848531
P0, T00 = 6.35916, 2147.36


def series():
    out = []
    for k in ra.keys(TIC):
        s, p = ra.sector(k), ra.product(k)
        if (s, p) in ((31, 'spoc'), (97, 'qlp')):
            x = ra.load(k, raw=True)
            if x is not None: out.append((s, p, x[0], x[1], float(np.median(np.diff(x[0])))))
    for s in (31, 97, 105, 106, 107):
        loc = FW.locate(s, RA, DEC)
        if not loc: continue
        cam, ccd, col, row = loc[0]
        x = sf.lc(s, cam, ccd, col, row)
        if x is not None: out.append((s, 'cube', x[0], 1 + x[1], 30 / 1440))
    return out


def main():
    dr = pd.read_csv(os.path.join(HERE, 'duration-drift-two-sectors.csv')); d = dr[dr.row_id == 'R952']
    f12 = float(d.f12.iloc[0])
    rows = []
    for s, p, t, f, cad in series():
        T14 = (5.96 if s < 50 else 4.92) / 24
        evs = dds.events(t, f, P0, T00, T14 * 1.6); sh = vet.shift_scan(evs, T14)
        for n in range(int(np.floor((t.min() - T00 - sh) / P0)) - 1, int(np.ceil((t.max() - T00 - sh) / P0)) + 2):
            tc = T00 + sh + n * P0
            m = np.abs(t - tc) < 1.2
            if m.sum() < 15: continue
            e = dds.events(t[m], f[m], P0, tc, T14)
            if len(e) != 1: continue
            try:
                q, er = dds.fit(e, cad, 0.1, T14, f12)
            except Exception:
                continue
            if not np.all(np.isfinite(er)) or q[0] < 5 * er[0]: continue
            rows.append(dict(sector=s, product=p, cycle=n, t_mid=tc + q[2], t_err=er[2], depth_ppt=q[0] * 1e3, depth_err=er[0] * 1e3, T14_h=q[1] * 24, T14_err_h=er[1] * 24))
    r = pd.DataFrame(rows); r.to_csv(os.path.join(HERE, 'r952-events.csv'), index=False, float_format='%.6f')
    for (s, p), g in r.groupby(['sector', 'product']):
        W = 1 / g.T14_err_h**2
        print(f's{s} {p}: {len(g)} events, T14 {np.average(g.T14_h, weights=W):.3f} +- {1/np.sqrt(W.sum()):.3f} h (event rms {g.T14_h.std():.3f}), depth {np.average(g.depth_ppt, weights=1/g.depth_err**2):.1f} ppt')
        for _, x in g.iterrows():
            print(f'    E{x.cycle:4d}  t {x.t_mid:.5f} +- {x.t_err*1440:.2f} min  T14 {x.T14_h:.3f} +- {x.T14_err_h:.3f}  depth {x.depth_ppt:.1f}')
    # timing: best product per sector (SPOC in 31, QLP in 97, cubes in 105-107)
    b = r[((r.sector == 31) & (r['product'] == 'spoc')) | ((r.sector == 97) & (r['product'] == 'qlp')) | (r.sector >= 105)].copy()
    W = 1 / b.t_err**2; A = np.vstack([np.ones(len(b)), b.cycle]).T
    c = np.linalg.solve(A.T @ (A * W.values[:, None]), A.T @ (W * b.t_mid)); res = b.t_mid - A @ c
    print(f'\nall timed events: P {c[1]:.6f} d, chi2 {np.sum(W*res**2):.1f} for {len(b)-2}')
    for lab, m in (('2020 (s31)', b.sector == 31), ('2025 (s97)', b.sector == 97), ('2026 (s105-107)', b.sector >= 105)):
        g = b[m]
        if len(g) < 3: continue
        Wg = 1 / g.t_err**2; Ag = np.vstack([np.ones(len(g)), g.cycle]).T; C = np.linalg.inv(Ag.T @ (Ag * Wg.values[:, None]))
        cg = C @ (Ag.T @ (Wg * g.t_mid)); rr = g.t_mid - Ag @ cg; chi = np.sum(Wg * rr**2); sc = max(1, chi / max(len(g) - 2, 1))
        print(f'   {lab}: local P {cg[1]:.6f} +- {np.sqrt(C[1,1]*sc):.6f} d ({(cg[1]-c[1])*1440:+.2f} +- {np.sqrt(C[1,1]*sc)*1440:.2f} min against the mean), mean O-C {np.average(res[m], weights=Wg)*1440:+.2f} min')
    g = r[(r.sector >= 105)]
    if len(g) > 3:
        yr = (g.t_mid - g.t_mid.mean()) / 365.25; W = 1 / g.T14_err_h**2; A = np.vstack([np.ones(len(g)), yr]).T
        C = np.linalg.inv(A.T @ (A * W.values[:, None])); cc = C @ (A.T @ (W * g.T14_h)); chi = np.sum(W * (g.T14_h - A @ cc)**2); sc = max(1, chi / (len(g) - 2))
        print(f'\nT14 slope inside 2026 (sectors 105-107, cube): {cc[1]*60:+.2f} +- {np.sqrt(C[1,1]*sc)*60:.2f} min/yr')


if __name__ == '__main__':
    main()
