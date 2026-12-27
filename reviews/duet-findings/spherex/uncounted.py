"""The search of single_eclipses.py for the stars the reviews leave out of the count because TESS saw them eclipse once (excluded.csv "plausible, not counted"; the 24 host-table/single_eclipse_pairs.py found repeating in TESS are left aside).
Steps: stars                   their Gaia DR3 rows (uncounted-stars.csv); those of uncounted_dips.py's list go in as well
       spherex | wise K N | ztf K N    their light, into ~/.cache/duet-spherex (FROM=n leaves out the first n stars)
       solve                   uncounted.csv, one line a star
       show                    uncounted.png, twelve of the stars that repeat, folded
       judge                   the eclipses each best period rests on, one by one: uncounted-judged.csv, and how often false epochs do as well
Run from the repository root:  python3 reviews/duet-findings/spherex/uncounted.py <step>"""
import os; os.environ['OMP_NUM_THREADS'] = '1'
import sys, glob, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
D = os.path.dirname(os.path.abspath(__file__)); A = sys.argv[1:]; C = os.path.expanduser('~/.cache/duet-spherex/'); O = C + 'others/'; FROM = int(os.environ.get('FROM', 0)); os.makedirs(O, exist_ok=True); F = D + '/uncounted-stars.csv'
sys.path[:0] = [D, D + '/../infrared', D + '/../ztf', D + '/../long-orbits']


def stars():
    import gaia_rows as GR; H = D + '/../host-table/'; d = pd.read_csv(H + 'single-eclipse-periods.csv'); v = pd.read_csv(H + 'single-eclipse-refined.csv').set_index('tic').verdict; d = d[~d.tic.map(v).fillna('').str.startswith('repeats')]
    x = pd.concat([pd.read_csv(f'reviews/{b}/excluded.csv') for b in ('2026-12-25-edge-on-appointments', '2026-12-23-long-appointments')]).drop_duplicates('tic').set_index('tic'); d = d.join(x[['gaia_dr4', 'depth_ppt', 'duration_h']], on='tic')
    m = pd.read_csv(D + '/uncounted-more.csv'); m['depths'] = [f'reference {t:.2f} {p:.0f}' for t, p in zip(m.epoch, m.depth_ppt)]; d = pd.concat([d, m[['row_id', 'tic', 'gaia_dr4', 'gaia', 'gaia_err', 'depths', 'depth_ppt', 'duration_h']]])
    GR.COL = ['source_id', 'ra', 'dec', 'pmra', 'pmdec', 'parallax', 'ruwe', 'phot_g_mean_mag', 'phot_bp_mean_mag', 'phot_rp_mean_mag', 'teff_gspphot']; g = GR.fetch(list(d.gaia_dr4.astype('int64')), 24).set_index('source_id'); d.join(g, on='gaia_dr4')[['row_id', 'tic', 'gaia_dr4', 'gaia', 'gaia_err', 'depths', 'depth_ppt', 'duration_h', *GR.COL[1:]]].to_csv(F, index=False)


def table():
    d = pd.read_csv(F).set_index('row_id'); d = d[d.ra.notna()]; k = 10 / 3.6e6; d['ra_deg'] = d.ra + d.pmra.fillna(0) * k / np.cos(np.radians(d.dec)); d['dec_deg'] = d.dec + d.pmdec.fillna(0) * k
    r = d.depths.str.extract(r'reference (\d+\.\d+) (-?\d+)').astype(float); o = d.depths.str.extract(r'other (\d+\.\d+) (-?\d+)').astype(float); d['T0'], d['dep'] = r[0], r[1] / 1e3; d['T2'], d['dep2'] = o[0].where(o[1] >= 20), o[1].where(o[1] >= 20) / 1e3; d['T_h'] = d.duration_h; d['depth'] = d.dep; return d


def spherex(k=0, n=1):
    import spherex as S; d = table().iloc[FROM:].iloc[int(k)::int(n)]; E = []
    for r, q in d.iterrows(): e = S.exposures(q.ra_deg, q.dec_deg); e = e.sample(min(len(e), 1500), random_state=1); e.insert(0, 'row_id', r); e['ra'] = q.ra_deg; e['dec'] = q.dec_deg; E.append(e)
    e = pd.concat(E); print(len(e), 'images', flush=True); e = S.measure(e); e.drop(columns=['key', 'ra', 'dec', 'x', 'y', 'mjd']).to_parquet(C + f'uncounted-{FROM}-{k}-{n}.parquet')



