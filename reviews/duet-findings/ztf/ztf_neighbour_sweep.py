"""Does a ZTF neighbour carry any catalogue eclipse? TESS's 21" pixels blend every star within about 30", and the
full-frame-image census (ffi-pixels/neighbour_census.py) only separates sources 1.5 px (31") or more from the target.
ZTF resolves 2-3" and reaches G 20, so at each system's own ephemeris it can find an eclipse on a star 2-45" away,
even where the target itself is too bright for ZTF.
Sample: every accepted system with an ephemeris in ffi_ephemeris_test.ephemerides() (review sheets' primary epochs
and the host table's adopted epochs) north of Dec -28. Every ZTF DR23 source within 45" (ztf_lc.lightcurves,
catflags 0; sources grouped within 1.5"; g and r normalised by their median per observing season, gaps over 60 d)
is read at the ephemeris: in-eclipse points within 0.4 D of a predicted primary, baseline 0.75-2.5 D away on either
side (D the tabled duration, else 0.1 P^(1/3) d, clipped to 1 h-1.5 d); depth = baseline median minus in-eclipse
median, error 1.25 x the baseline's robust scatter / sqrt(n_in); n_low counts nights with an in-eclipse point
below the baseline by more than half that depth and 3 point-sigmas. need = TESS depth x (summed r flux of all ZTF
sources within 30", plus the source's own beyond 30") / the source's r flux: the depth the source must reach to make TESS's alone (an upper bound on
the dilution, since TESS's aperture weights the nearest stars most). A neighbour (sep > 2") is flagged when
depth/err >= 6, n_low >= 3, need <= 1000 ppt and depth >= 0.3 need; the target's own depth at the same ephemeris is
reported beside it. A predicted time drifts by n Perr where the sheet gives Perr; rows without Perr are read as given.
Needs numpy, pandas, pyarrow, fsspec, aiohttp, astropy-healpix. Run from the repository root:
  python3 reviews/duet-findings/ztf/ztf_neighbour_sweep.py list > ids.txt
  xargs -P 3 -n 20 python3 reviews/duet-findings/ztf/ztf_neighbour_sweep.py one < ids.txt   # resumable, one process per 20
  python3 reviews/duet-findings/ztf/ztf_neighbour_sweep.py collect
  python3 reviews/duet-findings/ztf/ztf_neighbour_sweep.py summary
Writes reviews/duet-findings/ztf/ztf-neighbour-sweep.csv (one row per source read) and
ztf-neighbour-sweep-output.txt; work files in $TMPDIR/ztf-nb-sweep."""
import os, sys, glob, importlib.util, concurrent.futures as cf
import numpy as np, pandas as pd


def mod(n, p):
    a = sys.argv; sys.argv = ['x']
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    sys.argv = a; return m


HERE = 'reviews/duet-findings/ztf/'
zl = mod('zl', HERE + 'ztf_lc.py')
WORK = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'ztf-nb-sweep')
CSV = HERE + 'ztf-neighbour-sweep.csv'
RAD = 45.0


def sample():
    fe = mod('fe', 'reviews/duet-findings/ffi-pixels/ffi_ephemeris_test.py')
    e = fe.ephemerides()
    e = e[(e.dec_deg > -28) & e.P.notna() & e.t0.notna()].copy()
    D = e.primary_duration_h / 24
    e['D'] = np.where(D.notna(), D, 0.1 * e.P ** (1 / 3)).clip(1 / 24, 1.5)
    return e


def seasons(t):
    o = np.argsort(t); g = np.r_[0, np.cumsum(np.diff(t[o]) > 60)]
    s = np.empty_like(g); s[o] = g; return s


