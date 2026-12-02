"""Timing candidates with long eclipses, re-timed on QLP's SAP flux.

ruwe_all_sectors.load reads QLP's detrended flux, which removes most of an eclipse longer than about 10 h and part of
one of 5-9 h (apsidal_sap.py). The two-eclipse tests of the timing section (shallow_sweep_both_eclipses.py,
etv_sweep_shallow.py, sec_pri_drift_events.py) used that flux. Here the candidates whose fitted T14 (Earthshine's
855-row durations) is 5 h or more are timed twice with the same machinery, once with QLP's detrended flux and once
with its SAP flux (TESS-SPOC/SPOC PDCSAP either way): per QLP sector the primary depth in each flux, per sector the
primary and secondary means, and per run the common motion (pri + sec)/2 and the differential (sec - pri)/2 about a
line (range, chi-square), and where QLP and TESS-SPOC cover the same sector the difference of their times.
Needs numpy, pandas, astropy. Run from the repository root (network: stpubdata); prints to
timing/long-eclipse-retime-output.txt and writes timing/long-eclipse-retime-sectors.csv."""
import os, sys, shutil
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R

OUT = 'reviews/duet-findings/timing/'
ACC = 'accepted-systems.csv'
E = 'reviews/duet-findings/host-table/earthshine-pop-results-855.csv'
IDS = sys.argv[1:] or ['R1257', 'R1346', 'R1314', 'R1094', 'R1213', 'R1523', 'R1000', 'R1253']
_load = R.load
L = []
def say(s=''):
    print(s); L.append(s); sys.stdout.flush()


def line_stats(t, y, e):
    if len(t) < 3:
        return np.nan, np.nan, len(t)
    W = 1 / e ** 2; A = np.vstack([np.ones_like(t), t - t.mean()]).T
    c = np.linalg.solve(A.T @ (A * W[:, None]), A.T @ (W * y)); r = y - A @ c
    return np.ptp(r), float(np.sum(W * r ** 2)), len(t) - 2


def analyse(ev):
    sm = R.sector_means(ev)
    pr = sm[sm.kind == 'pri'].set_index('sector'); se = sm[sm.kind == 'sec'].set_index('sector')
    both = pr.index.intersection(se.index)
    out = dict(sm=sm)
    if len(both) >= 3:
        t = pr.loc[both, 'btjd'].values / 365.25
        ep, es = pr.loc[both, 'err_min'].values, se.loc[both, 'err_min'].values
        com = (pr.loc[both, 'oc_min'].values + se.loc[both, 'oc_min'].values) / 2
        dif = (se.loc[both, 'oc_min'].values - pr.loc[both, 'oc_min'].values) / 2
        ee = 0.5 * np.hypot(ep, es)
        out['common'] = line_stats(t, com, ee); out['diff'] = line_stats(t, dif, ee)
        rc = com - np.polyval(np.polyfit(t, com, 1, w=1 / ee), t); rd = dif - np.polyval(np.polyfit(t, dif, 1, w=1 / ee), t)
        out['corr'] = float(np.corrcoef(rc, rd)[0, 1])
    # QLP vs TESS-SPOC in the same sector, per event
    m = ev.pivot_table(index=['sector', 'kind', 'cycle'], columns='product', values='oc_min')
    if {'qlp', 'tess-spoc'} <= set(m.columns):
        d = (m['qlp'] - m['tess-spoc']).dropna()
        out['qlp_minus_tspoc'] = (float(np.abs(d).max()) if len(d) else np.nan, float(np.median(d)) if len(d) else np.nan, len(d))
    return out


def run(rid, tic, P0, raw):
    R.CACHE = os.path.join(os.path.expanduser('~/.cache/eba-tess'), 'le-' + rid)
    R.load = (lambda k, raw_=False: _load(k, raw=True)) if raw else _load
    try:
        return R.run(rid, tic, P0, sec_min=8, durs=(0.06, 0.1, 0.15, 0.22, 0.3, 0.45))
    finally:
        R.load = _load


def depths(tic, eph):
    P, t0, D = eph['P'], eph['t0'], eph['D']; w = 2.2 * D; rows = []
    for k in R.keys(tic):
        if R.product(k) != 'qlp' or R.sector(k) in (14, 15) or R.sector(k) >= 100:
            continue
        d = {}
        for raw in (False, True):
            r = _load(k, raw=raw)
            if r is None:
                break
            t, f = r; y = R.flatten(t, f, P, t0, w)
            inn = np.abs(((t - t0) / P + 0.5) % 1 - 0.5) * P < D / 4
            if inn.sum() < 3:
                break
            d[raw] = -np.median(y[inn])
        if len(d) == 2:
            rows.append((R.sector(k), d[False], d[True]))
    return rows


acc = pd.read_csv(ACC).set_index('review_id'); es = pd.read_csv(E).drop_duplicates('review_id').set_index('review_id')
say("Timing candidates with T14 >= 5 h, timed on QLP's detrended flux and on its SAP flux (min; sector means; common = (pri+sec)/2, diff = (sec-pri)/2 about a line)")
allrows = []
for rid in IDS:
    tic = int(acc.loc[rid, 'tic']); P0 = float(es.loc[rid, 'P_d']); T14 = float(es.loc[rid, 'T14_fit_h'])
    say(f"\n{rid} TIC {tic}: P {P0} d, T14 {T14:.2f} h")
    res = {}
    for raw in (False, True):
        try:
            ev, eph = run(rid, tic, P0, raw)
        except Exception as x:
            say(f"   {'SAP' if raw else 'detrended'}: error {type(x).__name__} {x}"); continue
        if ev is None:
            say('   no light curves'); continue
        a = analyse(ev); res[raw] = (ev, eph, a)
        lab = 'SAP      ' if raw else 'detrended'
        s = f"   {lab}: box {eph['D'] * 24:.1f} h, secondary at {eph['sec_phase']:.4f} (S/N {eph['sec_snr']:.0f}); sectors " + ', '.join(
            f"s{g.sector.iloc[0]} " + '/'.join(f"{r.kind[0]} {r.oc_min:+.1f}±{r.err_min:.1f}" for r in g.itertuples())
            for _, g in a['sm'].groupby('sector'))
        say(s)
        if 'common' in a:
            say(f"      common range {a['common'][0]:.1f} min (chi2 {a['common'][1]:.0f} for {a['common'][2]}), diff range {a['diff'][0]:.1f} min "
                f"(chi2 {a['diff'][1]:.0f} for {a['diff'][2]}), residual correlation {a['corr']:+.2f}")
        if 'qlp_minus_tspoc' in a:
            q = a['qlp_minus_tspoc']; say(f"      QLP minus TESS-SPOC on the same eclipses: max |{q[0]:.1f}| min, median {q[1]:+.1f} ({q[2]} eclipses)")
        sm = a['sm'].copy(); sm['review_id'] = rid; sm['flux'] = 'sap' if raw else 'detrended'; allrows.append(sm)
    if True in res:
        dp = depths(tic, res[True][1])
        if dp:
            say('   QLP primary depth, detrended / SAP (ppt): ' + ', '.join(f"s{s} {a * 1e3:.1f}/{b * 1e3:.1f}" for s, a, b in dp))
    shutil.rmtree(os.path.join(os.path.expanduser('~/.cache/eba-tess'), 'le-' + rid), ignore_errors=True)
pd.concat(allrows).to_csv(OUT + 'long-eclipse-retime-sectors.csv', index=False, float_format='%.4f')
open(OUT + 'long-eclipse-retime-output.txt', 'w').write('\n'.join(L) + '\n')
