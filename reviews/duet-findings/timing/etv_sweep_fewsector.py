"""Fast triples among the bright systems TESS has seen in only one or two sectors. Accepted systems with a tabled
period, T < 12.5 and no timing elsewhere in timing/ or triples/, that tess-point puts in one or two sectors
(through sector 110), are timed with the timing/ruwe_all_sectors.py machinery (secondaries searched only where their
window clears the primary: run(..., sec_clear=True)). Inside each sector a weighted line in time (one offset for
the secondaries) gives the O - C drift against the ephemeris fitted to all the times, and a parabola its curvature;
errors are scaled by each fit's scatter when that exceeds 1. With two sectors the difference of the drifts is a
change in the pair's line-of-sight velocity (c times the drift), which a single linear ephemeris cannot make, and
curvature inside a sector is an acceleration. A light-travel orbit wide enough to need years changes the velocity by
km/s, so tens of km/s mean a close third star (R1286, R012). Needs numpy, pandas, astropy, tess-point. Network.
Run from the repository root:
  python3 reviews/duet-findings/timing/etv_sweep_fewsector.py > reviews/duet-findings/timing/etv-sweep-fewsector-output.txt
Writes timing/etv-sweep-fewsector.csv (one row per system) and etv-sweep-fewsector-sectors.csv (one per sector)."""
import os, sys, io, glob, contextlib, concurrent.futures as cf
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R, etv_sweep_untimed as U
from tess_stars2px import tess_stars2px_function_entry as T2P

H = 'reviews/duet-findings/'; C = 299792.458; KMS = 60 / 8.64e6 * C  # km/s per (min per 100 d)


def targets():
    timed = set()
    for f in glob.glob(H + 'timing/*.csv') + glob.glob(H + 'triples/*.csv'):
        if 'fewsector' in f:
            continue
        try:
            d = pd.read_csv(f, usecols=lambda c: c in ('review_id', 'row_id'))
        except Exception:
            continue
        for c in d.columns:
            timed |= set(d[c].dropna().astype(str))
    t = pd.read_csv('catalogue/systems-table.csv', dtype=str)
    for c in ('eclipse_period_d', 'tess_mag', 'ra_deg', 'dec_deg'):
        t[c] = pd.to_numeric(t[c], errors='coerce')
    t = t[t.eclipse_period_d.notna() & (t.tess_mag < 12.5) & ~t.row_id.isin(timed)].copy()
    o = T2P(t.tic.astype(int).values, t.ra_deg.values, t.dec_deg.values)
    sec = pd.DataFrame({'tic': o[0], 's': o[3]}); sec = sec[sec.s <= 110]
    t['sectors'] = t.tic.astype(int).map(sec.groupby('tic').s.agg(lambda x: sorted(set(int(v) for v in x))))
    return t[t.sectors.map(lambda x: isinstance(x, list) and 1 <= len(x) <= 2)]


def drift(d):
    u = (d.btjd.values - d.btjd.mean()) / 100; sec = (d.kind == 'sec').values * 1.0; W = 1 / np.hypot(d.err_min.values, 0.1)
    out = {}
    for deg in (1, 2):
        cols = [np.ones(len(d)), u] + ([u ** 2] if deg == 2 else []) + ([sec] if sec.any() and not sec.all() else [])
        A = np.column_stack(cols); Aw = A * W[:, None]
        if len(d) <= A.shape[1] + 1:
            return None
        c, *_ = np.linalg.lstsq(Aw, d.oc_min.values * W, rcond=None); r = d.oc_min.values * W - Aw @ c
        k = max(1.0, float(r @ r) / (len(d) - A.shape[1])) ** 0.5; e = np.sqrt(np.diag(np.linalg.inv(Aw.T @ Aw))) * k
        if deg == 1:
            out.update(slope=c[1], slope_err=e[1], scale=k, n=len(d))
        else:
            out.update(curv=c[2], curv_err=e[2])
    return out


