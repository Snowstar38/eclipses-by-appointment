"""Eclipse-timing sweep of the December 20 additions (the house's orbit recheck) on the house's per-eclipse primary
times, as additions_etv_sweep.py does for the December 19 additions.
Times: reviews/2026-12-20-orbit-recheck/timing/stars/<TIC>.json 'events' with good == True (QLP apertures, clocks
already corrected by the house for sectors 14, 15, 80, 83, 85 and 100-104), O-C against that file's own P and T0.
Rows: the catalogue's rows (catalogue/systems-table.csv) whose TIC has such a file. Per sector: weighted mean O-C; its
error is the formal one times sqrt of the sector's own reduced chi2 where that exceeds 1 (one eclipse: no inflation),
with a 0.3-min floor. Kept: >= 4 sectors over >= 1 yr. On the sector means: chi2 of a line and of a parabola,
p-values, and 'lone' where the line's excess (p < 1e-3) is gone (p > 0.01) once the single worst sector is dropped.
For each departure, a circular light-travel orbit (line plus A sin + B cos of 2 pi t/P3, linear in all but P3) on a
grid of P3 from 1 to 40 yr (log steps, 400): best P3, half-amplitude, chi2, and the P3 range within 4 of the best;
with the span of the sectors, an outer period longer than about twice the span is not measured.
Writes additions-dec20-etv-sweep.csv and additions-dec20-etv-sectors.csv; prints the departures.
Run from the repository root:  python3 reviews/duet-findings/timing/additions_dec20_etv_sweep.py > reviews/duet-findings/timing/additions-dec20-etv-sweep-output.txt
Needs numpy, pandas, scipy."""
import os, json, glob
import numpy as np, pandas as pd
from scipy.stats import chi2 as C2
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
STARS = os.path.join(ROOT, '2026-12-20-orbit-recheck', 'timing', 'stars')
FLOOR = 0.3


def fitpoly(t, y, e, deg):
    X = np.vander(t, deg + 1); W = 1/e
    c = np.linalg.lstsq(X*W[:, None], y*W, rcond=None)[0]
    return float(np.sum(((y - X @ c)/e)**2)), len(t) - deg - 1, c


def ltt_grid(t, y, e):
    best, res = None, []
    for P3 in np.exp(np.linspace(np.log(1.0), np.log(40.0), 400)):
        X = np.c_[np.ones_like(t), t, np.sin(2*np.pi*t/P3), np.cos(2*np.pi*t/P3)]; W = 1/e
        c = np.linalg.lstsq(X*W[:, None], y*W, rcond=None)[0]
        chi = float(np.sum(((y - X @ c)/e)**2)); res.append((P3, chi, float(np.hypot(c[2], c[3]))))
        if best is None or chi < best[1]: best = res[-1]
    ok = [r[0] for r in res if r[1] <= best[1] + 4]
    return best, (min(ok), max(ok))


def sector_means(d):
    ev = pd.DataFrame(d['events'])
    if ev.empty or 'good' not in ev: return None
    ev = ev[ev.good].copy()
    if len(ev) < 4: return None
    ev['oc'] = (ev.tc - (d['T0'] + ev.n*d['P']))*1440; ev['e'] = ev.et*1440
    rows = []
    for s, g in ev.groupby('sector'):
        w = g.e**-2; m = float(np.sum(w*g.oc)/np.sum(w)); err = float(np.sqrt(1/np.sum(w)))
        r = float(np.sum(((g.oc - m)/g.e)**2)/(len(g) - 1)) if len(g) > 1 else 1.0
        rows.append(dict(sector=int(s), n=len(g), btjd=float(g.tc.mean()), oc=m, err=max(FLOOR, err*np.sqrt(max(1.0, r))), rchi_in=r))
    return pd.DataFrame(rows)