def seen(A, P, T0, Th, dep, T2, dep2, a, c):
    """other eclipses than TESS's own at this period: those found (half the depth foretold or more, 3.5 sigma) and those missing (under 0.35 of it where 5 sigma was due)"""
    hit, miss = set(), set()
    for _, t, y, s in A:
        for j, (e0, dp) in enumerate(((T0, dep), (T2, dep2))):
            if e0 != e0: continue
            n = np.round((t - e0) / P); x = np.abs(t - e0 - n * P) / (Th * c); k = x < .5
            for v in np.unique(n[k]):
                m = k & (n == v)
                if v == 0: continue
                w = 1 / s[m] ** 2; g = np.sum(w * dp * a * np.clip((.5 - x[m]) / .35, 0, 1)) / w.sum(); o = np.sum(w * y[m]) / w.sum(); e = w.sum() ** -.5
                if g < .02 or g < 3 * e: continue
                if o > .5 * g and o > 3.5 * e: hit.add((j, int(v)))
                elif o < .35 * g and g > 5 * e: miss.add((j, int(v)))
    return hit, miss - hit


def judge(r):
    import single_eclipses as X
    q = X.d.loc[r]; A = [a for a in X.survey(r) if len(a[1])]; b = Z.loc[r]; Th = q.T_h / 24; h, m = seen(A, b.P, q['T0'], Th, q.dep, q.T2, q.dep2, b.depth_x, b.length_x); n = 0; bad = 0
    B = []
    for nm, t, y, s in A:    # the control's light leaves out the star's own eclipses
        k = np.ones(len(t), bool)
        for e0 in (q['T0'], q.T2):
            if e0 == e0: k &= np.abs(((t - e0) / b.P + .5) % 1 - .5) * b.P > .7 * Th
        if k.any(): B.append((nm, t[k], y[k], s[k]))
    span = max(np.abs(t - q['T0']).max() for _, t, _, _ in B); step = max(Th / 8 / (span / q.gaia), 10 * q.gaia_err / 4000); P = np.arange(q.gaia - 5 * q.gaia_err, q.gaia + 5 * q.gaia_err, step)
    for f in (.13, .31, .49, .67, .85):
        v, i, a, c, G, S = X.search(B, P, q['T0'] + f * q.gaia, Th, q.dep, [(1, 1)], q.T2 + f * q.gaia, q.dep2); near = np.abs(P - P[i]) < 3 * Th / (span / q.gaia); hh, mm = seen(B, P[i], q['T0'] + f * q.gaia, Th, q.dep, q.T2 + f * q.gaia, q.dep2, a, c); two = S[~near].max() if (~near).any() else 0; n += 1; bad += len(hh) >= 2 and len(hh) > 3 * len(mm) and v - two > 40
    return dict(row_id=r, others=len(h), missing=len(m), cycles=' '.join(('b' if j else '') + str(v) for j, v in sorted(h)), controls=n, control_passes=bad)


if __name__ != '__main__': pass
elif A[:1] == ['stars']: stars()
elif A[:1] == ['spherex']: spherex(*A[1:])
elif A[:1] == ['wise']: import neowise; t = table(); L = list(t.index)[FROM:][int(A[1])::int(A[2])]; neowise.fetch(L, 10, t).to_csv(O + f'unc-wise-{FROM}-{A[1]}-{A[2]}.csv', index=False)
elif A[:1] == ['ztf']:
    import ztf_lc; ztf_lc.partitions(); t = table()
    for r in list(t.index)[FROM:][int(A[1])::int(A[2])]:
        if t.dec[r] > -29:
            try: q = ztf_lc.lightcurves(t.ra_deg[r], t.dec_deg[r])
            except Exception as e: print(r, repr(e)[:80]); continue
            if q: pd.concat([pd.DataFrame(dict(btjd=np.array(z['t']) + 69.2 / 86400, mag=np.array(z['mag']), src=i)) for i, z in enumerate(q)]).to_csv(O + f'ztf-{r}.csv', index=False)
