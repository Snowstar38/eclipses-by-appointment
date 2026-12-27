"""SPHEREx's light of the catalogue's rows: every image that caught a star in or beside an eclipse, and up to 450 others for its own spectrum.
Clocks, lengths and second-eclipse phases are those of infrared/neo-clock.csv and the reviews (second-eclipsers/search.py ephem).
Run from the repository root:  python3 reviews/duet-findings/spherex/survey.py targets | fetch [K N]     (about 1,000 images a second; light goes to ~/.cache/duet-spherex/light)"""
import os, sys, re, time, numpy as np, pandas as pd
D = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [D, D + '/../second-eclipsers']; import spherex as S
OUT = S.CACHE + 'light/'


def targets():
    import search as Z
    E = Z.ephem(); C = pd.read_csv('catalogue/systems-table.csv', low_memory=False).drop_duplicates('row_id').set_index('row_id'); N = pd.read_csv(D + '/../infrared/neo-clock.csv').set_index('row_id'); R = []
    for r, n in N.iterrows():
        c = C.loc[r]; m = re.findall(r'\d+', str(c.tic)); q = E.get(int(m[0])) if m else None; sp = q[3] if q else np.nan
        R.append((r, m[0] if m else '', c.gaia_dr3_source_id, c.ra_deg, c.dec_deg, c.gaia_g_mag, n.P, n['T0'], n.T_h, n.depth, sp, c.secondary_depth_ppt, c.gaia_eccentricity))
    d = pd.DataFrame(R, columns=['row_id', 'tic', 'gaia', 'ra', 'dec', 'G', 'P', 'T0', 'T_h', 'depth', 'sp', 'sec_ppt', 'ecc']); d.round(8).to_csv(S.CACHE + 'targets.csv', index=False); print(len(d), d.notna().sum().to_dict())


def pick(q, rng):
    e = S.exposures(q.ra, q.dec); x = ((e.t - q['T0']) / q.P) % 1; e['ph'] = x; T = q.T_h / 24 / q.P; sp = q.sp if q.sp == q.sp and .02 < q.sp < .98 else .5
    near = lambda c: np.abs((x - c + .5) % 1 - .5) < .8 * T + .003
    k = (near(0) | near(sp)).values; o = np.flatnonzero(~k)
    if len(o) > 450: o = np.sort(rng.choice(o, 450, replace=False))
    e = e.iloc[np.sort(np.r_[np.flatnonzero(k), o])].copy(); e.insert(0, 'row_id', q.name); e['ra'] = q.ra; e['dec'] = q.dec; return e


def fetch(k=0, n=1):
    d = pd.read_csv(S.CACHE + 'targets.csv').set_index('row_id'); os.makedirs(OUT, exist_ok=True); rng = np.random.default_rng(5); t = time.time(); B = [d.iloc[i:i + 60] for i in range(0, len(d), 60)]; tot = 0
    for det in range(1, 7): S.calib('swcs', det); S.calib('epsf', det)
    for i, b in list(enumerate(B))[k::n]:
        f = OUT + f'{i:03d}.parquet'
        if os.path.exists(f): continue
        e = S.measure(pd.concat([pick(q, rng) for _, q in b.iterrows()])); tot += len(e)
        e.drop(columns=['key', 'ra', 'dec', 'x', 'y', 'mjd']).assign(sess=e.key.str.split('/').str[2]).to_parquet(f); print(i, len(B), tot, round(time.time() - t), flush=True)


if __name__ == '__main__':
    targets() if sys.argv[1] == 'targets' else fetch(*map(int, sys.argv[2:4]))
