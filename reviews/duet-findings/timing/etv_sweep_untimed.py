"""Eclipse timing of the accepted systems that the timing survey (etv-summary.csv) never timed.

Targets: accepted systems with a tabled period, primary depth >= 100 ppt, TESS magnitude < 12.5, and four or more
TESS sectors (tess-point, up to sector 110) spanning 40 sectors or more, whose TIC is not in etv-summary.csv.
Each is timed with ruwe_all_sectors.run (SPOC, TESS-SPOC and QLP light curves from MAST's public bucket, one template
per target, best product per sector; QLP left out in sectors 14-15 and from 100 on, where its clock is not
barycentric, time_offsets.py), listing the bucket only in the target's own sectors. Per sector, primary O - C means
(ruwe_all_sectors.sector_means); a sector-level reduced chi-square about a line with a 0.5 min floor, as in
etv_candidates.py, and the same about a parabola. A sector off alone by more than 10 min while its neighbours agree is
marked as a probable measurement problem.
Needs numpy, pandas, astropy, tess-point. Network. Run from the repository root (about an hour, four workers):
  python3 reviews/duet-findings/timing/etv_sweep_untimed.py
Writes timing/etv-sweep-untimed-sectors.csv (sector means), etv-sweep-untimed.csv (one row per target) and
etv-sweep-untimed-output.txt.
"""
import os, sys, re, io, contextlib, concurrent.futures as cf, urllib.request
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R
from tess_stars2px import tess_stars2px_function_entry as T2P

OUT = 'reviews/duet-findings/timing/'


def targets():
    s = pd.read_csv(OUT + 'etv-summary.csv', dtype=str); timed = set(s.tic)
    t = pd.read_csv('catalogue/systems-table.csv', dtype=str)
    t = t[~t.tic.isin(timed) & ~t.row_id.isin(timed)]
    for c in ('eclipse_period_d', 'primary_depth_ppt', 'tess_mag', 'ra_deg', 'dec_deg'):
        t[c] = pd.to_numeric(t[c], errors='coerce')
    t = t[t.eclipse_period_d.notna()].copy()
    o = T2P(t.tic.astype(int).values, t.ra_deg.values, t.dec_deg.values)
    sec = pd.DataFrame({'tic': o[0], 's': o[3]}); sec = sec[sec.s <= 110]
    g = sec.groupby('tic').s.agg(lambda x: sorted(set(int(v) for v in x)))
    t['sectors'] = t.tic.astype(int).map(g)
    t = t[t.sectors.notna()]
    t = t[(t.sectors.map(len) >= 4) & (t.sectors.map(lambda x: x[-1] - x[0]) >= 40) & (t.primary_depth_ppt >= 100) & (t.tess_mag < 12.5)]
    return t


def keys_in(tic, sectors):
    tt = f'{int(tic):016d}'; tp = f'{tt[0:4]}/{tt[4:8]}/{tt[8:12]}/{tt[12:16]}/'
    pre = [p for s in sectors for p in (f'tess/public/tid/s{s:04d}/{tp}', f'mast/hlsp/tess-spoc/s{s:04d}/target/{tp}', f'mast/hlsp/qlp/s{s:04d}/{tp}')]
    def ls(p):
        for _ in range(3):
            try:
                x = urllib.request.urlopen(R.B + '?list-type=2&prefix=' + p, timeout=40).read().decode()
                return [k for k in re.findall(r'<Key>([^<]+)</Key>', x) if k.endswith('lc.fits') or k.endswith('llc.fits')]
            except Exception:
                pass
        return []
    out = []
    for p in pre:
        out += [k for k in ls(p) if 'fast-lc' not in k]
    return out


def chi_fit(sm, deg):
    x = (sm.btjd.values - 3000) / 1000; y = sm.oc_min.values; e = np.hypot(sm.err_min.values, 0.5)
    A = np.vstack([x ** k for k in range(deg + 1)]).T / e[:, None]
    c, *_ = np.linalg.lstsq(A, y / e, rcond=None); r = y / e - A @ c
    return float(np.sum(r ** 2)), len(y) - deg - 1, c