elif A[:1] in (['solve'], ['judge'], ['show']):
    import single_eclipses as X; from concurrent.futures import ProcessPoolExecutor
    f = C + 'uncounted-ratio.parquet'
    if not os.path.exists(f):   # the detectors' patterns as the catalogue's rows have them (depths.py)
        cell = lambda q: q.det.astype(int) * 10000 + (q.px // 85).astype(int) * 100 + (q.py // 85).astype(int); sub = lambda q: q.det.astype(int) * 100 + ((q.px + .5) % 1 * 8).astype(int) * 10 + ((q.py + .5) % 1 * 8).astype(int)
        M = pd.read_parquet(C + 'ratio.parquet', columns=['det', 'px', 'py', 'corr']); y = np.log(M['corr']); c = cell(M); m = y.groupby(c).median(); u = (y - c.map(m)).groupby(sub(M)).median()
        e = pd.concat([pd.read_parquet(p) for p in glob.glob(C + 'uncounted-[0-9]*.parquet')]); e = e[e.a2.notna() & (e.worst < .5) & (e.cx.abs() < .8) & (e.cy.abs() < .8)].reset_index(drop=True); e['corr'] = np.exp(cell(e).map(m).fillna(0) + sub(e).map(u).fillna(0)); e.to_parquet(f)
    X.d = table(); X.d = X.d[X.d.dep > .02]; X.R = pd.read_parquet(f); X.W = pd.concat([pd.read_csv(p) for p in glob.glob(O + 'unc-wise-*.csv')]).drop_duplicates()
    if A[0] == 'show':
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
        plt.rcParams.update({'font.size': 10, 'text.color': '#0b0b0b', 'axes.labelcolor': '#52514e', 'xtick.color': '#52514e', 'ytick.color': '#52514e'}); K = dict(ztf=('#2a78d6', 'o', 'ZTF, 2018-24'), neowise=('#eda100', 's', 'NEOWISE, 2013-24'), spherex=('#4a3aa7', '^', 'SPHEREx, 2025-26'))
        j = pd.read_csv(D + '/uncounted-judged.csv').set_index('row_id'); b = pd.read_csv(D + '/uncounted.csv').set_index('row_id'); fig, ax = plt.subplots(3, 4, figsize=(12, 7.6), sharex=True, facecolor='#fcfcfb')
        for i, (a, r) in enumerate(zip(ax.flat, 'T462580814 T115580503 T345653122 T177620360 T138324421 T378490971 T10801347 T459829588 T457199746 T358458121 T301769196 T26270033'.split())):
            q = j.loc[r]; Th = q.T_h * b.length_x[r]; top = q.depth * b.depth_x[r]; g = np.linspace(-1.6, 1.6, 300); a.plot(g, 100 - 100 * top * np.clip((.5 - np.abs(g)) / .35, 0, 1), color='#898781', lw=1.2, label='TESS\'s one eclipse'); seen_ = set()
            for nm, t, y, e in X.survey(r):
                x = (((t - q['T0']) / q.P + .5) % 1 - .5) * q.P * 24 / Th; k = (np.abs(x) < 1.6) & (e < .15 * q.depth + .012); a.plot(x[k], 100 - 100 * y[k], K[nm][1], ms=4.5, color=K[nm][0], mec='#fcfcfb', mew=.5, label=None if nm in seen_ else K[nm][2]); seen_.add(nm)
            a.set_ylim(100 - 145 * top, 100 + 35 * top); a.set_title(f'TIC {r[1:]}, {q.P:.2f} d', loc='left', fontsize=10.5); a.set_facecolor('#fcfcfb'); a.grid(axis='y', color='#e4e3df', lw=.7); a.set_axisbelow(True); [a.spines[w].set_visible(False) for w in ('top', 'right', 'left')]; a.tick_params(length=0)
            if i % 4 == 0: a.set_ylabel('light (%)')
            if i > 7: a.set_xlabel('time from mid-eclipse (eclipse lengths)', fontsize=9)
        h, l = {}, []
        for a in ax.flat:
            for u, v in zip(*a.get_legend_handles_labels()): h.setdefault(v, u)
        fig.legend(h.values(), h.keys(), loc='upper center', ncol=4, frameon=False); fig.tight_layout(rect=(0, 0, 1, .955)); fig.savefig(D + '/uncounted.png', dpi=110); sys.exit()
    if A[0] == 'judge':
        Z = pd.read_csv(D + '/uncounted.csv').set_index('row_id')
        with ProcessPoolExecutor(4) as ex: j = pd.DataFrame(list(ex.map(judge, Z.index, chunksize=2))).set_index('row_id')
        z = Z[['gaia', 'gaia_err', 'P', 'P_err', 'sigma', 'T0', 'T2', 'T_h', 'depth', 'gain', 'second', 'spherex', 'neowise', 'ztf']].join(j); t = pd.read_csv(D + '/uncounted-tess.csv'); t = t[(t.cycle != 0) & t.row_id.isin(['T175971480', 'T237769187', 'T457199746'])]; z['tess'] = t.groupby('row_id').sector.apply(lambda v: ' '.join(map(str, v)))
        z['repeats'] = ((z.others >= 2) & (z.others > 3 * z.missing) & (z.gain - z.second.clip(0) > 40)) | z.tess.notna(); z.round(6).to_csv(D + '/uncounted-judged.csv'); pd.set_option('display.width', 250); print(len(z), 'stars;', z.repeats.sum(), 'repeat; false epochs that pass the same rule:', j.control_passes.sum(), 'of', j.controls.sum()); print(z[z.repeats | (z.gain > 80) | (z.control_passes > 0)].sort_values(['repeats', 'gain'], ascending=False).drop(columns=['T0', 'T2', 'gaia_err', 'depth']).round(4).to_string()); sys.exit()
    with ProcessPoolExecutor(4) as ex: z = pd.DataFrame(list(ex.map(X.solve, X.d.index, chunksize=2))).dropna(subset=['P'])
    z['clear'] = (z.gain > 30) & (z.gain > 2 * z.second.clip(0)) & (z.gain > 1.5 * z.control.clip(0)); z.round(6).to_csv(D + '/uncounted.csv', index=False); pd.set_option('display.width', 250); print(len(z), 'stars;', z.clear.sum(), 'with one clear period'); print(z[z.gain > 20].sort_values(['clear', 'gain'], ascending=False).drop(columns=['gaia_err', 'T0', 'T2', 'control2', 'depth_x', 'length_x', 'depth']).round(4).to_string(index=False))
