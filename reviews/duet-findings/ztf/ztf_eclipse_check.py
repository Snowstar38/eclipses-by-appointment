"""Do the catalogue's eclipses show in ZTF, and on which star? ZTF's 1-2" images resolve the neighbours that share
a 21" TESS pixel, so an eclipse at the catalogue period on the target in ZTF places it there, and one on a neighbour
instead moves it.
Sample: accepted systems in catalogue/systems-table.csv at dec > -28 with G 12.5-17, a period and a tabled primary
depth >= 20 ppt (probable, and confirmed as the control). ZTF DR23 light curves (ztf/ztf_lc.py, catflags 0) within
30" of the target; sources are grouped by position (1.5"). For each source and filter (g, r) magnitudes become
relative flux about that light curve's median, and all of a source's light curves are stacked. A box (0.02-0.10 of
the period, at most 0.6 d) is slid over 1000 phases at periods within +-1e-4 P of the catalogue period (fold drift
<= 0.05 box over 7 yr); z is the box depth over its point error, standardised against all phases (median, MAD),
and p_trial compares it with the same search at 40 periods within 0.8-1.25 P. Detection: p_trial <= 0.05 and
z >= 6, or, where the timing sweeps give the TESS primary's epoch, a depth at that phase (box 0.6 of the tabled
duration, else 0.024 P) of at least 5 times its error. On a detection the depth at the same period, phase and box is read for every neighbour; the expected
depth of the eclipse if it were on a neighbour is the TESS depth times the summed G flux in 21" over the
neighbour's (ZTF r-band flux is used in place of G).
Needs numpy, pandas, pyarrow, fsspec, aiohttp, astropy-healpix. Run from the repository root:
python reviews/duet-findings/ztf/ztf_eclipse_check.py [probable|confirmed] [limit]; writes
reviews/duet-findings/ztf/ztf-eclipse-check-<tier>.csv; `summary` prints
reviews/duet-findings/ztf/ztf-eclipse-check-output.txt."""
import os, sys, importlib.util, concurrent.futures as cf
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location('zl', 'reviews/duet-findings/ztf/ztf_lc.py')
zl = importlib.util.module_from_spec(spec); spec.loader.exec_module(zl)
NB = 1000
REL = 1e-4   # half-width of the period search, relative; `wide` reruns the not-seen systems at 1e-3


def epochs():
    """A primary-eclipse epoch per review_id from the timing sweeps' measured TESS primaries (median of
    btjd - n P over all of a system's primary times, n the nearest cycle to the first)."""
    import glob
    d = pd.read_csv('catalogue/systems-table.csv').set_index('row_id').eclipse_period_d
    T = {}
    for f in sorted(glob.glob('reviews/duet-findings/timing/*events*.csv') + glob.glob('reviews/duet-findings/timing/*sectors*.csv')):
        try:
            e = pd.read_csv(f)
        except Exception:
            continue
        if not {'btjd', 'review_id', 'kind'} <= set(e.columns):
            continue
        for rid, g in e[e.kind == 'pri'].groupby('review_id'):
            if rid in d.index and np.isfinite(d[rid]) and rid not in T:
                t = g.btjd.dropna().values
                if len(t):
                    P = d[rid]; t0 = t[0]; n = np.round((t - t0) / P)
                    T[rid] = t0 + np.median((t - t0) - n * P)
    return T


def sample(tier):
    d = pd.read_csv('catalogue/systems-table.csv')
    d['dep'] = pd.to_numeric(d.primary_depth_ppt.astype(str).str.replace('~', '').str.split('–').str[0], errors='coerce')
    d['primary_duration_h'] = pd.to_numeric(d.primary_duration_h, errors='coerce')
    s = d[(d.confidence == tier) & (d.dec_deg > -28) & (d.gaia_g_mag > 12.5) & (d.gaia_g_mag < 17)
          & d.eclipse_period_d.notna() & (d.dep >= 20)]
    return s


