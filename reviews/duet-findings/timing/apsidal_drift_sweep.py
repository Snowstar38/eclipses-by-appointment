"""Catalogue-wide sweep for fast apsidal motion: the primary-to-secondary interval, sector by sector, for every
catalogue row whose timing sweeps timed both eclipses in the same sector and product (etv-sweep-*-sectors.csv,
epoch-accel-*, ltt-candidates, longp-two-eclipse, sec-pri-drift, ruwe-all-sectors-summary, long-eclipse-retime; and
the additions' per-sector pri/sec shifts in additions-etv-sectors.csv). Clock faults, light travel and the
third body's common delay cancel in the difference; apsidal motion (and starspots on the eclipsed areas) do not.
Per row: D = (secondary O-C) - (primary O-C) in each sector (one product per sector, the one with the smaller combined
error; minutes), a weighted line D(t) with a scatter term added until reduced chi2 is 1 (as apsidal_measure.py), the
slope in min/yr and its z, and chi2 of D about a constant with the formal errors.
Reference: general relativity alone turns a 2-Msun pair's orbit by 0.12 (P/1 d)^(-5/3)/(1-e^2) deg/yr, so the
interval can drift by at most (2P/pi) e dw/dt: 0.10 min/yr at P 5 d and e 0.3, 0.03 at 20 d. Tides add most below
~3 d. Rows with P >= 4 d whose interval drifts > 1 min/yr at z >= 4 (and constant-chi2 per dof >= 9) are listed as fast
(a third body or spots); P < 4 d rows are listed apart. Each listed row gets the residual correlation of its primaries and secondaries about their own lines (spots: negative),
and whether its README entry already discusses it. (The sector tables' times are sector reference times, not
single eclipses, so they do not give the secondary phase; fold the light curve for that.)
Run from reviews/duet-findings/timing:  python3 apsidal_drift_sweep.py > apsidal-drift-sweep-output.txt
Writes apsidal-drift-sweep.csv. numpy, pandas."""
import glob, os, re, math
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
CAT = pd.read_csv(os.path.join(HERE, '..', '..', '..', 'catalogue', 'systems-table.csv'))
PER = dict(zip(CAT.row_id, CAT.eclipse_period_d)); TIER = dict(zip(CAT.row_id, CAT.confidence))
README = open(os.path.join(HERE, '..', 'README.md')).read()
FILES = sorted(f for f in glob.glob(os.path.join(HERE, '*sectors*.csv')) if os.path.basename(f).startswith(
    ('etv-sweep', 'epoch-accel', 'ltt-cand', 'longp', 'sec-pri', 'ruwe-all-sectors-summary', 'long-eclipse'))
    and 'fewsector' not in f)

def load():
    rows = []
    for f in FILES:
        d = pd.read_csv(f)
        if not {'review_id', 'sector', 'kind', 'product', 'btjd', 'oc_min', 'err_min'} <= set(d.columns): continue
        for r in d.itertuples():
            if r.kind in ('pri', 'sec') and np.isfinite(r.oc_min) and np.isfinite(r.err_min) and r.err_min > 0:
                rows.append((r.review_id, int(r.sector), r.product, r.kind, r.btjd, r.oc_min, r.err_min, os.path.basename(f)))
    d = pd.DataFrame(rows, columns=['row', 'sector', 'product', 'kind', 'btjd', 'oc', 'err', 'src'])
    d = d.drop_duplicates(['row', 'sector', 'product', 'kind'])
    pairs = []
    for (row, sec, prod), g in d.groupby(['row', 'sector', 'product']):
        if set(g.kind) != {'pri', 'sec'}: continue
        p = g[g.kind == 'pri'].iloc[0]; s = g[g.kind == 'sec'].iloc[0]
        pairs.append((row, sec, prod, p.btjd, p.oc, p.err, s.btjd, s.oc, s.err))
    a = pd.read_csv(os.path.join(HERE, 'additions-etv-sectors.csv'))
    a = a[np.isfinite(a.pri_shift_min) & np.isfinite(a.sec_shift_min) & (a.pri_err > 0) & (a.sec_err > 0)]
    for r in a.itertuples():
        pairs.append((r.review_id, int(r.sector), 'add:' + str(r.source), r.btjd, r.pri_shift_min, r.pri_err, np.nan, r.sec_shift_min, r.sec_err))
    P = pd.DataFrame(pairs, columns=['row', 'sector', 'product', 't', 'po', 'pe', 'ts', 'so', 'se'])
    P['D'] = P.so - P.po; P['De'] = np.hypot(P.pe, P.se)
    P = P.sort_values('De').drop_duplicates(['row', 'sector']).sort_values(['row', 't'])
    return P

