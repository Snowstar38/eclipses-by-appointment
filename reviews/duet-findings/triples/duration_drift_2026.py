"""The duration survey's lines carried into 2025-26: every row of duration-drift.csv and duration-drift-two.csv that
tess-point puts in sectors 99-110 is measured in those sectors' FFI cubes and in the cube of its last QLP sector
(duration_drift_ffi.measure: 1.6-px aperture, 30-min bins, the survey's trapezoid with its ingress fraction). The
2025-26 change against that reference, in one photometry, is compared with what the row's QLP line predicts over
the same interval: z = (observed change - predicted change) / combined error, and z0 = observed change / its error
(the test of no change).
Run from the repository root:
  python3 reviews/duet-findings/triples/duration_drift_2026.py run       (appends to duration-drift-2026.csv)
  python3 reviews/duet-findings/triples/duration_drift_2026.py summary   (writes duration-drift-2026-output.txt)
Needs numpy, pandas, scipy, astropy, tess-point; network.
"""
import os, sys
import numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from tess_stars2px import tess_stars2px_function_entry as s2p
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import duration_drift_ffi as F

CSV = os.path.join(HERE, 'duration-drift-2026.csv')


def load():
    S = pd.concat([pd.read_csv(os.path.join(HERE, 'duration-drift.csv')).assign(kind='3+'),
                   pd.read_csv(os.path.join(HERE, 'duration-drift-two.csv')).assign(kind='two')])
    D = pd.concat([pd.read_csv(os.path.join(HERE, 'duration-drift-sectors.csv')), pd.read_csv(os.path.join(HERE, 'duration-drift-two-sectors.csv'))])
    sw = pd.read_csv(os.path.join(HERE, 'switch-search-sectors.csv'))
    cat = pd.read_csv('catalogue/systems-table.csv')[['row_id', 'ra_deg', 'dec_deg']]
    return S, D, sw, cat


def jobs():
    S, D, sw, cat = load()
    S = S.merge(cat, on='row_id')
    S = S[S.T14_h <= 12]   # a day-long eclipse does not fit inside a cube sector's baseline reliably
    o = s2p(np.arange(len(S)), S.ra_deg.values, S.dec_deg.values)
    new = {}
    for i, s in zip(o[0], o[3]):
        if 99 <= s <= 110: new.setdefault(int(i), set()).add(int(s))
    J = []
    for i, secs in new.items():
        r = S.iloc[i]; d = D[D.row_id == r.row_id]; g = sw[sw.row_id == r.row_id]
        P, T0 = float(g.P_fit.iloc[0]), float(g.T0.iloc[0]); f12 = float(d.f12.iloc[0])
        T14 = float(np.median(d.T14_h)) / 24; D0 = float(np.median(d.depth_ppt)) / 1e3
        ref = int(d.sector.max())
        for s in sorted(secs | {ref}):
            J.append((r.row_id, s, r.ra_deg, r.dec_deg, P, T0, T14, f12, D0))
    return J


def run():
    J = jobs(); done = set()
    if os.path.exists(CSV):
        d = pd.read_csv(CSV); done = set(zip(d.row_id, d.sector))
    J = [j for j in J if (j[0], j[1]) not in done]
    J.sort(key=lambda j: j[1])
    print(len(J), 'star-sectors', flush=True)

    def one(j):
        try:
            return F.measure(*j)
        except Exception as e:
            print('fail', j[0], j[1], e, flush=True)
    with ThreadPoolExecutor(8) as ex:
        for i, o in enumerate(ex.map(one, J)):
            if o: pd.DataFrame([o]).to_csv(CSV, mode='a', header=not os.path.exists(CSV), index=False)
            if i % 50 == 0: print(i, flush=True)


def summary():
    S, D, sw, cat = load(); d = pd.read_csv(CSV)
    out = []
    for rid, g in d.groupby('row_id'):
        s = S[S.row_id == rid].iloc[0]; ref = int(D[D.row_id == rid].sector.max())
        r = g[g.sector == ref]; n = g[g.sector >= 99]
        if not len(r) or not len(n): continue
        r = r.iloc[0]
        W = 1 / n.T14_err_h**2; tn = np.average(n.T14_h, weights=W); en = 1 / np.sqrt(W.sum()); bt = np.average(n.btjd, weights=W)
        dt_yr = (bt - r.btjd) / 365.25; obs = tn - r.T14_h; e = np.hypot(en, r.T14_err_h)
        pred = s.drift_min_yr / 60 * dt_yr; pe = s.drift_err / 60 * dt_yr
        out.append(dict(row_id=rid, kind=s.kind, ref_sector=ref, new_sectors=' '.join(map(str, n.sector)), years=round(dt_yr, 2),
                        T14_ref_h=r.T14_h, T14_new_h=round(tn, 4), change_min=round(obs * 60, 2), change_err=round(e * 60, 2),
                        predicted_min=round(pred * 60, 2), predicted_err=round(pe * 60, 2),
                        z=round((obs - pred) / np.hypot(e, pe), 2), z0=round(obs / e, 2), survey_sigma=s.drift_sigma))
    o = pd.DataFrame(out); o.to_csv(os.path.join(HERE, 'duration-drift-2026-summary.csv'), index=False)
    with open(os.path.join(HERE, 'duration-drift-2026-output.txt'), 'w') as fo:
        def p(*a): print(*a); print(*a, file=fo)
        p(f'{len(o)} rows with a 2025-26 cube duration and a reference cube duration ({(o.kind=="3+").sum()} from three-or-more-sector rows, {(o.kind=="two").sum()} two-sector)')
        rz = 1.4826 * np.median(np.abs(o.z - np.median(o.z))); rz0 = 1.4826 * np.median(np.abs(o.z0 - np.median(o.z0)))
        p(f'z against the QLP line: median {o.z.median():+.2f}, robust scatter {rz:.2f}; z0 against no change: median {o.z0.median():+.2f}, robust scatter {rz0:.2f}')
        p(f'|z| >= 4: {(o.z.abs() >= 4).sum()}; |z0| >= 4: {(o.z0.abs() >= 4).sum()}')
        p('rows the survey flagged (|sigma| >= 4) or that change in 2025-26 (|z0| >= 4 with |z| >= 3):')
        f = o[(o.survey_sigma.abs() >= 4) | ((o.z0.abs() >= 4) & (o.z.abs() >= 3))].sort_values('z0')
        p(f.to_string(index=False))


if __name__ == '__main__':
    {'run': run, 'summary': summary}[sys.argv[1] if len(sys.argv) > 1 else 'run']()