def main():
    cat = pd.read_csv(os.path.join(ROOT, '..', 'catalogue', 'systems-table.csv'))
    rid = dict(zip(cat.tic, cat.row_id)); conf = dict(zip(cat.tic, cat.confidence))
    out, secrows = [], []
    for f in sorted(glob.glob(os.path.join(STARS, '*.json'))):
        d = json.load(open(f)); tic = int(d['tic'])
        if tic not in rid: continue
        s = sector_means(d)
        if s is None or len(s) < 4: continue
        span = (s.btjd.max() - s.btjd.min())/365.25
        if span < 1: continue
        t = (s.btjd.values - 3000)/365.25; y = s.oc.values; e = s.err.values
        c1, d1, _ = fitpoly(t, y, e, 1); c2, d2, cq = fitpoly(t, y, e, 2)
        p1 = C2.sf(c1, d1); p2 = C2.sf(c2, d2) if d2 > 0 else np.nan
        lone = False
        if p1 < 1e-3 and len(s) >= 5:
            best = max(C2.sf(*fitpoly(np.delete(t, k), np.delete(y, k), np.delete(e, k), 1)[:2]) for k in range(len(t)))
            lone = bool(best > 0.01)
        out.append(dict(review_id=rid[tic], tic=tic, confidence=conf[tic], P=d['P'], P_dr4=d.get('P_gaia_list'), depth_ppt=d.get('depth_ppt'),
                        n_sectors=len(s), n_events=int(s.n.sum()), span_yr=round(span, 2), range_min=round(float(y.max() - y.min()), 2),
                        median_err_min=round(float(np.median(e)), 2), chi2_line=round(c1, 1), dof_line=d1, p_line=p1,
                        chi2_quad=round(c2, 1), dof_quad=d2, p_quad=p2, quad_min_yr2=round(2*float(cq[0]), 3), lone=lone))
        for _, r in s.iterrows():
            secrows.append(dict(review_id=rid[tic], tic=tic, sector=int(r.sector), btjd=round(r.btjd, 3), oc_min=round(r.oc, 2),
                                err_min=round(r.err, 2), n=int(r.n), rchi_in=round(r.rchi_in, 2)))
    df = pd.DataFrame(out).sort_values('p_line'); df.to_csv(os.path.join(HERE, 'additions-dec20-etv-sweep.csv'), index=False)
    pd.DataFrame(secrows).to_csv(os.path.join(HERE, 'additions-dec20-etv-sectors.csv'), index=False)
    print(f'December 20 additions with house per-eclipse times: {len(df)} rows kept (>= 4 sectors over >= 1 yr)')
    dep = df[(df.p_line < 1e-3)]
    print(f'line p < 1e-3: {len(dep)} ({(~dep.lone).sum()} not from one sector); line p < 1e-3 and a parabola also failing (p < 1e-3): {(dep.p_quad < 1e-3).sum()}')
    print('\nDepartures (sector means, errors inflated by within-sector scatter):')
    sec = pd.DataFrame(secrows)
    for _, r in dep.iterrows():
        g = sec[sec.tic == r.tic].sort_values('sector')
        means = ' '.join(f's{int(a)}:{b:+.1f}' for a, b in zip(g.sector, g.oc_min))
        print(f'  {r.review_id:6s} TIC {r.tic:10d} {r.confidence:9s} P {r.P:9.5f}  {r.n_sectors} sectors {r.span_yr:.1f} yr  range {r.range_min:5.1f} min  '
              f'line {r.chi2_line:.0f}/{r.dof_line}  parabola {r.chi2_quad:.0f}/{r.dof_quad}{"  (one sector)" if r.lone else ""}')
        print(f'         {means}')
        if r.n_sectors >= 5:
            gg = g.sort_values('btjd'); tt = (gg.btjd.values - 3000)/365.25
            (P3, chi, A), (lo, hi) = ltt_grid(tt, gg.oc_min.values, gg.err_min.values)
            print(f'         circular light travel: P3 {P3:.1f} yr (within 4: {lo:.1f}-{hi:.1f}), half-amplitude {A:.1f} min, chi2 {chi:.0f}/{r.n_sectors - 4}')


if __name__ == '__main__':
    main()
