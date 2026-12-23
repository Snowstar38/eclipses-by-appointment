"""Cube-against-light-curve timing, sector by sector, for one catalogue row: every
listed sector is timed (period from catalogue/systems-table.csv) on the full-frame cube (cube_retime.cube_lc photometry, each event with its own trapezoid shape,
triple_events.events) and its cube O-C mean is set against the light curves' sector mean (timing/ruwe_all_sectors) for the
same sector, primaries and secondaries apart. A steady cube-minus-light-curve offset is the two methods' different centre
(trapezoid against template); one that changes from sector to sector is a timing error in one of them, which then also
enters any fit of the light-curve sector means.
Run from the repository root: python3 reviews/duet-findings/timing/cube_vs_lc_sectors.py R3091 1,13,27,67,94,95,102,103
Writes timing/<row>-cube-vs-lc-output.txt and <row>-cube-vs-lc.csv, and the per-eclipse times behind both:
<row>-cube-events.csv (each cube eclipse: sector, kind, integer cycle on this ephemeris, BTJD, error, O-C) and
<row>-lc-events.csv (each light-curve eclipse as ruwe_all_sectors.run timed it, with the same integer cycle), so that no
epoch has to be recovered from a sector mean's averaged cycle.
"""
import os, sys, math
import numpy as np, pandas as pd
D = 'reviews/duet-findings/'
ROW, SECS = sys.argv[1], [int(x) for x in sys.argv[2].split(',')]
sys.path.insert(0, D + 'timing'); sys.path.insert(0, D + 'triples')
import ruwe_all_sectors as R
sys.argv = [sys.argv[0]]
import cube_retime as CR
import triple_events as TE
from additions_dec20_secondaries import windows
from dr4_outer_ltt import delay
from tess_stars2px import tess_stars2px_function_entry as s2p, tess_stars2px_reverse_function_entry as p2s
h = pd.read_csv('catalogue/systems-table.csv').set_index('row_id').loc[ROW]
TIC, RA, DEC = int(h.tic), float(h.ra_deg), float(h.dec_deg)
out = []; say = lambda s: (print(s, flush=True), out.append(s))
_meta, _loc = CR.FW.cube_meta, CR.FW.locate
def locate(s_, ra, dec):
    l = _loc(s_, ra, dec)
    if l: return l
    o = s2p(TIC, ra, dec, trySector=s_)
    return [(int(o[4][0]), int(o[5][0]), float(o[6][0]), float(o[7][0]))] if len(o[3]) else []
def meta(s_, cam, ccd):
    m = _meta(s_, cam, ccd)
    if m and not np.isfinite(m['wcs'].get('CRVAL1', np.nan)):
        rc = p2s(s_, cam, ccd, 1024.0, 1024.0); m = dict(m); m['wcs'] = dict(m['wcs'], CRVAL1=rc[0], CRVAL2=rc[1])
    return m
CR.FW.cube_meta, CR.FW.locate = meta, locate
ev, eph = R.run(ROW, TIC, float(h.eclipse_period_d))
P, t0, ph2, T14 = eph['P'], eph['t0'], eph['sec_phase'], eph['D']
sm = R.sector_means(ev)
say(f'{ROW} (TIC {TIC}): P {P:.7f} T0 {t0:.5f} secondary phase {ph2:.4f} (snr {eph["sec_snr"]:.0f}); light-curve sector means:')
for _, q in sm.sort_values(['sector', 'kind']).iterrows():
    say(f'  s{int(q.sector)} {q.kind} {q["product"]}: {q.oc_min:+.2f} +- {q.err_min:.2f} min')
rows = []
for SEC in SECS:
    try: lc = CR.cube_lc(SEC, RA, DEC)
    except ValueError as err: lc = None; say(f' sector {SEC}: {err}')
    if lc is None: say(f' sector {SEC}: no cube photometry'); continue
    t, y = lc[0], lc[1]; s = np.full(len(t), SEC)
    for kind, ph in (('pri', 0.0), ('sec', ph2)):
        if kind == 'sec' and eph['sec_snr'] < 15: continue
        ws = windows(t, y, s, P, t0, T14, ph)
        if len(ws) < 2: continue
        shp, evs = TE.events(ws, T14, P, t0, kind, ph)
        for e in evs:
            if e['err_min'] > 10: continue
            rows.append(dict(sector=SEC, kind=kind, cycle=e['cycle'], btjd=e['btjd'], err_min=e['err_min'],
                             oc_min=(e['btjd'] - (t0 + (e['cycle'] + ph)*P))*1440, depth_ppt=shp[1]*1e3, t14_h=shp[2]*24))
