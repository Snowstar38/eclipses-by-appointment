"""R1996's 2026 eclipses (TESS sector 105, camera 1, from the full-frame cube) against the forecast of Gaia DR4's outer
orbit fitted to sectors 13-94 only (r1996_dr4.py's model: line + secondaries' offset + DR4's light-travel curve at
k = 1, and at the fitted k), an out-of-sample test of the light travel.
Ephemeris and sector means for 13-94 from timing/ruwe_all_sectors.run (as dr4_outer_ltt.py); sector 105 from
timing/cube_retime.cube_lc (3x3 aperture at the cube WCS position, frame times moved to the star) with its own
trapezoid per eclipse type (triple_events.events), each event timed on the same line.
Run from the repository root:  python3 reviews/duet-findings/triples/r1996_s105.py   (network: stpubdata)"""
import os, sys, math
import numpy as np, pandas as pd
D = 'reviews/duet-findings/'
sys.path.insert(0, D + 'timing'); sys.path.insert(0, D + 'triples')
import ruwe_all_sectors as R
argv, sys.argv = sys.argv, [sys.argv[0]]
import cube_retime as CR
import triple_events as TE
from additions_dec20_secondaries import windows
sys.argv = argv
import r1996_dr4 as M   # prints r1996_dr4's own output first
out = []
say = lambda s: (print(s, flush=True), out.append(s))
ev, eph = R.run('R1996', 143345010, 2.66955856)
P, t0, ph2, Dbox = eph['P'], eph['t0'], eph['sec_phase'], eph['D']
say(f'\nR1996 ephemeris (sectors 13-94 primaries): P {P:.7f} T0 {t0:.5f} secondary phase {ph2:.4f}, box {Dbox*24:.2f} h')
r = M.r
T14 = Dbox
# sector 105 camera 1 CCD 4: the cube's own WCS is empty (CRVAL NaN), so the star's pixel comes from tess-point
# (in sector 94 tess-point sits 0.2 px from the cube WCS in column and 1.1 px in row) and the frame-time reference
# point is the CCD's central pixel (1024, 1024) from tess-point's reverse transform
from tess_stars2px import tess_stars2px_function_entry as s2p, tess_stars2px_reverse_function_entry as p2s
o = s2p(143345010, 293.770005, -43.05257, trySector=105)
loc = [(int(o[4][0]), int(o[5][0]), float(o[6][0]), float(o[7][0]))]
rc = p2s(105, loc[0][0], loc[0][1], 1024.0, 1024.0)
_meta = CR.FW.cube_meta
def meta(s_, cam, ccd):
    m = _meta(s_, cam, ccd)
    if s_ == 105 and m and not np.isfinite(m['wcs'].get('CRVAL1', np.nan)):
        m = dict(m); m['wcs'] = dict(m['wcs'], CRVAL1=rc[0], CRVAL2=rc[1])
    return m
_loc = CR.FW.locate
CR.FW.cube_meta = meta; CR.FW.locate = lambda s_, ra, dec: loc if s_ == 105 else _loc(s_, ra, dec)
say(f'sector 105 position from tess-point: camera {loc[0][0]} CCD {loc[0][1]} column {loc[0][2]:.1f} row {loc[0][3]:.1f}; '
    f'frame-time reference RA {rc[0]:.2f} Dec {rc[1]:.2f}')
sm0 = R.sector_means(ev)
rows = []
for SEC in (94, 105):
  lc = CR.cube_lc(SEC, 293.770005, -43.05257)
  t, y = lc[0], lc[1]; s = np.full(len(t), SEC)
  say(f'sector {SEC} cube: {len(t)} frames, BTJD {t.min():.2f}-{t.max():.2f}' + (' (control: QLP times this sector too)' if SEC == 94 else ''))
  for kind, ph in (('pri', 0.0), ('sec', ph2)):
    ws = windows(t, y, s, P, t0, T14, ph)
    shp, evs = TE.events(ws, T14, P, t0, kind, ph)
    say(f'  {kind}: {len(evs)} events, trapezoid depth {shp[1]*1e3:.0f} ppt width {shp[2]*24:.2f} h')
    for e in evs:
        oc = (e['btjd'] - (t0 + (e['cycle'] + ph)*P))*1440
        if e['err_min'] > 10: continue
        rows.append(dict(sector=SEC, kind=kind, cycle=e['cycle'], btjd=e['btjd'], oc_min=oc, err_min=e['err_min']))
        say(f"    n{e['cycle']} {e['btjd']:.5f} O-C {oc:+.2f} +- {e['err_min']:.2f} min")
evc = pd.DataFrame(rows); ev5 = evc[evc.sector == 105]
OFF = {}
for kind in ('pri', 'sec'):
    g = evc[(evc.sector == 94) & (evc.kind == kind)]; w = 1/g.err_min**2
    q = sm0[(sm0.sector == 94) & (sm0.kind == kind)]
    OFF[kind] = (float(np.sum(w*g.oc_min)/w.sum()) - float(q.oc_min.iloc[0]),
                 math.hypot(float(1/np.sqrt(w.sum())), float(q.err_min.iloc[0])))
    say(f'  control, sector 94 {kind}: cube {float(np.sum(w*g.oc_min)/w.sum()):+.2f} +- {float(1/np.sqrt(w.sum())):.2f} min, '
        f'{q["product"].iloc[0]} {float(q.oc_min.iloc[0]):+.2f} +- {float(q.err_min.iloc[0]):.2f} min')
# the 13-94 model on the same line: refit on ruwe sector means in this script's ephemeris
sm = R.sector_means(ev); sm = sm[~((sm['product'] == 'qlp') & sm.sector.isin([80, 85]))]
tt = sm.btjd.values; yy = sm.oc_min.values; ss = np.hypot(sm.err_min.values, 0.5); nn = np.round((tt - t0)/P)
sec = (sm.kind.values == 'sec').astype(float); one = np.ones_like(tt)
X = np.column_stack([one, nn, sec])
def fitk(k):
    yk = yy - k*M.delay(tt)
    c, *_ = np.linalg.lstsq(X/ss[:, None], yk/ss, rcond=None); return c
for lab, k in (('k = 1', 1.0), (f'k = {M.ck[-1]:.2f} (fitted)', M.ck[-1]), ('no light travel (line)', 0.0)):
    c = fitk(k); res = []
    for kind in ('pri', 'sec'):
        g = ev5[ev5.kind == kind]
        if g.empty: continue
        w = 1/g.err_min**2; m = float(np.sum(w*g.oc_min)/w.sum()); e = float(1/np.sqrt(w.sum()))
        sc = math.sqrt(max(1.0, float(np.sum(w*(g.oc_min - m)**2))/max(len(g) - 1, 1))); e *= sc
        nm = float(np.mean(g.cycle)); tm = float(np.mean(g.btjd))
        pred = c[0] + c[1]*nm + (c[2] if kind == 'sec' else 0) + k*float(M.delay([tm])[0])
        o, oe = OFF[kind]; d = m - o - pred; de = math.hypot(e, oe)
        res.append(f'{kind} observed {m:+.2f} +- {e:.2f} (cube), {m - o:+.2f} +- {de:.2f} on the light curves\' scale (sector-94 cube minus '
                   f'light-curve offset {o:+.2f}), predicted {pred:+.2f}, O-P {d:+.2f} min ({d/math.hypot(de, 0.5):+.1f} sigma with a 0.5-min floor)')
    say(f'  forecast from sectors 13-94 at {lab}: ' + '; '.join(res))
open(D + 'triples/r1996-s105-output.txt', 'w').write('\n'.join(out) + '\n')
