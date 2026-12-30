"""One more date for the slow pairs of the appointment book (reviews/2026-12-30-appointment-book/second-date-wanted.csv): the search of single_eclipses.py, asked of the 38 stars that have no period of their own in these folders.
SPHEREx (2025-26), NEOWISE (2013-24), ZTF (2018-23) and TESS's other sectors (2018-26) are asked at every period within 5 sigma of Gaia DR4's whether the star was down when the eclipses TESS timed should come round again.
wanted-stars.csv holds what goes in: T0 and dep, the best-timed eclipse; T2 and dep2, the other star's, where TESS timed it; T_h, the length.
Control: the same search with both eclipses moved to 24 other phases.  Then the eclipses each best period rests on, one by one, and those it should have seen and did not (uncounted.py's seen).
Steps: stars                          wanted-stars.csv: the eclipses of EV timed with a trapezoid in QLP's light (sectors to 98) and the full-frame cubes (99-111; 3 min)
       spherex | wise K N | ztf K N    their light, into ~/.cache/duet-spherex/wanted (2 min each)
       solve                          wanted.csv, wanted-output.txt (2 min)
       periods                        wanted-periods.csv, with TESS's own repeats timed, and the eclipses of 2027
       show                           wanted.png
Run from the repository root:  python3 reviews/duet-findings/spherex/wanted.py <step>   (after spherex.py index)"""
import os; os.environ['OMP_NUM_THREADS'] = '1'
import sys, glob, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
from concurrent.futures import ProcessPoolExecutor
D = os.path.dirname(os.path.abspath(__file__)); C = os.path.expanduser('~/.cache/duet-spherex/wanted/'); os.makedirs(C, exist_ok=True); sys.path[:0] = [D, D + '/../infrared', D + '/../ztf']; import depths as Q
A = sys.argv[1:]


# approximate middles: the eclipse the book lists, then the other star's (BTJD)
EV = dict(R3749=(2318.37,), R3750=(2408.48,), R3772=(1958.1, 1771.3), R3784=(4132.98, 3079.8), R3843=(3860.6,), R3846=(4384.8, 4369.84), R3847=(4130.44, 4103.92), R3848=(4075.92,), R3849=(4079.87, 2348.3), R3850=(2037.45,), R3851=(1562.31,), R3852=(3535.75, 1688.12), R3855=(1770.29, 2871.76), R3856=(2036.58,), R4735=(2112.38,), R4741=(2092.46, 1361.28),
          R4742=(3483.21, 2399.32), R4749=(3693.47, 3708.05), R4752=(1364.27, 1369.02), R4753=(3035.24, 2315.34), R4755=(1328.93, 4163.18), R4756=(3235.3, 1456.09), R4760=(3044.09, 3850.08), R4761=(1696.18, 2592.45), R5034=(2827.76, 3422.25), R5037=(3608.87, 1768.43), R5038=(1793.97,), R5039=(4104.14, 3056.63), R5040=(2506.27, 2518.42), R5041=(1363.73, 2105.27), R5042=(1936.44, 2690.75),
          R5044=(3277.5,), R5046=(3172.45, 1673.2), R5047=(3575.95, 2870.92), R5051=(1726.78, 3352.17), R5052=(1365.32, 3918.24), R5053=(2869.91, 1779.75), R5054=(1698.23, 2785.05))
OWN = 'R3842 R3845 R3858 R4737 R4738 R4739 R4743 R4744 R4745 R4748 R4754 R4757'.split()      # periods in host-table/gaia-only-refined.csv, k2/periods.csv, single-eclipses.csv


