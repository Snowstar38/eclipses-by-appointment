"""Eccentric light-travel orbits for the December 20 additions whose eclipse times follow a third body
(additions_dec20_etv_sweep.py, additions_dec20_secondaries.py), and what they say for 2027-2028.
Data: the sweep's sector means (additions-dec20-etv-sectors.csv: house per-eclipse times, errors inflated by each
sector's own scatter). Model (Irwin 1952): O-C = c0 + c1 t + K [ (1 - e^2)/(1 + e cos nu) sin(nu + w) + e sin w ], t in
years, nu the true anomaly on an outer orbit of period P3 and periastron time Tp. Grid: P3 1.5-40 yr (50 log steps),
e 0-0.8 (step 0.1), w 0-330 deg (30), Tp at 12 phases; c0, c1 and K solved linearly at each node. Reported: the best
node, the P3 range with chi2 within 4 of the best (profile over the other grid axes), the minimum K over that range,
and the O-C predicted for 2027.0, 2027.5 and 2028.0 against the house's ephemeris (line and light travel together),
as a range over all nodes within 4.
Run from the repository root:  python3 reviews/duet-findings/timing/additions_dec20_ltt.py > reviews/duet-findings/timing/additions-dec20-ltt-output.txt
Needs numpy, pandas."""
import os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = ['R3143', 'R3099', 'R2946', 'R3091', 'R3117', 'R3124', 'R3072', 'R3215', 'R2980', 'R3048']
P3S = np.exp(np.linspace(np.log(1.5), np.log(40.0), 50))
ES = np.arange(0.0, 0.81, 0.1); WS = np.radians(np.arange(0, 360, 30)); PHS = np.arange(12)/12
YEARS = (2027.0, 2027.5, 2028.0)


def yr(btjd): return 2014.94 + btjd/365.25


def shape(t, P3, e, w, tp):
    M = 2*np.pi*((t - tp)/P3 % 1.0); E = M.copy()
    for _ in range(50): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    nu = 2*np.arctan2(np.sqrt(1 + e)*np.sin(E/2), np.sqrt(1 - e)*np.cos(E/2))
    return (1 - e*e)/(1 + e*np.cos(nu))*np.sin(nu + w) + e*np.sin(w)


def fit_star(g):
    t = yr(g.btjd.values); y = g.oc_min.values; e = g.err_min.values; Wt = 1/e
    t0 = 2022.0; tt = t - t0
    tf = np.array(YEARS) - t0
    rows = []
    for P3 in P3S:
        for ee in ES:
            for w in (WS if ee > 0 else WS[:1]):
                for ph in PHS:
                    tp = ph*P3
                    s = shape(tt, P3, ee, w, tp)
                    X = np.c_[np.ones_like(tt), tt, s]
                    c, *_ = np.linalg.lstsq(X*Wt[:, None], y*Wt, rcond=None)
                    chi = float(np.sum(((y - X @ c)/e)**2))
                    sf = shape(tf, P3, ee, w, tp)
                    rows.append((P3, ee, w, ph, chi, abs(c[2]), *(c[0] + c[1]*tf + c[2]*sf)))
    r = np.array(rows)
    return r


def main():
    sec = pd.read_csv(os.path.join(HERE, 'additions-dec20-etv-sectors.csv'))
    print('Eccentric light-travel orbits for the December 20 timing triples (sector means; Irwin 1952)')
    print('O-C forecasts against the house ephemeris (P, T0 of the orbit-recheck file), minutes, as a range over all nodes within 4 of the best\n')
    for rid in ROWS:
        g = sec[sec.review_id == rid].sort_values('btjd')
        if len(g) < 6: print(f'{rid}: {len(g)} sector means, too few for 7 parameters\n'); continue
        r = fit_star(g); best = r[r[:, 4].argmin()]; ok = r[r[:, 4] <= best[4] + 4]
        span = yr(g.btjd.max()) - yr(g.btjd.min())
        print(f'{rid} (TIC {int(g.tic.iloc[0])}): {len(g)} sectors over {span:.1f} yr; best P3 {best[0]:.1f} yr, e {best[1]:.1f}, w {np.degrees(best[2]):.0f}, '
              f'K {best[5]:.1f} min, chi2 {best[4]:.1f} for {len(g) - 7}')
        print(f'   within 4: P3 {ok[:, 0].min():.1f}-{ok[:, 0].max():.1f} yr, e {ok[:, 1].min():.1f}-{ok[:, 1].max():.1f}, K {ok[:, 5].min():.1f}-{ok[:, 5].max():.1f} min')
        print('   predicted O-C at ' + ', '.join(f'{y:.1f}: {ok[:, 6 + k].min():+.1f} to {ok[:, 6 + k].max():+.1f}' for k, y in enumerate(YEARS)) + ' min\n')


if __name__ == '__main__':
    main()