def one(row):
    rid, tic, P = row.row_id, int(row.tic), float(row.eclipse_period_d)
    try:
        ks = U.keys_in(tic, row.sectors); R.keys = lambda _t, _k=ks: _k
        with contextlib.redirect_stdout(io.StringIO()):
            ev, eph = R.run(rid, tic, P, sec_clear=True)
        if ev is None:
            return rid, None, None, 'no light curves or no events'
        ev = ev[ev.best]; rows = []
        for s, d in ev.groupby('sector'):
            m = np.median(d.oc_min); z = np.abs(d.oc_min - m) / max(1.4826 * np.median(np.abs(d.oc_min - m)), np.median(d.err_min))
            x = drift(d[z < 5])
            if x:
                rows.append(dict(review_id=rid, sector=s, product=d['product'].iloc[0], btjd=d.btjd.mean(), **x))
        sm = pd.DataFrame(rows)
        res = dict(review_id=rid, tic=tic, P=eph['P'], tmag=row.tess_mag, n_sectors=len(sm), sec_phase=eph['sec_phase'],
                   sec_snr=eph['sec_snr'], n_events=len(ev))
        if len(sm) == 0:
            return rid, res, sm, 'too few events'
        cs = sm.curv / sm.curv_err; i = int(np.argmax(np.abs(cs.values)))
        res.update(max_curv_sigma=float(cs.iloc[i]), max_curv=float(sm.curv.iloc[i]), max_curv_sector=int(sm.sector.iloc[i]))
        if len(sm) == 2:
            a, b = sm.iloc[0], sm.iloc[1]; dv = (b.slope - a.slope) * KMS; de = np.hypot(a.slope_err, b.slope_err) * KMS
            res.update(gap_d=float(b.btjd - a.btjd), dv_kms=dv, dv_err=de, dv_sigma=dv / de)
        return rid, res, sm, ''
    except Exception as x:
        return rid, None, None, f'error: {x}'


def main(workers=4):
    t = targets()
    print(f'{len(t)} targets: accepted, period tabled, T < 12.5, no other timing, 1-2 TESS sectors through 110 '
          f'({(t.sectors.map(len) == 1).sum()} with one, {(t.sectors.map(len) == 2).sum()} with two)')
    rows, secs = [], []
    with cf.ProcessPoolExecutor(workers) as ex:
        for rid, res, sm, note in ex.map(one, [r for _, r in t.iterrows()]):
            if res is None:
                rows.append(dict(review_id=rid, note=note)); continue
            res['note'] = note; rows.append(res)
            if sm is not None and len(sm):
                secs.append(sm)
    S = pd.DataFrame(rows); D = pd.concat(secs) if secs else pd.DataFrame()
    S.to_csv(H + 'timing/etv-sweep-fewsector.csv', index=False, float_format='%.5g')
    D.to_csv(H + 'timing/etv-sweep-fewsector-sectors.csv', index=False, float_format='%.5g')
    pd.set_option('display.width', 220)
    ok = S[S.n_sectors.fillna(0) > 0]
    print(f'timed: {len(ok)}; failed: {len(S) - len(ok)}')
    two = ok[ok.n_sectors == 2]
    print(f'\ntwo sectors timed: {len(two)}; |velocity change| > 4 sigma: {(two.dv_sigma.abs() > 4).sum()}')
    print(two[two.dv_sigma.abs() > 3].sort_values('dv_sigma', key=abs, ascending=False)[
        ['review_id', 'tic', 'P', 'tmag', 'gap_d', 'dv_kms', 'dv_err', 'dv_sigma', 'max_curv_sigma', 'sec_snr']].to_string(index=False))
    print(f'\ncurvature inside a sector > 4 sigma: {(ok.max_curv_sigma.abs() > 4).sum()} of {len(ok)}')
    print(ok[ok.max_curv_sigma.abs() > 3].sort_values('max_curv_sigma', key=abs, ascending=False)[
        ['review_id', 'tic', 'P', 'tmag', 'n_sectors', 'max_curv_sector', 'max_curv', 'max_curv_sigma', 'n_events']].to_string(index=False))
    print('\nnotes:'); print(S[S.note.fillna('') != ''][['review_id', 'note']].to_string(index=False))


if __name__ == '__main__':
    main()