def light():
    """the 38 stars, and {tic: {sector: (time, light)}}"""
    sys.path[:0] = [D + '/../edge-on/unseen', D + '/../edge-on']; import common as K
    w = pd.read_csv(D + '/../../2026-12-30-appointment-book/second-date-wanted.csv').drop_duplicates('review_id').set_index('review_id'); w = w[~w.index.isin(OWN)]; q = w.reset_index()[['tic', 'ra_deg', 'dec_deg']].rename(columns=dict(ra_deg='ra', dec_deg='dec')); L = K.qlp(q, 'wanted.pkl'); t, s = K.looks(q.tic.values, q.ra.values, q.dec.values)
    J = [(int(x.tic), int(k), x.ra, x.dec) for x in q.itertuples() for k in s[t == x.tic] if k <= 111 and k not in L.get(x.tic, {})]
    for (i, k), v in K.cubes(J, 'wanted-cubes.pkl').items(): L.setdefault(i, {})[k] = v
    return w, L


def trapezoid(t, y, x, hrs):
    """middle, its error, depth and whole length (d) of the eclipse near x, on a straight baseline"""
    from scipy.optimize import least_squares
    h = hrs / 24; k = np.abs(t - x) < max(1.3 * h, .5); t, y = t[k], y[k] / np.median(y[k]); f = lambda p: p[3] + p[4] * (t - x) - p[1] * np.clip((p[2] / 2 - np.abs(t - p[0])) / (p[2] * p[5]), 0, 1); B = None
    for a in (.7, 1., 1.4):
        for g in (.15, .35):
            r = least_squares(lambda p: (f(p) - y) / .003, [x, np.ptp(y) * .8, a * h, 1, 0, g], loss='soft_l1', bounds=([x - .4, 0, .3 * h, .5, -1, .02], [x + .4, 1, 2.5 * h, 1.5, 1, .5]))
            if B is None or r.cost < B.cost: B = r
    s = 1.4826 * np.median(np.abs(f(B.x) - y)); e = np.sqrt(np.linalg.pinv(B.jac.T @ B.jac)[0, 0]) * s / .003; return B.x[0], e, B.x[1], B.x[2], ((np.abs(t - B.x[0]) < B.x[2] / 2).sum())


def stars():
    w, L = light(); h = pd.read_csv(D + '/../host-table/gaia-only-periods.csv').set_index('row_id'); s = pd.read_csv(D + '/../edge-on/second-looks-rows.csv').set_index('row_id'); n = pd.read_csv(D + '/../long-orbits/dr4-nss-rows.csv').set_index('rid'); O = []
    for r, q in w.iterrows():
        g = (h.gaia[r], h.gaia_err[r]) if r in h.index else (s.gaia_period[r], s.gaia_period_error[r]) if r in s.index else (n.period[r], n.period_error[r]); o = dict(row_id=r, tic=q.tic, ra_deg=q.ra_deg, dec_deg=q.dec_deg, g_mag=q.gaia_g_mag, gaia=g[0], gaia_err=g[1])
        for j, x in enumerate(EV[r]):
            b = None
            for k, (t, y) in L.get(q.tic, {}).items():
                m = np.isfinite(y) & np.isfinite(t)
                if (np.abs(t[m] - x) < .2).any(): b = (k, *trapezoid(t[m], y[m], x, q.duration_h if j == 0 else max(q.duration_h, 8)))
            if b: a = '2' if j else '0'; o.update({'T' + a: b[1], 'e' + a: b[2], 'dep' + ('2' if j else ''): b[3], 'h' + a: 24 * b[4], 'sector' + a: b[0]})
        O.append(o)
    d = pd.DataFrame(O); d['T_h'] = d.h0; d.round(6).to_csv(D + '/wanted-stars.csv', index=False, lineterminator='\n'); pd.set_option('display.width', 250); print(d.drop(columns=['ra_deg', 'dec_deg', 'T_h']).round(4).to_string(index=False))


def table(): return pd.read_csv(D + '/wanted-stars.csv').set_index('row_id')