def sources(ra, dec):
    srcs = []
    for r in zl.lightcurves(ra, dec, RAD):
        for s in srcs:
            if 3600 * np.hypot((r['ra'] - s['ra']) * np.cos(np.radians(r['dec'])), r['dec'] - s['dec']) < 1.5:
                s['lcs'].append(r); break
        else:
            srcs.append(dict(ra=r['ra'], dec=r['dec'], sep=r['sep'], lcs=[r]))
    out = []
    for s in srcs:
        T, Y, rm = [], [], []
        for r in s['lcs']:
            if len(r['t']) < 20:
                continue
            if r['filter'] == 'r':
                rm.append((len(r['t']), np.median(r['mag'])))
            f = 10 ** (-0.4 * (r['mag'] - np.median(r['mag']))); g = seasons(r['t'])
            for k in np.unique(g):
                m = g == k
                if m.sum() >= 5:
                    T.append(r['t'][m]); Y.append(f[m] / np.median(f[m]) - 1)
        if T:
            out.append(dict(sep=s['sep'], ra=s['ra'], dec=s['dec'], rmag=max(rm)[1] if rm else np.nan,
                            t=np.concatenate(T), y=np.concatenate(Y)))
    return sorted(out, key=lambda s: s['sep'])


def at_ephem(t, y, P, t0, D):
    n = np.round((t - t0) / P); dt = t - (t0 + n * P)
    inn = np.abs(dt) < 0.4 * D; base = (np.abs(dt) > 0.75 * D) & (np.abs(dt) < 2.5 * D)
    if inn.sum() < 3 or base.sum() < 8:
        return dict(n_in=int(inn.sum()))
    b0 = np.median(y[base]); sb = 1.4826 * np.median(np.abs(y[base] - b0))
    d = b0 - np.median(y[inn]); e = 1.25 * sb / np.sqrt(inn.sum())
    low = (b0 - y[inn]) > max(0.5 * d, 3 * sb)
    return dict(n_in=int(inn.sum()), depth_ppt=round(1e3 * d, 1), err_ppt=round(1e3 * e, 1),
                snr=round(d / e, 1) if e > 0 else np.nan, n_low=len(np.unique(np.floor(t[inn][low] + 0.3))),
                mean_cycle=float(np.mean(n[inn])))


def one(rid, x):
    f = os.path.join(WORK, rid + '.csv')
    if os.path.exists(f):
        return
    try:
        src = sources(x.ra_deg, x.dec_deg)
    except Exception as ex:
        pd.DataFrame([dict(review_id=rid, error=type(ex).__name__)]).to_csv(f, index=False); return
    fl = {i: 10 ** (-0.4 * s['rmag']) for i, s in enumerate(src) if np.isfinite(s['rmag']) and s['sep'] < 30}
    tot = sum(fl.values())
    rows = []
    for i, s in enumerate(src):
        if len(s['t']) < 100:
            continue
        r = dict(review_id=rid, tier=x.tier, tic=int(x.tic), P=x.P, t0=x.t0, D=round(x.D, 4),
                 tess_depth_ppt=x.primary_depth_ppt, sep=round(s['sep'], 1), ra=round(s['ra'], 5),
                 dec=round(s['dec'], 5), rmag=round(s['rmag'], 2), n_pts=len(s['t']),
                 need_ppt=round(x.primary_depth_ppt * tot / fl[i], 0) if i in fl and np.isfinite(x.primary_depth_ppt) else np.nan)
        r.update(at_ephem(s['t'], s['y'], x.P, x.t0, x.D))
        if np.isfinite(x.Perr) and 'mean_cycle' in r:
            r['drift_d'] = round(abs(r['mean_cycle']) * x.Perr, 3)
        rows.append(r)
    if not rows:
        rows = [dict(review_id=rid, error='no ZTF source with 100 points')]
    pd.DataFrame(rows).to_csv(f, index=False)


def run(nw):
    os.makedirs(WORK, exist_ok=True)
    e = sample()
    print(f'{len(e)} systems north of Dec -28 with an ephemeris', flush=True)
    with cf.ProcessPoolExecutor(nw) as ex:
        futs = [ex.submit(one, rid, x) for rid, x in e.iterrows()]
        for k, fu in enumerate(cf.as_completed(futs)):
            fu.result()
            if k % 50 == 0:
                print(k, flush=True)
    d = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(WORK, '*.csv')))], ignore_index=True)
    d.to_csv(CSV, index=False)


