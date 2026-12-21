"""TIC 239208882: eclipse times 2026-12 to 2028-12 for every acceptable three-body solution (nbody-solutions.json),
where they diverge, and the best nights for ground photometry.
Acceptable = chi2 within DCHI of the best, not contradicted by Gaia's G visits (chi2_G < null + 15), and a mean inner
period over 2014-2020 within 0.02 d of Gaia's spectroscopic 17.1063 d (this removes the P2 = 708 d, e2 = 0.72 minimum,
whose inner period wanders by 0.2 d).
For each solution the model is integrated from BTJD 2550 to 5140 (rebound IAS15) and every primary and secondary
conjunction is written to predictions.csv (BJD_TDB - 2457000 and UTC of mid-eclipse at the barycentre; the heliocentric
correction for an Earth observer is under 8.3 min and is ignored against the hours of spread).
Also prints, per primary 2027-01..2028-06 in the observing season (Dec-May, Leo), the earliest and latest predicted time.
Run from the repository root:  python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic239208882/predict.py"""
import os, sys, json, math, warnings, numpy as np, pandas as pd
warnings.filterwarnings('ignore')
from astropy.time import Time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nbody as N
DCHI = float(sys.argv[1]) if len(sys.argv) > 1 else 12.0
SRC = 'nbody-solutions-gaia.json' if os.path.exists(os.path.join(HERE, 'nbody-solutions-gaia.json')) else 'nbody-solutions.json'   # Gaia-refined minima if present
S = json.load(open(os.path.join(HERE, SRC))); sols = S['solutions']
best = min(s['chi2'] for s in sols)
acc = [s for s in sols if s['chi2'] < best + DCHI and s['chi2_gaia'] is not None and s['chi2_gaia'] < S['gaia_null_chi2'] + 15
       and abs(s['P1_mean_gaia_era'] - 17.1063) < 0.02]      # the last cut: mean inner period 2014-2020 within 4 sigma of Gaia's spectroscopic period
out = []; rows = []; byc = {}
def say(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); out.append(s)
say(f'from {SRC}: {len(acc)} acceptable solutions of {len(sols)} (chi2 < {best:.1f} + {DCHI:g}; Gaia G chi2 < {S["gaia_null_chi2"]:.0f} + 15)')
T0, PR = 2555.79485, 17.1057
for i, s in enumerate(acc):
    cj = N.all_conj(s['p'], s['P2'], 4370.0, 5140.0)
    if not cj: continue
    Mt = 1.28 + s['m3']; Kout = 29.785*s['m3']*math.sin(math.radians(88.6))/Mt**(2/3)/(s['P2']/365.25)**(1/3)/math.sqrt(1 - s['e2']**2)
    say(f"  solution {i}: P2 {s['P2']:.1f} d, m3 {s['m3']:.3f} Msun, e2 {s['e2']:.2f}, w2 {s['w2']:.0f} deg, chi2 {s['chi2']:.1f}, Gaia chi2 {s['chi2_gaia']:.1f}; velocity semi-amplitude of the pair's centre of mass {Kout:.1f} km/s: {len(cj)} eclipses 2026.9-2028.9")
    for t, k, b in cj:
        n = round((t - T0 - (0 if k == 'P' else 0.3466*PR))/PR)
        rows.append(dict(solution=i, P2=round(s['P2'], 2), m3=round(s['m3'], 3), kind='primary' if k == 'P' else 'secondary', cycle=n, btjd=round(t, 4),
                         utc=Time(t + 2457000, format='jd', scale='tdb').utc.isot[:16], impact_au=round(b, 5)))
        byc.setdefault((k, n), []).append(t)
R = pd.DataFrame(rows); R.to_csv(os.path.join(HERE, 'predictions.csv'), index=False)
say('\nprimaries (75 ppt, 4.4 h) with the spread over the acceptable solutions; * = in the Dec-May observing season')
say('cycle  earliest UTC      latest UTC        spread_h  median BTJD   n   | O-C (h) of each solution against 2555.79485 + 17.1057 n')
for (k, n), ts in sorted(byc.items(), key=lambda x: min(x[1])):
    if k != 'P' or len(ts) < max(2, len(acc)//2): continue
    a, b = min(ts), max(ts); ua = Time(a + 2457000, format='jd', scale='tdb').utc; ub = Time(b + 2457000, format='jd', scale='tdb').utc
    season = '*' if ua.datetime.month in (12, 1, 2, 3, 4, 5) else ' '
    say(f'{n:5d}  {ua.isot[:16]}  {ub.isot[:16]}  {24*(b - a):7.1f}  {np.median(ts):.3f}  {len(ts)} {season} | ' + ' '.join(f'{24*(t - T0 - PR*n):+6.1f}' for t in ts))
sec = [(n, ts) for (k, n), ts in byc.items() if k == 'S' and len(ts) >= max(2, len(acc)//2)]
if sec:
    say('\nsecondary (6.3 ppt) minus primary of the same cycle, days (the e cos w lever), by solution at three dates:')
    for n0 in sorted(set(n for n, _ in sec))[::14]:
        d = R[R.cycle == n0].pivot_table(index='solution', columns='kind', values='btjd')
        if 'primary' in d and 'secondary' in d:
            say(f'  cycle {n0} ({Time(d.primary.median() + 2457000, format="jd").isot[:10]}): ' + ' '.join(f'{v:.3f}' for v in (d.secondary - d.primary).dropna()))
open(os.path.join(HERE, 'predictions-output.txt'), 'w').write('\n'.join(out) + '\n')