def spherex():
    """the stars' own images, and 90 quiet rows to set the detectors' patterns with"""
    import spherex as S; T = table(); c = pd.read_csv('catalogue/systems-table.csv', low_memory=False).drop_duplicates('row_id').set_index('row_id')
    c = c[(c.gaia_g_mag > 10.3) & (c.gaia_g_mag < 13.2) & (pd.to_numeric(c.primary_depth_ppt, errors='coerce') < 60) & (pd.to_numeric(c.eclipse_period_d, errors='coerce') > 5)].sample(90, random_state=3); E = []
    for r, q in list(T.iterrows()) + list(c.iterrows()): e = S.exposures(q.ra_deg, q.dec_deg); e = e.sample(min(len(e), 1500 if r in T.index else 700), random_state=1); e.insert(0, 'row_id', r); e['ra'] = q.ra_deg; e['dec'] = q.dec_deg; E.append(e)
    e = S.measure(pd.concat(E)); e.drop(columns=['key', 'ra', 'dec', 'x', 'y', 'mjd']).to_parquet(C + 'spx.parquet')


def ratio():
    f = C + 'ratio.parquet'
    if os.path.exists(f): return pd.read_parquet(f)
    d = pd.read_parquet(C + 'spx.parquet'); d['out'] = True; d = d[d.a2.notna() & (d.worst < .5) & (d.cx.abs() < .8) & (d.cy.abs() < .8)].reset_index(drop=True); d['corr'] = 1.; z = Q.ratios(d)
    for _ in range(2): c, m, q = Q.patterns(d.assign(corr=1.), z.assign(r=z.r + np.log(d['corr']))); d['corr'] = c.values; z = Q.ratios(d)
    d = pd.concat([d, z], axis=1); d.to_parquet(f); return d


def survey(r):
    """(name, time, share missing, error) of every survey's light"""
    B = []; z = R[R.row_id == r]; s = np.maximum(z.sc.values, .012) * np.sqrt(1 + 1 / z.neff.clip(1).values); k = (z.neff.values > 2) & (z.sc.values < .1); B.append(('spherex', z.t.values[k], 1 - np.exp(z.r.values[k]), s[k])); w = W[W.row_id == r]
    if len(w):
        y, v = 0, 0
        for b in ('w1', 'w2'): m = w[b + 'mpro'] - w[b + 'mpro'].median(); u = (1 / np.hypot(w[b + 'sigmpro'], .01) ** 2).where(m.notna(), 0).fillna(0); y = y + (m * u).fillna(0); v = v + u
        y = 1 - 10 ** (-.4 * (y / v)); y = (y - y.median()).values; s = np.maximum((1 / np.sqrt(v)).values, 1.4826 * np.nanmedian(np.abs(y))); k = np.isfinite(y) & np.isfinite(s); B.append(('neowise', w.btjd.values[k], y[k], s[k]))
    if os.path.exists(C + f'ztf-{r}.csv'):
        for _, q in pd.read_csv(C + f'ztf-{r}.csv').groupby('src'):
            if len(q) > 24: y = 1 - 10 ** (-.4 * (q.mag - q.mag.median())); B.append(('ztf', q.btjd.values, y.values, np.full(len(q), max(1.4826 * np.median(np.abs(y)), .006))))
    q = d.loc[r]; sys.path[:0] = [D + '/../edge-on/unseen']; import common as K; dd = max(q.dep, q.dep2 if q.dep2 == q.dep2 else 0)
    for k, (t, y) in L.get(q.tic, {}).items():         # TESS's other sectors, its own two eclipses left out
        t, f = K.clean(t, y, q.T_h); m = np.isfinite(f)
        for e, h in ((q['T0'], q.h0), (q['T2'], q.h2)):
            if e == e: m &= np.abs(t - e) > .7 * h / 24
        t, f = t[m], f[m]
        if len(t) < 100: continue
        g = np.r_[False, np.diff(t) > .3] | np.r_[np.diff(t) > .3, False]; g[[0, -1]] = True; m = np.abs(t[:, None] - t[g][None]).min(1) > .15; t, f = t[m], f[m]; b = np.floor(t / (q.T_h / 24 / 6)).astype(int); u, i, n = np.unique(b, return_inverse=True, return_counts=True); m = n > 1      # bins of a sixth of the eclipse
        t, f = (np.bincount(i, t) / n)[m], (np.bincount(i, f) / n)[m]; B.append(('tess', t, 1 - f, np.full(len(t), max(1.4826 * np.median(np.abs(f - np.median(f))), .25 * min(q.dep, q.dep2 if q.dep2 == q.dep2 else 1), .002))))
    return [b for b in B if len(b[1])]