def group(rows, tol=1.5):
    srcs = []
    for r in rows:
        for s in srcs:
            if 3600 * np.hypot((r['ra'] - s['ra']) * np.cos(np.radians(r['dec'])), r['dec'] - s['dec']) < tol:
                s['lcs'].append(r); break
        else:
            srcs.append(dict(ra=r['ra'], dec=r['dec'], sep=r['sep'], lcs=[r]))
    out = []
    for s in srcs:
        T, Y, mags = [], [], {}
        for r in s['lcs']:
            if len(r['t']) < 20:
                continue
            m0 = np.median(r['mag']); T.append(r['t']); Y.append(10 ** (-0.4 * (r['mag'] - m0)) - 1)
            mags.setdefault(r['filter'], []).append((len(r['t']), m0))
        if T:
            rmag = max(mags.get('r', mags.get('g', [(0, np.nan)])))[1]
            out.append(dict(ra=s['ra'], dec=s['dec'], sep=s['sep'], t=np.concatenate(T), y=np.concatenate(Y), rmag=rmag))
    return sorted(out, key=lambda s: s['sep'])


def scan(t, y, P, fracs):
    ph = (t / P) % 1; sig = 1.4826 * np.median(np.abs(y - np.median(y)))
    b = np.minimum((ph * NB).astype(int), NB - 1)
    S = np.bincount(b, y, NB); N = np.bincount(b, None, NB).astype(float)
    cS = np.r_[0, np.cumsum(np.r_[S, S])]; cN = np.r_[0, np.cumsum(np.r_[N, N])]
    best = (-np.inf, np.nan, np.nan, np.nan)
    for f in fracs:
        w = max(1, int(round(f * NB))); i0 = (np.arange(NB) - w // 2) % NB
        s_, n_ = cS[i0 + w] - cS[i0], cN[i0 + w] - cN[i0]
        ok = n_ >= 4
        if ok.sum() < 20:
            continue
        dep = np.where(ok, -s_ / np.maximum(n_, 1), np.nan); zr = dep / (sig / np.sqrt(np.maximum(n_, 1)))
        med = np.nanmedian(zr); mad = 1.4826 * np.nanmedian(np.abs(zr - med))
        if not np.isfinite(mad) or mad <= 0:
            continue
        z = (zr - med) / mad
        if not np.isfinite(z).any():
            continue
        i = np.nanargmax(z)
        if z[i] > best[0]:
            best = (z[i], i / NB, f, dep[i])
    return best


def pscan(t, y, P, fracs, rel=None):
    rel = REL if rel is None else rel
    T = max(np.ptp(t), 1.0); st = 0.05 * min(fracs) * P / T
    Ps = np.arange(P * (1 - rel), P * (1 + rel) + st / 2, st) if rel * P > st else np.array([P])
    best = None
    for Q in Ps:
        r = scan(t, y, Q, fracs)
        if best is None or r[0] > best[0][0]:
            best = (r, Q)
    return best


def depth_at(t, y, P, ph, f):
    x = ((t / P - ph + 0.5) % 1) - 0.5; i = np.abs(x) < f / 2; o = np.abs(x) > f
    if i.sum() < 3:
        return np.nan, np.nan, int(i.sum())
    sig = 1.4826 * np.median(np.abs(y[o] - np.median(y[o])))
    return np.median(y[o]) - np.mean(y[i]), sig / np.sqrt(i.sum()), int(i.sum())


def one(r):
    try:
        return _one(r)
    except Exception as e:
        return dict(row_id=r.row_id, tic=r.tic, verdict=f'error ({type(e).__name__}: {e})'[:120])


def _one(r):
    try:
        rows = zl.lightcurves(r.ra_deg, r.dec_deg, 30.0)
    except Exception as e:
        return dict(row_id=r.row_id, tic=r.tic, verdict=f'no ZTF ({type(e).__name__})')
    src = group(rows)
    base = dict(row_id=r.row_id, tic=r.tic, G=r.gaia_g_mag, P=r.eclipse_period_d, tess_depth_ppt=r.dep,
                n_sources=len(src))
    tg = [s for s in src if s['sep'] < 2.0]
    if not tg:
        return dict(base, verdict='target not in ZTF')
    s0 = tg[0]; P = r.eclipse_period_d
    fracs = [f for f in (0.02, 0.04, 0.07, 0.10) if f * P <= 0.6] or [0.6 / P]

    def test(src_, trials=True):
        (z, ph, f, dep), Q = pscan(src_['t'], src_['y'], P, fracs)
        p = np.nan
        if trials and np.isfinite(z):
            rng = np.random.default_rng(7); tr = []
            while len(tr) < 40:
                x = P * np.exp(rng.uniform(np.log(0.8), np.log(1.25)))
                if abs(x / P - 1) > 0.01:
                    tr.append(pscan(src_['t'], src_['y'], x, fracs)[0][0])
            p = (1 + np.sum(np.array(tr) >= z)) / 41
        return z, p, ph, f, dep, Q

    z, p, ph, f, dep, Q = test(s0)
    # box noise on the target: point scatter over the root of the points a box of the best width holds
    sig = 1.4826 * np.median(np.abs(s0['y'] - np.median(s0['y'])))
    nbox = max(1.0, len(s0['t']) * f)
    out = dict(base, n_pts=len(s0['t']), z=round(z, 1), p_trial=round(p, 3), ztf_depth_ppt=round(1e3 * dep, 1),
               box_d=round(f * Q, 3), phase=round(ph, 4), P_best=Q, box_noise_ppt=round(1e3 * sig / np.sqrt(nbox), 1))
    det = bool(p <= 0.05 and z >= 6)
    flux = {i: 10 ** (-0.4 * s_['rmag']) for i, s_ in enumerate(src) if np.isfinite(s_['rmag']) and s_['sep'] < 21}
    tot = sum(flux.values()) if flux else np.nan
    out['target_share'] = round(flux.get(0, np.nan) / tot, 3) if flux and src[0]['sep'] < 2 else np.nan
    best_nb = None; nn = 0
    for i, s_ in enumerate(src):
        if s_['sep'] < 2.0 or s_['sep'] > 21 or len(s_['t']) < 50:
            continue
        nn += 1
        zn, _, phn, fn, depn, Qn = test(s_, trials=False)
        if np.isfinite(zn) and (best_nb is None or zn > best_nb[0]):
            best_nb = (zn, i, phn, fn, depn, Qn)
    out['n_neighbours_21'] = nn
    # the depth at the TESS primary's own phase, in a box of the tabled duration (or 0.04 P), with no free phase
    if getattr(r, 't0', None) is not None and np.isfinite(r.t0):
        D = r.primary_duration_h / 24 if np.isfinite(r.primary_duration_h) else 0.04 * P
        ph0 = (r.t0 / P) % 1
        d0, e0, n0 = depth_at(s0['t'], s0['y'], P, ph0, 0.6 * D / P)
        out.update(t0=round(r.t0, 4), depth_at_t0_ppt=round(1e3 * d0, 1), err_at_t0_ppt=round(1e3 * e0, 1), n_at_t0=n0,
                   snr_at_t0=round(d0 / e0, 1) if e0 > 0 else np.nan,
                   free_phase_offset=round(((ph - ph0 + 0.5) % 1) - 0.5, 4))
    if best_nb is not None:
        zn, i, phn, fn, depn, Qn = best_nb
        if zn >= 6:
            zn, pn, phn, fn, depn, Qn = test(src[i])
        else:
            pn = np.nan
        need = r.dep * tot / flux[i] if i in flux else np.nan
        out.update(nb_sep=round(src[i]['sep'], 1), nb_rmag=round(src[i]['rmag'], 2), nb_z=round(zn, 1), nb_p_trial=pn,
                   nb_depth_ppt=round(1e3 * depn, 1), nb_need_ppt=round(need, 0), nb_phase=round(phn, 4))
        nb_det = bool(pn <= 0.05 and zn >= 6)
    else:
        nb_det = False
    # a neighbour counts only if a total eclipse of it could make the TESS depth
    nb_det = nb_det and np.isfinite(out.get('nb_need_ppt', np.nan)) and out['nb_need_ppt'] <= 1000
    at_t0 = np.isfinite(out.get('snr_at_t0', np.nan)) and out['snr_at_t0'] >= 5
    if det or at_t0:
        out['verdict'] = 'eclipse on target' + (' (neighbour also)' if nb_det else '')
    elif nb_det:
        out['verdict'] = 'eclipse on neighbour'
    elif len(s0['t']) < 150:
        out['verdict'] = 'too few ZTF points'
    else:
        out['verdict'] = 'not seen'
    return out


if __name__ == '__main__' and sys.argv[1:2] not in (['summary'], ['wide']):
    tier = sys.argv[1] if len(sys.argv) > 1 else 'probable'
    s = sample(tier)
    T0 = epochs(); s = s.assign(t0=s.row_id.map(T0))
    print(f'{s.t0.notna().sum()} with a TESS primary epoch from the timing sweeps', flush=True)
    if len(sys.argv) > 2:
        s = s.head(int(sys.argv[2]))
    print(f'{len(s)} {tier} systems', flush=True)
    with cf.ProcessPoolExecutor(6) as ex:
        from types import SimpleNamespace
        res = list(ex.map(one, [SimpleNamespace(**r) for r in s.to_dict('records')]))
    out = pd.DataFrame(res)
    out.to_csv(f'reviews/duet-findings/ztf/ztf-eclipse-check-{tier}.csv', index=False)
    print(out.verdict.value_counts().to_string())


def summary():
    """Print both tiers' tallies (python ztf_eclipse_check.py summary)."""
    for t in ('confirmed', 'probable'):
        d = pd.read_csv(f'reviews/duet-findings/ztf/ztf-eclipse-check-{t}.csv')
        ok = d[d.verdict.isin(['eclipse on target', 'not seen'])]
        e = d[d.verdict == 'eclipse on target']; r = e.ztf_depth_ppt / e.tess_depth_ppt
        ns = d[d.verdict == 'not seen']
        print(f'{t}: {len(d)} in the sample; {len(ok)} with >= 150 ZTF points on the target; eclipse on target in {len(e)} '
              f'({len(e) / len(ok):.0%}); ZTF/TESS depth median {r.median():.2f} (16-84%: {r.quantile(.16):.2f}-{r.quantile(.84):.2f}), '
              f'{(r < 0.4).sum()} below 0.4; not seen {len(ns)} ({(ns.tess_depth_ppt > 5 * ns.box_noise_ppt).sum()} where the TESS depth '
              f'is 5x the ZTF box noise); eclipse on a neighbour {d.verdict.str.startswith("eclipse on neighbour").sum()}; '
              f'too few points {(d.verdict == "too few ZTF points").sum()}; not in ZTF {d.verdict.str.contains("not in ZTF|no ZTF").sum()}')
        if t == 'probable':
            print('  probable systems with the eclipse on the target in ZTF and ZTF/TESS depth >= 0.4:')
            print('  ' + ', '.join(e[r >= 0.4].row_id))


if __name__ == '__main__' and sys.argv[1:2] == ['summary']:
    summary()

if __name__ == '__main__' and sys.argv[1:2] == ['wide']:
    # the systems not seen at +-1e-4 P, searched again at +-1e-3 P (trial periods searched the same way)
    from types import SimpleNamespace
    REL = 1e-3; T0 = epochs(); res = []
    for t in ('confirmed', 'probable'):
        prev = pd.read_csv(f'reviews/duet-findings/ztf/ztf-eclipse-check-{t}.csv')
        s = sample(t); s = s[s.row_id.isin(prev[prev.verdict == 'not seen'].row_id)].assign(t0=lambda x: x.row_id.map(T0))
        with cf.ProcessPoolExecutor(6) as ex:
            for r in ex.map(one, [SimpleNamespace(**r) for r in s.to_dict('records')]):
                r['tier'] = t; res.append(r)
    out = pd.DataFrame(res)
    out.to_csv('reviews/duet-findings/ztf/ztf-eclipse-check-wide.csv', index=False)
    for t, g in out.groupby('tier'):
        e = g[g.verdict.str.startswith('eclipse on target')]
        print(f'{t}: {len(g)} not seen at +-1e-4 P; at +-1e-3 P eclipse on target in {len(e)}: ' +
              ', '.join(f"{r.row_id} (P {r.P_best:.6f} vs {r.P:.6f}, z {r.z})" for r in e.itertuples()))
