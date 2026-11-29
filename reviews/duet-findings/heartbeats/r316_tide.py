"""TIC 316880689: its Gaia SB2 orbit (P 20.9445 d, e 0.838, near-twin K1 57.7 / K2 54.6 km/s) brings the stars to
7.7 Rsun at periastron, which demands a tidal signal of 20-56 ppt (heartbeats/heartbeat_yield.py's model, host
tide only). Fit that predicted curve, with a quadratic baseline, to the sector-1 SAP flux the release keeps for it
(reviews/2026-11-05-next100/batch09/316880689/lead-local-series.json), at Gaia's periastron and at every trial
periastron time the saved sector-1 data cover.
Run from the repository root: python3 reviews/duet-findings/heartbeats/r316_tide.py
Needs numpy, pandas; run heartbeat_yield.py first. Writes r316-tide-output.txt here.
"""
import importlib.util, json, os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
out = open(os.path.join(HERE, 'r316-tide-output.txt'), 'w')
say = lambda *a: (print(*a), print(*a, file=out))
spec = importlib.util.spec_from_file_location('hb', os.path.join(HERE, 'heartbeat_yield.py')); hb = importlib.util.module_from_spec(spec); spec.loader.exec_module(hb)
g = pd.read_csv(hb.ROWS, dtype={'tic': str}).set_index('tic').loc['316880689']
if not os.path.exists(os.path.join(HERE, 'heartbeat-yield.csv')): hb.main()  # regenerated, not committed
c = pd.read_csv(os.path.join(HERE, 'heartbeat-yield.csv'), dtype={'tic': str}).set_index('tic').loc['316880689']
P, e, w, Tp, Pe, Tpe = g.period, g.eccentricity, np.radians(g.arg_periastron), g.t_periastron + 389, g.period_error, g.t_periastron_error
d = json.load(open('reviews/2026-11-05-next100/batch09/316880689/lead-local-series.json'))
t = np.concatenate([x['raw_time'] for x in d if x['sector'] == 1]); f = np.concatenate([x['raw_sap_flux'] for x in d if x['sector'] == 1]).astype(float)
t, ix = np.unique(t, return_index=True); f = f[ix]; ok = np.isfinite(f); t, f = t[ok], f[ok]/np.nanmedian(f[ok]) - 1
M1 = c.M1; M2 = M1*g.semi_amplitude_primary/g.semi_amplitude_secondary; R1 = c.R1
a = 215.032*((M1 + M2)*(P/365.25)**2)**(1/3); S = hb.ALPHA*(M2/M1)*(R1/a)**3/1.5
def nu(tt):
    M = 2*np.pi*tt/P; E = M.copy()
    for _ in range(60): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    return 2*np.arctan2(np.sqrt(1 + e)*np.sin(E/2), np.sqrt(1 - e)*np.cos(E/2))
def fit(tp, inc, half=2.0):
    sel = np.abs(t - tp) < half; tt, ff = t[sel], f[sel]; n_ = nu(tt - tp); rr = (1 - e*e)/(1 + e*np.cos(n_))
    tm = S*(1 - 3*np.sin(np.radians(inc))**2*np.sin(n_ + w)**2)/rr**3
    X = np.vstack([tm, np.ones_like(tt), tt - tp, (tt - tp)**2]).T
    co = np.linalg.lstsq(X, ff, rcond=None)[0]; r = ff - X@co; s = r.std()*np.sqrt(len(tt)/(len(tt) - 4))
    return co[0], np.sqrt(np.linalg.inv(X.T@X)[0, 0])*s, 1e3*np.ptp(tm), sel.sum()
n = round((1332.5 - Tp)/P); tp = Tp + n*P
say(f'M1 {M1:.2f}, M2 {M2:.2f}, R1 {R1:.2f}, a {a:.1f} Rsun, periastron separation {a*(1 - e):.1f} Rsun; '
    f'Gaia periastron in sector 1 at BTJD {tp:.2f} +- {np.hypot(Tpe, n*Pe):.2f}')
for inc in (20, 40, 60, 80, 90):
    k, sk, pp, npts = fit(tp, inc)
    say(f'  i {inc:2d}: predicted {pp:5.1f} ppt within 2 d; fitted/predicted {k:+.3f} +- {sk:.3f} ({npts} points)')
res = []
for tp2 in np.arange(t.min() + 0.3, t.max() - 0.3, 0.02):
    sel = np.abs(t - tp2) < 1.5
    if sel.sum() < 60 or np.abs(t[sel] - tp2).min() > 0.05: continue
    res.append(fit(tp2, 60, 1.5)[0])
say(f'periastron free over {len(res)} trial times covering BTJD {t.min():.1f}-{t.max():.1f} (i 60): fitted/predicted {min(res):+.3f} to {max(res):+.3f}')