def solve(r):
    import single as X; q = d.loc[r]; B = survey(r)
    if not B: return dict(row_id=r)
    Th = q.T_h / 24; span = max(np.abs(t - q['T0']).max() for _, t, _, _ in B); step = Th / 10 / (span / q.gaia); P = np.arange(q.gaia - 5 * q.gaia_err, q.gaia + 5 * q.gaia_err, step); P = P if len(P) < 12000 else np.linspace(P[0], P[-1], 12000)
    v, i, a, c, G, s = X.search(B, P, q['T0'], Th, q.dep, [(a, c) for a in (.7, .85, 1, 1.2) for c in (.9, 1., 1.1)], q['T2'], q.dep2); w = 2 * Th / (span / q.gaia); near = np.abs(P - P[i]) < 1.5 * w; good = P[(np.abs(P - P[i]) < w) & (s > v - 4)]; two = s[~near].max() if (~near).any() else np.nan
    F = []; ok = 0
    for f in np.linspace(.08, .92, 24):      # false epochs: how high they reach, and how many pass the rule for a repeat
        u, j, a1, c1, _, s1 = X.search(B, P, q['T0'] + f * q.gaia, Th, q.dep, [(a, c)], q['T2'] + f * q.gaia, q.dep2); nr = np.abs(P - P[j]) < 1.5 * w; h1, m1 = X.seen(B, P[j], q['T0'] + f * q.gaia, Th, q.dep, q['T2'] + f * q.gaia, q.dep2, a1, c1); F.append(u); ok += len(h1) >= 2 and len(h1) > 3 * len(m1) and u - max(s1[~nr].max(), 0) > 40
    F.sort(); h, m = X.seen(B, P[i], q['T0'], Th, q.dep, q['T2'], q.dep2, a, c); nights = sum(len(np.unique(np.round(t[(np.minimum(np.abs(((t - q['T0']) / P[i] + .5) % 1 - .5), np.abs(((t - q['T2']) / P[i] + .5) % 1 - .5) if q['T2'] == q['T2'] else 9) * P[i] < .4 * Th * c) & (y > .4 * min(q.dep, q.dep2 if q.dep2 == q.dep2 else 1))]))) for _, t, y, _ in B)
    return dict(row_id=r, gaia=q.gaia, gaia_err=q.gaia_err, P=P[i], P_err=max(np.ptp(good) / 2, step / 2), sigma=(P[i] - q.gaia) / q.gaia_err, gain=v, second=two, control=F[-1], false_passes=ok, nights=nights, others=len(h), absent=len(m), seen=' '.join(('b' if j else '') + str(n) for j, n in sorted(h)), missing=' '.join(('b' if j else '') + str(n) for j, n in sorted(m)), **{n: G[n][i] for n in G}, repeats=len(h) >= 2 and len(h) > 3 * len(m) and v - max(two, 0) > 40)