def line(t, y, e):
    s2 = 0.0
    for _ in range(60):
        w = 1/(e**2 + s2); A = np.c_[np.ones_like(t), t]
        cov = np.linalg.inv(A.T @ (A*w[:, None])); b = cov @ (A.T @ (w*y))
        rc = np.sum(w*(y - A @ b)**2)/(len(t) - 2)
        if rc <= 1.0 or len(t) < 4: break
        s2 = s2*rc if s2 > 0 else np.median(e)**2*(rc - 1)
    return b, np.sqrt(np.diag(cov)), math.sqrt(s2)

def corr(t, po, so):
    if len(t) < 4: return np.nan
    rp = po - np.polyval(np.polyfit(t, po, 1), t); rs = so - np.polyval(np.polyfit(t, so, 1), t)
    return float(np.corrcoef(rp, rs)[0, 1])

if __name__ == '__main__':
    P = load()
    out = []
    for row, g in P.groupby('row'):
        if g.sector.nunique() < 3: continue
        t = (g.t.values - 2000)/365.25; y = g.D.values; e = g.De.values
        if t.max() - t.min() < 1.0: continue
        b, be, sc = line(t, y, e)
        w = 1/e**2; c0 = np.sum(w*(y - np.sum(w*y)/np.sum(w))**2)
        per = PER.get(row, np.nan)
        out.append(dict(row=row, tier=TIER.get(row, ''), P_d=per, n_sectors=len(g), span_yr=round(t.max() - t.min(), 2),
                        slope_min_yr=round(b[1], 3), slope_err=round(be[1], 3),
                        z=round(b[1]/be[1], 2), scatter_min=round(sc, 2), chi2_const=round(c0, 1), dof_const=len(g) - 1,
                        D_range_min=round(y.max() - y.min(), 1), corr_pri_sec=round(corr(t, g.po.values, g.so.values), 2),
                        readme=bool(re.search(r'\b' + re.escape(row) + r'\b', README)),
                        sectors=' '.join(f's{s}:{d:+.1f}+-{de:.1f}' for s, d, de in zip(g.sector, y, e))))
    R = pd.DataFrame(out).sort_values('z', key=lambda s: -s.abs())
    R.to_csv(os.path.join(HERE, 'apsidal-drift-sweep.csv'), index=False)
    print(f'{len(P)} sector pairs; {len(R)} rows with both eclipses in 3+ sectors over 1+ yr')
    fast = R[(R.P_d >= 4) & (R.slope_min_yr.abs() > 1) & (R.z.abs() >= 4) & (R.chi2_const/R.dof_const >= 9)]
    short = R[(R.P_d < 4) & (R.slope_min_yr.abs() > 1) & (R.z.abs() >= 4) & (R.chi2_const/R.dof_const >= 9)]
    print(f'z distribution: |z|<2 {(R.z.abs()<2).sum()}, 2-4 {((R.z.abs()>=2)&(R.z.abs()<4)).sum()}, >=4 {(R.z.abs()>=4).sum()}')
    cols = ['row', 'tier', 'P_d', 'n_sectors', 'span_yr', 'slope_min_yr', 'slope_err', 'z', 'scatter_min', 'chi2_const',
            'dof_const', 'corr_pri_sec', 'readme']
    pd.set_option('display.width', 250); pd.set_option('display.max_rows', 300)
    print(f'\nFast interval drift, P >= 4 d (|slope| > 1 min/yr, |z| >= 4, constant chi2/dof >= 9): {len(fast)}')
    print(fast[cols].to_string(index=False))
    print(f'\nSame cuts, P < 4 d (tides can contribute): {len(short)}')
    print(short[cols].to_string(index=False))
    for r in fast.itertuples():
        print(f'  {r.row}: {r.sectors}')
