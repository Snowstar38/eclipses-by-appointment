"""Gaia DR4 appointments in TESS for the faint giants that ZTF does not reach (giant-ztf-search.csv err 'nolc').
Same targets, orbit windows, box widths and statistics as giant_appointments.py's search, run on QLP light curves
(giant_tess.py's TIC match and fetch: SAP_FLUX, QUALITY 0, sectors to 98) instead of ZTF's. Each sector's relative
flux is detrended with the same running median (+-max(10 d, 3 durations), inside the sector) and weighted by the
sector's scaled MAD; the orbital harmonics are fitted to all sectors together. The box statistics carry the
labels of the ZTF search's g band (A_zg, B_zg); there is no second band. Null boxes that fall where no sector
has data have no z (-inf); A_nnull_ok and B_nnull_ok count the null phases with a z.
`shift` repeats the search with T_p moved by a quarter period, the control for false alarms.
Candidates: a conjunction with best-box z >= 6, above every null box, and at least 10 null phases with a z, from
both searches. `pages <dir>` draws them shuffled together (seed 11), each with up to six of its events (the QLP
light curve within +-max(6 half-widths, 2 d) of the best box, the box shaded) and no label but a code, P and the
conjunction letter; giant-tess-search-vetting.csv maps the codes and holds the verdict each got by eye before the
key was read (E an eclipse with ingress and egress, P possible, N no). `summary` unblinds them.
Run from the repository root (numpy, pandas, scipy, astropy, astropy-healpix, pyarrow, fsspec, tess-point, matplotlib):
  python3 reviews/duet-findings/faint-giants/giant_tess_search.py [shift] | pages <dir> | summary
Writes giant-tess-search-tic.csv, giant-tess-search[-shifted].csv and giant-tess-search-output.txt here."""
import sys, os, importlib.util, numpy as np, pandas as pd, concurrent.futures as cf, warnings
from types import SimpleNamespace
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/faint-giants/'
def load(name, fn):
    spec = importlib.util.spec_from_file_location(name, HERE + fn); m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m; spec.loader.exec_module(m); return m
ga = load('ga', 'giant_appointments.py'); gt = load('gt', 'giant_tess.py')
SHIFT = 'shift' in sys.argv[1:]


def qlp_lcs(r):
    out = []
    for s in r.sectors:
        x = gt.qlp(r.tic, s)
        if x is None or len(x[0]) < 100: continue
        t, f = x; o = np.argsort(t); t, f = t[o], f[o] - 1
        W = max(10., 3 * r.durA_h / 24)
        lo = np.searchsorted(t, t - W); hi = np.searchsorted(t, t + W)
        f = f - np.array([np.median(f[a:b]) for a, b in zip(lo, hi)])
        sc = 1.4826 * np.median(np.abs(f - np.median(f)))
        if np.isfinite(sc) and sc > 0: out.append(('g', t, f, sc))
    return out


def run(d):
    r = SimpleNamespace(**d)
    ga.lcs = lambda rr: qlp_lcs(r)
    res = ga.run(r)
    res['tic'] = r.tic; res['n_sectors'] = len(r.sectors)
    return res


def main():
    T = pd.read_csv(HERE + 'giant-targets.csv')
    S = pd.read_csv(HERE + 'giant-ztf-search.csv')
    T = T[T.source_id.isin(S[S.err == 'nolc'].source_id)].reset_index(drop=True)
    tic = gt.tic_ids(T, HERE + 'giant-tess-search-tic.csv')
    T = T.merge(tic[['source_id', 'tic', 'Tmag']], on='source_id')
    T['sectors'] = [gt.sectors(r) for r in T.itertuples()]
    if SHIFT: T['t_periastron'] = T.t_periastron + 0.25 * T.period
    # fetch first, in threads
    jobs = [(r.tic, s) for r in T.itertuples() for s in r.sectors]
    with cf.ThreadPoolExecutor(16) as ex: list(ex.map(lambda a: gt.qlp(*a), jobs))
    rows = [run(r._asdict()) for r in T.itertuples(index=False)]
    R = pd.DataFrame(rows)
    fn = HERE + ('giant-tess-search-shifted.csv' if SHIFT else 'giant-tess-search.csv')
    R.to_csv(fn, index=False, float_format='%.6g')
    print(len(T), 'targets;', (R.err.isna() if 'err' in R else pd.Series(True, index=R.index)).sum(), 'with QLP')