cb = pd.DataFrame(rows)
def wmean(g):
    w = 1/g.err_min**2; m = float(np.sum(w*g.oc_min)/w.sum()); e = float(1/np.sqrt(w.sum()))
    sc = math.sqrt(max(1.0, float(np.sum(w*(g.oc_min - m)**2))/max(len(g) - 1, 1))); return m, e*sc
say('cube O-C means against the same ephemeris, and cube minus light curve:')
tab = []
for SEC in SECS:
    for kind in ('pri', 'sec'):
        g = cb[(cb.sector == SEC) & (cb.kind == kind)] if len(cb) else cb
        if g.empty: continue
        m, e = wmean(g); q = sm[(sm.sector == SEC) & (sm.kind == kind)]
        lcm = float(q.oc_min.iloc[0]) if len(q) else np.nan; lce = float(q.err_min.iloc[0]) if len(q) else np.nan
        tab.append(dict(sector=SEC, kind=kind, n=len(g), btjd=float(g.btjd.mean()), cycle=float(g.cycle.mean()), cube_oc=m, cube_err=e, lc_oc=lcm, lc_err=lce,
                        lc_product=(q['product'].iloc[0] if len(q) else ''), diff=m - lcm, diff_err=math.hypot(e, lce) if len(q) else np.nan,
                        t14_h=float(g.t14_h.iloc[0]), depth_ppt=float(g.depth_ppt.iloc[0])))
        d = tab[-1]
        say(f'  s{SEC} {kind}: {len(g)} events, cube {m:+.2f} +- {e:.2f} (trapezoid {d["depth_ppt"]:.0f} ppt {d["t14_h"]:.2f} h)'
            + (f'; {d["lc_product"]} {lcm:+.2f} +- {lce:.2f}; cube - lc {d["diff"]:+.2f} +- {d["diff_err"]:.2f}' if len(q) else '; no light-curve mean'))
have = {(d['sector'], d['kind']) for d in tab}
for SEC in sorted(set(sm.sector)):     # light-curve sector means with no cube timing, kept for fits
    for _, q in sm[sm.sector == SEC].iterrows():
        if (int(SEC), q.kind) in have: continue
        tab.append(dict(sector=int(SEC), kind=q.kind, n=0, btjd=float(q.btjd), cycle=float(round((q.btjd - t0)/P)), cube_oc=np.nan,
                        cube_err=np.nan, lc_oc=float(q.oc_min), lc_err=float(q.err_min), lc_product=q['product'], diff=np.nan,
                        diff_err=np.nan, t14_h=np.nan, depth_ppt=np.nan))
lcb = {(int(q.sector), q.kind): float(q.btjd) for _, q in sm.iterrows()}
for d in tab: d['lc_btjd'] = lcb.get((d['sector'], d['kind']), np.nan)
T = pd.DataFrame(tab)
for kind in ('pri', 'sec'):
    g = T[(T.kind == kind) & T['diff'].notna()]
    if len(g) < 2: continue
    w = 1/g.diff_err**2; m = float(np.sum(w*g['diff'])/w.sum()); c2 = float(np.sum(w*(g['diff'] - m)**2))
    say(f' {kind}: cube - lc weighted mean {m:+.2f} min, chi2 about it {c2:.1f} for {len(g) - 1} (a steady offset fits if near dof)')
T.to_csv(D + f'timing/{ROW.lower()}-cube-vs-lc.csv', index=False)
cb.assign(cycle=cb.cycle.astype(int), P=P, T0=t0, sec_phase=ph2).to_csv(D + f'timing/{ROW.lower()}-cube-events.csv', index=False)
_ev = pd.DataFrame(ev) if not isinstance(ev, pd.DataFrame) else ev.copy()
_ev.to_csv(D + f'timing/{ROW.lower()}-lc-events.csv', index=False)
open(D + f'timing/{ROW.lower()}-cube-vs-lc-output.txt', 'w').write('\n'.join(out) + '\n')
