"""TIC 1340608: forecasts through 2028 from each refined three-body solution of nbody.py (nbody-refined.json, those within
delta chi2 < 30 of the best, at most eight), and from a plain extrapolation of the measured trend.
For every primary conjunction from BTJD 4075 to 5115 (2029.0): model mid-time, impact parameter b (units of R1, as
measured: model b r1 / 0.0676), depth and T14 from eclipse_model.py with the fitted k; the secondary's depth at the same
b (L2 from secondary-fit.json). Printed: values at fixed dates, the date b crosses 1 - k (star 2 wholly on the disc:
flat-bottomed), the smallest b reached and when, and O - C against the sector 89-99 line.
Also lists every primary mid-time (UTC, linear ephemeris) from 2026-12-21 to 2027-06-01 for ground photometry.
Run from the repository root:  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic1340608/predict.py
Writes predict-output.txt (print) and predictions.csv beside this script."""
import os, sys, json, math
import numpy as np, pandas as pd
from astropy.time import Time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import eclipse_model as M, nbody as N
OUT = []


def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)


def utc(btjd):
    return Time(btjd + 2457000.0, format='jd', scale='tdb').utc.strftime('%Y-%m-%d %H:%M')


sh = json.load(open(os.path.join(HERE, 'events-shape.json'))); r1, k = sh['r1'], sh['k']
L2 = json.load(open(os.path.join(HERE, 'secondary-fit.json')))['e sin w = 0']['L2']
ev = pd.read_csv(os.path.join(HERE, 'events.csv')); pe = ev[(ev.kind == 'P') & (ev.sector >= 89)]
Plin, Tlin = np.polyfit(pe.cycle.values, pe.t_mid.values, 1)
cyc = np.arange(3, 136); tp = Tlin + cyc*Plin
dates = {'2027-01-01': 4405.5, '2027-04-01': 4495.5, '2027-07-01': 4586.5, '2028-01-01': 4770.5, '2028-07-01': 4952.5, '2029-01-01': 5136.5}


def describe(label, t, b):
    dep = np.array([M.depth(x, k)*1e3 for x in b]); T14 = np.array([M.t14_hours(x, r1, k) for x in b])
    sdep = np.array([(1 - M.flux(np.array([0.0]), 0.0, x, r1, k, L2=L2, secondary=True)[0])*1e3 for x in b])
    s = f'{label}\n     ' + '; '.join(f'{d}: b {np.interp(v, t, b):.2f}, {np.interp(v, t, dep):.0f} ppt, {np.interp(v, t, T14):.2f} h, sec {np.interp(v, t, sdep):.1f} ppt' for d, v in dates.items() if v < t.max())
    full = np.where(b < 1 - k)[0]; j = int(np.argmin(b))
    s += f'\n     star 2 wholly on the disc (b < {1 - k:.3f}) from ' + (utc(t[full[0]])[:10] if len(full) else 'after 2029.0') + f'; smallest b before 2029.0: {b[j]:.3f} on {utc(t[j])[:10]}' + (' (still falling)' if j == len(b) - 1 else ' (then rising again)')
    return s, dep, T14, sdep


rows = []
# plain extrapolations of the measured b
ep = pd.read_csv(os.path.join(HERE, 'epochs.csv')); ep = ep[ep.n_primaries > 0]
b89, b99, t89, t99 = float(ep.b.values[1]), float(ep.b.values[2]), float(ep.btjd.values[1]), float(ep.btjd.values[2])
rate = (b99 - b89)/(t99 - t89)
say('Plain extrapolation (no dynamics): b falling at the 2025.1-2026.1 rate of %.4f per yr' % (rate*365.25))
s, dep, T14, sdep = describe('  linear', tp, b99 + rate*(tp - t99)); say(s)
for c, t, b, d, T, sd in zip(cyc, tp, b99 + rate*(tp - t99), dep, T14, sdep): rows.append(dict(solution='linear', cycle=c, t_mid_btjd=round(t, 4), utc=utc(t), b=round(b, 4), depth_ppt=round(d, 1), T14_h=round(T, 2), secondary_depth_ppt=round(sd, 2), oc_min=0.0))
f = os.path.join(HERE, 'nbody-refined.json')
if os.path.exists(f):
    sols = json.load(open(f)); c0 = sols[0]['chi2']; sols = [s for s in sols if s['chi2'] < c0 + 30][:8]
    say(f'Three-body solutions (chi2 within 30 of the best, {len(sols)}):')
    for i, sol in enumerate(sols):
        x = sol['x']
        try: mt, mb = N.model(x, tp, np.array(['P']*len(tp)))
        except Exception: mt = None
        if mt is None or not np.all(np.isfinite(mt)): say(f'  solution {i + 1}: integration failed (orbit flips or unstable)'); continue
        b = mb/r1
        s, dep, T14, sdep = describe(f'  solution {i + 1}: P2 {x[5]:.1f} d, e2 {x[6]**2 + x[7]**2:.2f}, m3 {10**x[9]:.2f} Msun, mutual {N.mutual(x):.1f} deg, chi2 {sol["chi2"]:.1f}', mt, b); say(s)
        oc = (mt - tp)*1440
        say('     O - C against the s89-s99 line (min): ' + '; '.join(f'{d}: {np.interp(v, mt, oc):+.0f}' for d, v in dates.items() if v < mt.max()))
        for c, t, bb, d, T, sd, o in zip(cyc, mt, b, dep, T14, sdep, oc): rows.append(dict(solution=f'nbody-{i + 1}', cycle=c, t_mid_btjd=round(t, 4), utc=utc(t), b=round(bb, 4), depth_ppt=round(d, 1), T14_h=round(T, 2), secondary_depth_ppt=round(sd, 2), oc_min=round(o, 1)))
pd.DataFrame(rows).to_csv(os.path.join(HERE, 'predictions.csv'), index=False)
say(f'Primary mid-times 2026-12-21 to 2027-06-01, linear ephemeris BTJD {Tlin:.5f} + {Plin:.6f} E (UTC; the three-body solutions move these by the O - C above):')
say('  ' + '; '.join(utc(t) for t in tp if 4394.5 < t < 4557.5))
say(f'Secondaries: {0.4935*Plin*24:.2f} h after each primary (phase 0.4935).')
open(os.path.join(HERE, 'predict-output.txt'), 'w').write('\n'.join(OUT) + '\n')