def det(R, k): return (R[k + '_z'] >= 6) & (R[k + '_z'] > R[k + '_nullmax']) & (R[k + '_nnull_ok'] >= 10)


def candidates():
    C = []
    for lab, f in (('true', 'giant-tess-search.csv'), ('shifted', 'giant-tess-search-shifted.csv')):
        R = pd.read_csv(HERE + f)
        dA, dB = det(R, 'A'), det(R, 'B')
        for i, r in R.iterrows():
            for k, dk in (('A', dA), ('B', dB)):
                if dk[i]: C.append((lab, int(r.source_id), k, r))
    return [C[i] for i in np.random.default_rng(11).permutation(len(C))]


def pages(d):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    os.makedirs(d, exist_ok=True)
    T = pd.read_csv(HERE + 'giant-targets.csv').set_index('source_id'); tic = pd.read_csv(HERE + 'giant-tess-search-tic.csv').set_index('source_id')
    for code, (lab, sid, k, r) in enumerate(candidates()):
        tr = T.loc[sid].to_dict()
        if lab == 'shifted': tr['t_periastron'] += 0.25 * tr['period']
        rr = SimpleNamespace(**tr, source_id=sid, tic=int(tic.loc[sid].tic))
        rr.sectors = gt.sectors(rr); L = qlp_lcs(rr)
        P = tr['period']; e = 0 if np.isnan(tr['eccentricity']) else tr['eccentricity']
        w = 90 if np.isnan(tr['arg_periastron']) else tr['arg_periastron']
        tc0 = tr['t_periastron'] + 936.875 + ga.conj_phase(e, w, k) * P + r[k + '_off']; hw = r[k + '_hw_d']; ev = []
        for _, t, f, sc in L:
            for n in np.arange(np.floor((t.min() - tc0) / P) - 1, np.ceil((t.max() - tc0) / P) + 2):
                tc = tc0 + n * P; m = np.abs(t - tc) < max(6 * hw, 2)
                if (np.abs(t - tc) < hw).sum() > 3: ev.append((t[m] - tc, f[m], sc))
        nn = max(1, min(len(ev), 6)); fig, ax = plt.subplots(1, nn, figsize=(3 * nn, 2.6), squeeze=False)
        for a, (x, y, sc) in zip(ax[0], ev[:6]):
            a.plot(x, y, '.', ms=2, c='k'); a.axvspan(-hw, hw, color='orange', alpha=.25)
            a.set_ylim(np.percentile(y, 0.5) - 3 * sc, np.percentile(y, 99.5) + 3 * sc)
        fig.suptitle(f'code {code}  P={P:.2f}  {k}  events={len(ev)}'); fig.tight_layout()
        fig.savefig(f'{d}/{code:03d}.png', dpi=70); plt.close(fig)


def summary():
    V = pd.read_csv(HERE + 'giant-tess-search-vetting.csv'); T = pd.read_csv(HERE + 'giant-targets.csv').set_index('source_id')
    R = pd.read_csv(HERE + 'giant-tess-search.csv').set_index('source_id'); out = []
    def P_(x=''): print(x); out.append(str(x))
    n = pd.read_csv(HERE + 'giant-tess-search.csv'); ok = n.err.isna() if 'err' in n else pd.Series(True, index=n.index)
    P_(f'{len(n)} targets without ZTF light curves; {ok.sum()} with QLP')
    for lab in ('true', 'shifted'):
        v = V[V.search == lab]; P_(f'{lab}: {len(v)} candidate conjunctions, ' + ', '.join(f'{c} {(v.verdict == c).sum()}' for c in 'EPN'))
    P_('true-search E and P (source_id, conjunction, verdict, P d, G, z, depth in QLP, depth predicted in g, offset / window sigma):')
    for _, v in V[(V.search == 'true') & (V.verdict != 'N')].sort_values(['verdict', 'source_id']).iterrows():
        r = R.loc[v.source_id]; t = T.loc[v.source_id]; k = v.conj
        P_(f'  {v.source_id} {k} {v.verdict} {t.period:.3f} {t.g:.2f} {r[k + "_z"]:.1f} {r[k + "_dep"]:.4f} '
           f'{(t.depA if k == "A" else t.depB):.4f} {r[k + "_off"] / (r[k + "_sph"] * t.period):+.2f}')
    open(HERE + 'giant-tess-search-output.txt', 'w').write('\n'.join(out) + '\n')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['pages']: pages(a[1])
    elif a[:1] == ['summary']: summary()
    else: main()
