"""The 62 host rows whose TESS light curves on MAST's bucket cover a single sector (Earthshine's population fits,
host-table/earthshine-pop-results-855.csv, sectors == 1): is the tabled period the period of the row's own eclipses in
that sector? Every primary is timed with a template from the star's finest light curve (two_eclipse_tools.py, one
product), twice: the second time on a template refolded at the first pass's period, since a wrong period smears it.
A straight ephemeris through the primaries gives the in-sector period and its error (scaled by sqrt(chi2/dof) when
above 1, with a 0.2 min floor per eclipse). Reported per row: the tabled period's offset in sigma, and the hours by
which the tabled period misplaces the eclipse on 2026-12-10 (BTJD 4384.5) against the in-sector one, with the
in-sector period's own error carried to that date.
Run from the repository root:  python3 reviews/duet-findings/timing/one_sector_periods.py [few]
Writes timing/one-sector-periods.csv and prints to timing/one-sector-periods-output.txt; with "few", the same for the
rows with two or three sectors, to timing/few-sector-periods.csv and few-sector-periods-output.txt.
Needs numpy, pandas, astropy. Network on first run (MAST's public bucket)."""
import os, sys, io
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from two_eclipse_tools import retime, setup, BEST
HERE = os.path.dirname(os.path.abspath(__file__))
NOW = 4384.5


def pass_(tic, P, half):
    D, k, T0, sec = setup(tic, P, half); ev = retime(P, D, k, T0, sec, half)
    if ev.empty: return None
    best = min(ev['product'].unique(), key=BEST.index)
    q = ev[(ev.err_min < 10) & (ev['product'] == best) & (ev.eclipse == 'pri')]
    if len(q) < 3 or q.cycle.nunique() < 3: return dict(n=len(q), product=best, sector=k[0])
    s = np.maximum(q.err_min.values, 0.2); X = np.vstack([np.ones(len(q)), q.cycle]).T
    A = X / s[:, None]; c = np.linalg.lstsq(A, q.oc_min.values / s, rcond=None)[0]; cov = np.linalg.inv(A.T @ A)
    chi = np.sum(((q.oc_min.values - X @ c) / s) ** 2); dof = len(q) - 2; sc = max(1, np.sqrt(chi / dof)) if dof else 1
    return dict(n=len(q), product=best, sector=k[0], P=P + c[1] / 1440, eP=np.sqrt(cov[1, 1]) * sc / 1440,
                T0=T0 + c[0] / 1440, chi2=chi, dof=dof, span_cycles=int(q.cycle.max() - q.cycle.min()))


def one(row):
    rid, tic, Pt, T14 = row
    half = float(np.clip(T14 / 24 / Pt / 2, 0.006, 0.08)) if np.isfinite(T14) else 0.02
    try:
        a = pass_(int(tic), Pt, half)
        if a is None or 'P' not in a: return dict(review_id=rid, tic=tic, P_tab=Pt, half=half, **(a or {}), note='too few primaries')
        b = pass_(int(tic), a['P'], half)
        if b is None or 'P' not in b: b = a
        return dict(review_id=rid, tic=tic, P_tab=Pt, half=half, **b)
    except Exception as e:
        return dict(review_id=rid, tic=tic, P_tab=Pt, half=half, note=f'error {type(e).__name__}')


def report(R, tag, label):
    R['z_tab'] = (R.P_tab - R.P) / R.eP
    n = np.round((NOW - R.T0) / R.P)
    R['drift_h_2026'] = (R.P_tab - R.P) * n * 24; R['own_err_h_2026'] = R.eP * n * 24
    R['dur_h'] = R.half * 2 * R.P_tab * 24
    R.round(7).to_csv(os.path.join(HERE, f'{tag}-periods.csv'), index=False)
    out = io.StringIO()
    def pr(*a):
        print(*a); print(*a, file=out)
    ok = R[R.P.notna()]
    far = ok[(ok.drift_h_2026.abs() > ok.dur_h) & (ok.drift_h_2026.abs() > 3 * ok.own_err_h_2026)]
    pr(f"{len(R)} {label}; {len(ok)} with three or more timed primaries")
    pr(f"tabled period beyond 3 sigma of the timed one: {(ok.z_tab.abs() > 3).sum()}; beyond 5 sigma: {(ok.z_tab.abs() > 5).sum()}")
    pr(f"tabled period misplaces the 2026-12-10 eclipse by more than its duration: {(ok.drift_h_2026.abs() > ok.dur_h).sum()}; "
       f"by more than 3x the timed period's own carried error and its duration: {len(far)}")
    pr(f"timed period's own carried error on 2026-12-10 exceeds the eclipse duration: {(ok.own_err_h_2026 > ok.dur_h).sum()} "
       f"(median {ok.own_err_h_2026.median():.1f} h against median duration {ok.dur_h.median():.1f} h)")
    pr("\nrows with |z| > 3, sorted by drift:")
    pr(ok[ok.z_tab.abs() > 3].sort_values('drift_h_2026', key=abs, ascending=False)[
        ['review_id', 'sector', 'product', 'n', 'span_cycles', 'P_tab', 'P', 'eP', 'z_tab', 'drift_h_2026', 'own_err_h_2026', 'dur_h']].round(6).to_string(index=False))
    pr("\nno period:", R[R.P.isna()][['review_id', 'n', 'note']].to_dict('records'))
    open(os.path.join(HERE, f'{tag}-periods-output.txt'), 'w').write(out.getvalue())
    return R


if __name__ == '__main__':
    # default: the single-sector rows; "few": the rows with two or three sectors in Earthshine's fits (one straight
    # ephemeris through every primary of the finest product; cycle numbers from the tabled period)
    few = len(sys.argv) > 1 and sys.argv[1] == 'few'
    h = pd.read_csv('reviews/duet-findings/host-table/earthshine-pop-results-855.csv')
    h = h[h.sectors.isin([2, 3])] if few else h[h.sectors == 1]
    with ProcessPoolExecutor(8) as ex:
        R = pd.DataFrame(list(ex.map(one, [tuple(r) for r in h[['review_id', 'tic', 'P_d', 'T14_fit_h']].itertuples(index=False)])))
    report(R, 'few-sector' if few else 'one-sector', 'host rows with two or three TESS sectors' if few else 'single-sector host rows')
