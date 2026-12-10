"""Second look at the duration drifts of `duration_drift_survey.py`: every light-curve product in every sector on
MAST's public bucket (SPOC 2-min and TESS-SPOC PDCSAP, QLP SAP, sectors 1-110), so the drift is tested in a second
pipeline and, for rows TESS saw again in 2025-26, in later light than the survey's (QLP through sector 98).

Rows: those with |drift| >= 4 sigma in `duration-drift.csv` (5 sigma in `duration-drift-two.csv` with DD_TWO=1),
plus the rows named on the command line.
Per sector and product: events on the survey's ephemeris (period and epoch from `switch-search-sectors.csv`),
the stacked events scanned for a common shift (within +-0.6 T14) before the fit; then the survey's fit (depth,
T14, centre; ingress fraction fixed at the survey's value; exposure smearing; error the larger of formal and
event scatter). Per product family a weighted line gives the drift; the line from the survey's sectors is also
carried to the sectors it did not use, as a forecast to compare against.
Run from the repository root:  python3 reviews/duet-findings/triples/duration_drift_vet.py [ROW ...]
Writes duration-drift-vet.csv and duration-drift-vet-output.txt next to this script.
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'timing'))
import duration_drift_survey as dds
import ruwe_all_sectors as ra

HERE = os.path.dirname(os.path.abspath(__file__))
CUT = 5 if dds.TWO else 4   # the two-sector rows scatter more (drift/err 1.50 against 1.19)


def lc(k):
    x = ra.load(k, raw=True)
    return x


def shift_scan(evs, T14):
    best, bs = 0.0, -np.inf
    for s in np.linspace(-0.6, 0.6, 49) * T14:
        v = [e[1][np.abs(e[0] - s) < 0.25 * T14] for e in evs]
        o = [e[1][(np.abs(e[0] - s) > 0.7 * T14)] for e in evs]
        a = np.concatenate(v) if v else np.array([]); b = np.concatenate(o) if o else np.array([])
        if len(a) < 3 or len(b) < 8: continue
        st = (np.median(b) - np.mean(a)) * np.sqrt(len(a))
        if st > bs: bs, best = st, s
    return best


def one(rid, sw, dr):
    g = sw[sw.row_id == rid]; tic = int(g.tic.iloc[0]); P = float(g.P_fit.iloc[0]); T0 = float(g.T0.iloc[0])
    d = dr[dr.row_id == rid]; f12 = float(d.f12.iloc[0]); T14 = float(np.median(d.T14_h)) / 24; D0 = float(np.median(d.depth_ppt)) / 1e3
    used = set(d.sector)
    out = []
    for k in sorted(ra.keys(tic), key=lambda k: (ra.sector(k), ra.product(k))):
        try:
            x = lc(k)
        except Exception:
            x = None
        if x is None: continue
        t, f = x; cad = float(np.median(np.diff(t)))
        evs = dds.events(t, f, P, T0, T14 * 1.6)  # wide enough for a shifted eclipse
        if not evs: continue
        s0 = shift_scan(evs, T14)
        evs = dds.events(t, f, P, T0 + s0, T14)
        if not evs: continue
        try:
            p, e = dds.fit(evs, cad, D0, T14, f12)
        except Exception:
            continue
        if not np.all(np.isfinite(e)) or p[0] < 3 * e[0]: continue
        eT = e[1]
        if len(evs) > 2:
            o = []
            for v in evs:
                try: o.append(dds.fit([v], cad, p[0], p[1], f12)[0][1])
                except Exception: pass
            if len(o) > 2: eT = max(eT, np.std(o, ddof=1) / np.sqrt(len(o)))
        prod = ra.product(k); sec = ra.sector(k)
        out.append(dict(row_id=rid, tic=tic, sector=sec, product=prod, in_survey=(prod == 'qlp' and sec in used),
                        btjd=round(float(np.mean(t)), 2), n_events=len(evs), cadence_min=round(cad * 1440, 2),
                        depth_ppt=round(p[0] * 1e3, 3), depth_err=round(e[0] * 1e3, 3), T14_h=round(p[1] * 24, 4), T14_err_h=round(eT * 24, 4)))
    return out


def line(g):
    if len(g) < 2: return None
    yr = (g.btjd - 3000) / 365.25; W = 1 / g.T14_err_h**2
    A = np.vstack([np.ones(len(g)), yr]).T; C = np.linalg.inv(A.T @ (A * W.values[:, None])); c = C @ (A.T @ (W * g.T14_h))
    chi = float(np.sum(W * (g.T14_h - A @ c)**2)); sc = max(1, chi / (len(g) - 2)) if len(g) > 2 else 1
    return c, C * sc, chi


def main():
    sw = pd.read_csv(os.path.join(HERE, 'switch-search-sectors.csv'))
    dr = pd.read_csv(os.path.join(HERE, f'duration-drift{dds.SFX}-sectors.csv'))
    sm = pd.read_csv(os.path.join(HERE, f'duration-drift{dds.SFX}.csv'))
    rows = list(sm[sm.drift_sigma.abs() >= CUT].sort_values('drift_sigma').row_id) + [r for r in sys.argv[1:] if r not in set(sm.row_id[sm.drift_sigma.abs() >= CUT])]
    allr = []
    fo = open(os.path.join(HERE, f'duration-drift{dds.SFX}-vet-output.txt'), 'w')
    def p(*a):
        print(*a); print(*a, file=fo); fo.flush()
    for rid in rows:
        o = one(rid, sw, dr); allr += o
        if not o: p(f'{rid}: no product fitted'); continue
        d = pd.DataFrame(o); s = sm[sm.row_id == rid]
        hdr = f"{rid} (TIC {d.tic.iloc[0]})"
        if len(s): hdr += f": survey drift {s.drift_min_yr.iloc[0]:+.2f} +- {s.drift_err.iloc[0]:.2f} min/yr over {s.n_sectors.iloc[0]} QLP sectors, T14 {s.T14_h.iloc[0]:.2f} h"
        p(hdr)
        for _, r in d.iterrows():
            p(f"   s{r.sector:3d} {r['product']:9s}{'*' if r.in_survey else ' '} n={r.n_events:2d} cad {r.cadence_min:5.1f}  depth {r.depth_ppt:7.1f} +- {r.depth_err:5.1f}  T14 {r.T14_h:6.3f} +- {r.T14_err_h:.3f} h")
        sv = d[d.in_survey]; fit_s = line(sv) if sv.sector.nunique() >= 2 else None
        for lab, g in (('SPOC + TESS-SPOC', d[d['product'] != 'qlp']), ('QLP all', d[d['product'] == 'qlp'])):
            L = line(g) if g.sector.nunique() >= 2 else None
            if L is None: p(f'   {lab}: fewer than two sectors'); continue
            c, C, chi = L
            p(f'   {lab}: {c[1]*60:+.2f} +- {np.sqrt(C[1,1])*60:.2f} min/yr ({len(g)} sector-products, chi2 {chi:.1f})')
        if fit_s is not None:
            c, C, _ = fit_s
            new = d[~d.in_survey]
            if len(new):
                yr = (new.btjd - 3000) / 365.25; pred = c[0] + c[1] * yr; pe = np.sqrt(C[0, 0] + 2 * yr * C[0, 1] + yr**2 * C[1, 1])
                z = (new.T14_h - pred) / np.sqrt(new.T14_err_h**2 + pe**2)
                zc = (new.T14_h - np.average(sv.T14_h, weights=1 / sv.T14_err_h**2)) / new.T14_err_h
                p(f'   forecast from the survey line, other sector-products: chi2 {np.sum(z**2):.1f} for {len(new)} (a constant T14 at the survey mean: {np.sum(zc**2):.1f})')
    pd.DataFrame(allr).to_csv(os.path.join(HERE, f'duration-drift{dds.SFX}-vet.csv'), index=False)


if __name__ == '__main__':
    main()
