"""Pulse-shape eccentricity scan for the clean heartbeats among the next twelve (heartbeat-candidates-next.csv):
the tidal shape is refitted at fixed e from 0.3 to 0.9 (Gaia omega, periastron within +-1.2 d, sin^2 i free).
chi2gain uses white errors, so only differences of several hundred mean much. Run from the repo root.
Writes heartbeats/heartbeat-eccentricity-scan-output.txt."""
import sys, numpy as np
sys.argv = ['x', 'heartbeat-candidates-next']
exec(open('reviews/duet-findings/heartbeats/heartbeat_candidates_tess.py').read().split('\nout = []\nfor _, c')[0])
for tic in ['406945944', '402220892', '5668089']:
    g = rows[rows.tic == tic].iloc[0]; P, e0, w = float(g.period), float(g.eccentricity), np.radians(float(g.arg_periastron)); Tp = 389.0 + float(g.t_periastron)
    W = windows(load_lcs(tic), P, Tp)
    print(tic, 'Gaia e', round(e0,3), 'e_err', g.get('eccentricity_error'))
    for e in [0.3, 0.4, 0.5, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9]:
        r = search(W, P, Tp, e, w, 0.4)
        print(f"  e {e:.2f}: z {r['z']:+.1f} chi2gain {r['z']**2:.0f} ptp {r['ptp']:+.2f} s2i {r['s2i']} dT {r['dT']:+.2f}", flush=True)