def one(row):
    rid, tic, P = row.row_id, int(row.tic), float(row.eclipse_period_d)
    try:
        ks = keys_in(tic, row.sectors)
        R.keys = lambda _t, _k=ks: _k
        with contextlib.redirect_stdout(io.StringIO()):
            ev, eph = R.run(rid, tic, P)
        if ev is None:
            return rid, None, 'no light curves or no events'
        sm = R.sector_means(ev); sm = sm[sm.kind == 'pri'].sort_values('btjd')
        sm.insert(0, 'review_id', rid)
        return rid, (sm, eph, len(ev)), ''
    except Exception as x:
        return rid, None, f'error: {x}'


def main():
    t = targets()
    print(f'{len(t)} targets: accepted, not in etv-summary.csv, period tabled, depth >= 100 ppt, Tmag < 12.5, '
          f'>= 4 sectors spanning >= 40')
    rows, secs = [], []
    with cf.ProcessPoolExecutor(4) as ex:
        for rid, res, note in ex.map(one, [r for _, r in t.iterrows()]):
            if res is None:
                rows.append(dict(review_id=rid, note=note)); print(f'  {rid}: {note}', flush=True); continue
            sm, eph, nev = res; secs.append(sm)
            n = len(sm)
            if n < 3:
                rows.append(dict(review_id=rid, n_sectors=n, n_events=nev, P_fit=eph['P'], note='fewer than 3 sectors timed'))
                print(f'  {rid}: {n} sectors timed', flush=True); continue
            c1, d1, _ = chi_fit(sm, 1); c2, d2, cq = chi_fit(sm, 2) if n >= 4 else (np.nan, 0, [0, 0, 0])
            oc = sm.oc_min.values; med = np.median(oc)
            lone = n >= 4 and any(abs(oc[i] - med) > 10 and abs(oc[i - 1] - med) < 3 and abs(oc[i + 1] - med) < 3 for i in range(1, n - 1))
            rows.append(dict(review_id=rid, n_sectors=n, n_events=nev, P_fit=eph['P'], span_yr=(sm.btjd.max() - sm.btjd.min()) / 365.25,
                             range_min=float(oc.max() - oc.min()), chi2r_lin=c1 / max(d1, 1), chi2r_quad=c2 / max(d2, 1) if d2 else np.nan,
                             quad_coef_min=float(cq[2]) if n >= 4 else np.nan, lone_jump=bool(lone), note=''))
            print(f'  {rid}: {n} sectors, O-C range {oc.max()-oc.min():.1f} min, reduced chi2 line {c1/max(d1,1):.1f}'
                  + (f', parabola {c2/max(d2,1):.1f}' if d2 else ''), flush=True)
    S = pd.concat(secs); S.to_csv(OUT + 'etv-sweep-untimed-sectors.csv', index=False, float_format='%.6g')
    D = pd.DataFrame(rows); D.to_csv(OUT + 'etv-sweep-untimed.csv', index=False, float_format='%.6g')
    ok = D[D.chi2r_lin.notna()]
    print(f'\ntimed in 3+ sectors: {len(ok)}; sector-level reduced chi2 (0.5 min floor) about a line > 5: {(ok.chi2r_lin > 5).sum()}, > 20: {(ok.chi2r_lin > 20).sum()}')
    cand = ok[(ok.chi2r_lin > 20)].sort_values('chi2r_lin', ascending=False)
    print('\nreduced chi2 > 20 about a line:')
    print(cand[['review_id', 'n_sectors', 'span_yr', 'range_min', 'chi2r_lin', 'chi2r_quad', 'lone_jump']].round(2).to_string(index=False))


if __name__ == '__main__':
    main()