def fill_need(d):
    """need for sources 30-45" away: TESS depth x (flux within 30" + the source's own) / the source's flux, with the
    flux within 30" recovered from any source's need (need x its flux / TESS depth)."""
    d = d.copy(); f = 10 ** (-0.4 * d.rmag)
    tot = (d.need_ppt * f / d.tess_depth_ppt).groupby(d.review_id).transform('median')
    m = d.need_ppt.isna() & (d.sep >= 30) & f.notna() & tot.notna()
    d.loc[m, 'need_ppt'] = (d.tess_depth_ppt * (tot + f) / f)[m].round(0)
    return d


def flagged(d):
    nb = d[(d.sep > 2) & (d.snr >= 6) & (d.n_low >= 3) & (d.need_ppt <= 1000) & (d.depth_ppt >= 0.3 * d.need_ppt)]
    return nb


def summary():
    d = fill_need(pd.read_csv(CSV))
    out = []
    rd = d[d.sep.notna()]; sysd = rd.drop_duplicates('review_id')
    tg = d[d.sep <= 2]
    out.append(f'{d.review_id.nunique()} systems in the sample, {len(sysd)} with a ZTF source of 100+ points within '
               f'{RAD:.0f}" ({(sysd.tier == "confirmed").sum()} confirmed, {(sysd.tier == "probable").sum()} probable); '
               f'{len(rd[rd.sep > 2])} neighbour light curves')
    t = rd[(rd.sep > 2) & (rd.err_ppt.notna()) & (rd.need_ppt <= 1000) & (3 * rd.err_ppt < 0.3 * rd.need_ppt)]
    ts = t.drop_duplicates('review_id')
    out.append(f'neighbours able to carry the TESS eclipse (need <= 1000 ppt) and read well enough to see 0.3 need at '
               f'3 sigma: {len(t)} in {len(ts)} systems ({(ts.tier == "confirmed").sum()} confirmed, '
               f'{(ts.tier == "probable").sum()} probable)')
    ok = tg[(tg.snr >= 5)]
    out.append(f'target at its own ephemeris (depth/err >= 5): {len(ok)} of {len(tg[tg.snr.notna()])} read '
               f'(confirmed {(ok.tier == "confirmed").sum()}, probable {(ok.tier == "probable").sum()})')
    nb = flagged(d)
    out.append(f'neighbours flagged (sep > 2", depth/err >= 6, >= 3 nights low, need <= 1000 ppt, depth >= 0.3 need): '
               f'{len(nb)} in {nb.review_id.nunique()} systems')
    for r in nb.itertuples():
        t = tg[tg.review_id == r.review_id]
        ts = (f'target {t.depth_ppt.iloc[0]:.0f} +- {t.err_ppt.iloc[0]:.0f} ppt ({int(t.n_in.iloc[0])} pts)'
              if len(t) and np.isfinite(t.depth_ppt.iloc[0]) else 'target not read')
        out.append(f'  {r.review_id} ({r.tier}, TIC {r.tic}, P {r.P:.5f} d, TESS {r.tess_depth_ppt} ppt): source {r.sep}" '
                   f'away (RA {r.ra}, Dec {r.dec:+}, r {r.rmag}) {r.depth_ppt:.0f} +- {r.err_ppt:.0f} ppt on {int(r.n_low)} '
                   f'nights, need {r.need_ppt:.0f}; {ts}')
    txt = '\n'.join(out); print(txt)
    open(HERE + 'ztf-neighbour-sweep-output.txt', 'w').write(txt + '\n')


def collect():
    d = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(WORK, '*.csv'))) if os.path.getsize(f) > 0],
                  ignore_index=True)
    d.to_csv(CSV, index=False); print(len(d), 'rows,', d.review_id.nunique(), 'systems')


if __name__ == '__main__':
    if sys.argv[1:2] == ['list']:
        print('\n'.join(sample().index))
    elif sys.argv[1:2] == ['one']:
        os.makedirs(WORK, exist_ok=True); e = sample()
        for rid in sys.argv[2:]:
            one(rid, e.loc[rid])
    elif sys.argv[1:2] == ['collect']:
        collect()
    elif sys.argv[1:2] == ['run']:
        run(int(sys.argv[2]) if len(sys.argv) > 2 else 6)
    elif sys.argv[1:2] == ['summary']:
        summary()