# TESS's own repeats, timed with trapezoid(): eclipse near x, of the first (0) or the other (2) kind
AGAIN = dict(R3749=(1600.68, 0), R3772=(2905.11, 2), R3846=(2999.98, 0), R3784=(1599.97, 0), R5044=(2516.7, 0))
KNOWN = dict(R3842=(103.898368, .0028, 'SPHEREx NEOWISE ZTF'), R3845=(111.298304, .001, 'SPHEREx NEOWISE ZTF'), R3858=(213.599028, .0012, 'NEOWISE'), R4737=(105.659872, .00065, 'ZTF'), R4738=(105.682954, .0005, 'SPHEREx NEOWISE'), R4739=(109.261655, .0013, 'TESS'), R4743=(115.995518, .0068, 'TESS'), R4744=(117.98406, .00009, 'NEOWISE TESS'), R4745=(118.774915, .00092, 'SPHEREx NEOWISE'), R4748=(135.3447, .0001, 'K2'), R4754=(256.533538, .00024, 'TESS'), R4757=(329.406876, .0034, 'SPHEREx ZTF'))


def periods():
    """wanted-periods.csv: every star of the list that now has a period of its own, and when it eclipses in 2027"""
    from astropy.time import Time; w, L = light(); T = table(); Z = pd.read_csv(D + '/wanted.csv').set_index('row_id'); b = pd.read_csv(D + '/../../2026-12-30-appointment-book/second-date-wanted.csv').drop_duplicates('review_id').set_index('review_id'); O = []
    for r, q in b.iterrows():
        if r in KNOWN: P, e, src = KNOWN[r]; t0, et, st, n = q.last_seen_btjd, .002, 'solid', ''
        elif r in AGAIN or Z.repeats[r]:
            z = T.loc[r]; t0, et = z['T0'], z.e0; P, e, n = Z.P[r], Z.P_err[r], Z.seen[r]; src = ' '.join(k for k, v in (('ZTF', 'ztf'), ('NEOWISE', 'neowise'), ('SPHEREx', 'spherex'), ('TESS', 'tess')) if Z[v][r] > 9); st = 'tentative' if r == 'R5044' else 'solid'
            if r in AGAIN:
                x, j = AGAIN[r]; c = [f for t, y in L[q.tic].values() for m in [np.isfinite(y) & np.isfinite(t)] if (np.abs(t[m] - x) < .2).any() for f in [trapezoid(t[m], y[m], x, z['h%d' % j])]][0]; k = round((z['T%d' % j] - c[0]) / Z.P[r]); P = (z['T%d' % j] - c[0]) / k; e = np.hypot(np.hypot(c[1], z['e%d' % j]), .001) / abs(k)
        else: continue
        if r == 'R5051': P, e, src = 240.63877, .0029, src + ' ASAS-SN'      # reviews/2026-12-30-second-dates; this light alone is flat from 240.63 to 240.72
        k = np.arange(np.ceil((4406.5 - t0) / P), np.ceil((4771.5 - t0) / P)); m = t0 + k * P
        O.append(dict(row_id=r, tic=q.tic, g_mag=round(q.gaia_g_mag, 2), period_d=round(P, 6), period_err_d=round(e, 6), gaia_dr4_period_d=q.dr4_period_days, t0_btjd=round(t0, 5), other_cycles=n, seen_by=src, status=st, new=r not in KNOWN, first_2027_utc=Time(m[0] + 2457000 - 69.2 / 86400, format='jd').strftime('%Y-%m-%d %H:%M') if len(m) else '', first_2027_err_h=round(24 * np.hypot(et, k[0] * e), 1) if len(m) else '', all_2027_btjd=' '.join(f'{v:.2f}' for v in m)))
    d = pd.DataFrame(O); d.to_csv(D + '/wanted-periods.csv', index=False, lineterminator='\n'); pd.set_option('display.width', 260); print(d.drop(columns=['all_2027_btjd']).to_string(index=False))


def show(out, rows='R3846 R3784 R5037 R5038 R5047 R5051 R5040 R5034'.split()):
    """each star's eclipses on its own period, in the light that TESS's timed eclipse did not see"""
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; Z = pd.read_csv(D + '/wanted-periods.csv').set_index('row_id'); K = dict(tess=('#1b9e77', 'o', 'TESS, another visit'), ztf=('#2a78d6', 'o', 'ZTF'), neowise=('#eda100', 's', 'NEOWISE'), spherex=('#4a3aa7', '^', 'SPHEREx')); fig, ax = plt.subplots(2, 4, figsize=(13, 5.6), facecolor='#fcfcfb'); G = {}
    for a, r in zip(ax.flat, rows):
        q = d.loc[r]; P = Z.period_d[r]; j = r == 'R5051'; e, dp, h = (q['T2'], q.dep2, q.h2) if j else (q['T0'], q.dep, q.h0); g = np.linspace(-1.7 * h, 1.7 * h, 300); a.plot(g, 100 - 100 * dp * np.clip((.5 - np.abs(g) / h) / .3, 0, 1), color='#898781', lw=1.3)
        for nm, t, y, s in survey(r):
            x = (((t - e) / P + .5) % 1 - .5) * P * 24; k = (np.abs(x) < 1.7 * h) & (s < .5 * dp); G[K[nm][2]] = a.plot(x[k], 100 - 100 * y[k], K[nm][1], color=K[nm][0], ms=4.5, mec='#fcfcfb', mew=.4)[0] if k.any() else G.get(K[nm][2])
        a.set_ylim(100 - 145 * dp, 100 + 40 * dp); a.set_title(f'{r}, {P:.2f} d', loc='left', fontsize=10.5); a.set_facecolor('#fcfcfb'); a.grid(axis='y', color='#e4e3df', lw=.7); a.set_axisbelow(True); [a.spines[w].set_visible(False) for w in ('top', 'right', 'left')]; a.tick_params(length=0, labelsize=9)
    for a in ax[:, 0]: a.set_ylabel('light (%)')
    for a in ax[1]: a.set_xlabel('hours from mid-eclipse', fontsize=9)
    G = {k: v for k, v in G.items() if v is not None}; fig.legend(G.values(), G.keys(), loc='upper center', ncol=4, frameon=False); fig.tight_layout(rect=(0, 0, 1, .94)); fig.savefig(out, dpi=100)


if __name__ == '__main__':
    if A[0] == 'stars': stars()
    elif A[0] == 'periods': periods()
    elif A[0] == 'spherex': spherex()
    elif A[0] == 'wise': import neowise; T = table(); neowise.fetch(list(T.index)[int(A[1])::int(A[2])], 12, T).to_csv(C + f'wise-{A[1]}.csv', index=False)
    elif A[0] == 'ztf':
        import ztf_lc; ztf_lc.partitions(); T = table()
        for r in list(T.index)[int(A[1])::int(A[2])]:
            if T.dec_deg[r] > -29:
                q = ztf_lc.lightcurves(T.ra_deg[r], T.dec_deg[r])
                if q: pd.concat([pd.DataFrame(dict(btjd=np.array(z['t']) + 69.2 / 86400, mag=np.array(z['mag']), src=i)) for i, z in enumerate(q)]).to_csv(C + f'ztf-{r}.csv', index=False)
    elif A[0] in ('solve', 'show'):
        d = table(); L = light()[1]; R = ratio(); R = R[R.row_id.isin(d.index)]; W = pd.concat([pd.read_csv(f) for f in glob.glob(C + 'wise-*.csv')]).drop_duplicates()
        if A[0] == 'show': show(D + '/wanted.png'); sys.exit()
        with ProcessPoolExecutor(4) as ex: z = pd.DataFrame(list(ex.map(solve, d.index)))
        z = z.sort_values(['repeats', 'gain'], ascending=False); z.round(6).to_csv(D + '/wanted.csv', index=False, lineterminator='\n'); pd.set_option('display.width', 250); s = f'{len(z)} stars; {int(z.repeats.sum())} repeat by the rule (two other eclipses or more, three times as many as absences, 40 in chi2 over any other period); false epochs that pass it: {int(z.false_passes.sum())} of {24 * len(z)}\n' + z.round(4).to_string(index=False); print(s); open(D + '/wanted-output.txt', 'w').write(s + '\n')
