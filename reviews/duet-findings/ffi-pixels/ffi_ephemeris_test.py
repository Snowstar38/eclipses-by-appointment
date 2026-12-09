"""Catalogue eclipses in TESS full-frame-image cubes at the reviews' own ephemerides: is the eclipse there at the
predicted time, and do the pixels that dim belong to the target? Probable tier against confirmed.

Ephemerides (period, epoch): the review sheets' primary_epoch_btjd (magnitude, bright73, remaining-screened,
bright-followup, gap, appointments, faint-band and period-free reviews) and the pipeline-and-survey host table's
adopted_epoch_btjd; overview/systems.csv gives tier and position, catalogue/systems-table.csv depth and duration.
Two samples:
  2026  every accepted system with a predicted primary in sectors 99-110 (all after the reviews' data): a prediction
        test of the ephemeris as well as a pixel test;
  arch  probable systems not in the 2026 sample, and 200 confirmed ones drawn with seed 7, in the two sectors of 1-98
        with the most predicted primaries (earliest first): a pixel test.
Positions in the cubes from ffi_wcs.py. Light: 11 x 11 cutouts (novelty/tess_cube.py), aperture r <= 1.6 px,
background the median of pixels r >= 3.5 px, quality 0 (and sector 110's frames at BTJD 4360.24-4360.31 dropped:
they carry quality 0 but dim every star on every camera), 30-min bins, upward outliers clipped. Box of the tabled
duration D (missing: 0.1 P^(1/3) d; clipped to 1 h-1.5 d) over 0.8 D, linear baseline over D/2 + 0.05 to
D/2 + min(1, 0.2 P) + 0.1 d; noise from the same box at every 0.1 d away from the primary phase (robust sd). Per star
the inverse-variance mean depth over its events and z; detected at z >= 5 (testable where the tabled depth would give
z >= 10). Pixels: per sector the mean out-of-eclipse image minus the mean in-eclipse image over the predicted
primaries (difference image) and the out-of-eclipse image; the difference image's brightest pixel within 4.5 px of
the target, its distance from the target's pixel and its ratio to the target pixel's difference; a star is flagged
off-target when in every sector the peak is >= 1.4 px away and >= 2 times the target pixel's.

Run from the repository root:
  python3 reviews/duet-findings/ffi-pixels/ffi_ephemeris_test.py coverage
  python3 reviews/duet-findings/ffi-pixels/ffi_ephemeris_test.py run K N     # worker K of N (parallel; network)
  python3 reviews/duet-findings/ffi-pixels/ffi_ephemeris_test.py summary
Needs numpy and pandas. Writes ffi-coverage.csv, ffi-events.csv, ffi-pixels.csv, ffi-stars.csv and
ffi-ephemeris-test-output.txt here; per-row work files in $TMPDIR/ffi-ephem."""
import os, sys, glob, warnings
import numpy as np, pandas as pd
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'novelty'))
import ffi_wcs as W, tess_cube as TC
_times = TC.times


def _cached_times(url, L):          # a cube's per-cadence table is read once, not once per cutout
    p = os.path.expanduser('~/.cache/eba-tess/times-' + url.rsplit('/', 1)[1] + '.npz')
    if os.path.exists(p):
        z = np.load(p); return {k: z[k] for k in z.files}
    T = _times(url, L); np.savez(p, **T); return T
TC.times = _cached_times
WORK = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'ffi-ephem')
H = 5; SZ = 2 * H + 1
BAD = {110: [(4360.24, 4360.31)]}   # frames with quality 0 that dim every star (15-70 ppt per camera in 30-min bins)
OUT = []
def P_(s=''): print(s, flush=True); OUT.append(s)

SHEETS = ['magnitude-review.csv', 'bright73-review.csv', 'remaining-screened-review.csv', 'bright-followup-review.csv',
          'gap-review.csv', 'appointments-review.csv', 'faint-band-review.csv', 'period-free-review.csv']


def ephemerides():
    rows = []
    for f in SHEETS:
        d = pd.read_csv(os.path.join(ROOT, f))
        idc = 'existing_review_id' if f == 'period-free-review.csv' else 'review_id'
        for _, x in d.iterrows():
            rid = x.get(idc)
            if not isinstance(rid, str): continue
            e = x.get('primary_epoch_btjd')
            if (e is None or pd.isna(e)) and 'epoch_btjd' in d: e = x.get('epoch_btjd')
            if pd.isna(e) or pd.isna(x.get('period_days')): continue
            rows.append(dict(review_id=rid, P=float(x.period_days), Perr=x.get('period_error_days'), t0=float(e), src=f))
    e = pd.DataFrame(rows).drop_duplicates('review_id', keep='first')
    h = pd.read_csv(os.path.join(ROOT, 'reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv'))
    h = h[h.adopted_epoch_btjd.notna() & h.adopted_period_days.notna() & ~h.review_id.isin(e.review_id)]
    e = pd.concat([e, pd.DataFrame(dict(review_id=h.review_id, P=h.adopted_period_days, Perr=np.nan,
                                        t0=h.adopted_epoch_btjd, src='pipeline-and-survey host-stars.csv'))])
    s = pd.read_csv(os.path.join(ROOT, 'overview/systems.csv'))
    t = pd.read_csv(os.path.join(ROOT, 'catalogue/systems-table.csv'))
    m = s.merge(e, on='review_id').merge(t[['row_id', 'tess_mag', 'primary_depth_ppt', 'primary_duration_h']],
                                         left_on='review_id', right_on='row_id', how='left')
    for c in ['tess_mag', 'primary_depth_ppt', 'primary_duration_h', 'P', 't0', 'Perr']:
        m[c] = pd.to_numeric(m[c], errors='coerce')
    return m.set_index('review_id')


def placements(x, sectors):
    out = []
    for s in sectors:
        for cam, ccd, c, r in W.locate(s, x.ra_deg, x.dec_deg):
            t0, t1 = W.span(s, cam, ccd)
            n0 = np.ceil((t0 + 0.5 - x.t0) / x.P); n1 = np.floor((t1 - 0.5 - x.t0) / x.P); k = int(max(0, n1 - n0 + 1))
            if k: out.append(dict(review_id=x.name, tier=x.tier, sector=s, cam=cam, ccd=ccd, col=c, row=r, n_pred=k,
                                  sig_t=abs((n0 + n1) / 2) * x.Perr if np.isfinite(x.Perr) else np.nan))
    return out


def coverage():
    e = ephemerides(); rows = []
    for rid, x in e.iterrows():
        for p in placements(x, range(99, 111)): rows.append(dict(sample='2026', **p))
    c26 = set(r['review_id'] for r in rows)
    rest = e[~e.index.isin(c26)]
    conf = rest[rest.tier == 'confirmed']; conf = conf.iloc[np.random.default_rng(7).permutation(len(conf))[:200]]
    for rid, x in pd.concat([rest[rest.tier == 'probable'], conf]).iterrows():
        p = pd.DataFrame(placements(x, range(1, 99)))
        if len(p): rows += [dict(sample='arch', **r) for r in p.sort_values(['n_pred', 'sector'], ascending=[False, True]).head(2).to_dict('records')]
    pd.DataFrame(rows).to_csv(os.path.join(HERE, 'ffi-coverage.csv'), index=False, float_format='%.4f')
    print(pd.DataFrame(rows).groupby(['sample', 'tier']).review_id.nunique())


def cutout(rid, s, cam, ccd, col, row):
    r0, c0 = int(round(row)) - H, int(round(col)) - H
    d = TC.cached_cutout(s, cam, ccd, r0, c0, SZ, f'r{rid}')
    t = (d['TSTART'] + d['TSTOP']) / 2; q = d.get('DQUALITY', d.get('QUALITY'))
    f = d['flux'].astype(float)
    ok = (q == 0) & np.isfinite(f).all(axis=(0, 1))
    for a, b in BAD.get(int(s), []): ok &= ~((t >= a) & (t <= b))
    f, t = f[:, :, ok], t[ok]
    yy, xx = np.mgrid[:SZ, :SZ]; r = np.hypot(yy - (row - r0), xx - (col - c0))
    return t, f - np.nanmedian(f[r >= 3.5], axis=0), r, (row - r0, col - c0)


def lightcurve(t, f, r):
    fl = f[r <= 1.6].sum(axis=0); ok = np.isfinite(fl) & (fl > 0)
    if ok.sum() < 200: return None
    t, y = t[ok], fl[ok] / np.median(fl[ok]) - 1
    b = np.floor((t - t[0]) / (30 / 1440)).astype(int); nb = np.bincount(b); k = nb > 0
    t, y = np.bincount(b, t)[k] / nb[k], np.bincount(b, y)[k] / nb[k]
    rr = y - np.median(y); m = rr < 8 * 1.4826 * np.median(np.abs(rr))
    return t[m], y[m]


def boxdepth(t, y, c, D, Wd):
    a = np.abs(t - c); inb = a < 0.4 * D; out = (a > D / 2 + 0.05) & (a < D / 2 + Wd)
    if inb.sum() < max(2, 0.4 * D * 48) or out.sum() < 6 or ((t < c) & out).sum() < 3 or ((t > c) & out).sum() < 3:
        return np.nan
    return np.polyval(np.polyfit(t[out] - c, y[out], 1), 0) - y[inb].mean()


def events(t, y, P, t0, D, sig):
    Wd = min(1.0, 0.2 * P) + 0.1
    g = np.arange(t.min() + D / 2 + Wd, t.max() - D / 2 - Wd, 0.1)
    ph = ((g - t0) / P) % 1; g = g[np.minimum(ph, 1 - ph) * P > D + Wd]
    nd = np.array([boxdepth(t, y, c, D, Wd) for c in g]); nd = nd[np.isfinite(nd)]
    if len(nd) < 10: return []
    sd = 1.4826 * np.median(np.abs(nd - np.median(nd))); out = []
    for n in range(int(np.ceil((t.min() - t0) / P)), int(np.floor((t.max() - t0) / P)) + 1):
        c = t0 + n * P; dep = boxdepth(t, y, c, D, Wd)
        if not np.isfinite(dep): continue
        span = max(3 * (sig if np.isfinite(sig) else 0), D / 2, 0.05)
        offs = np.arange(-span, span + 1e-9, min(0.02, span / 5))
        dd = np.array([boxdepth(t, y, c + o, D, Wd) for o in offs]); j = np.nanargmax(dd) if np.isfinite(dd).any() else 0
        out.append(dict(cycle=n, t_pred=c, depth=dep, sd=sd, z=dep / sd, nnoise=len(nd), best_off=offs[j], best_depth=dd[j]))
    return out


def pixels(t, f, r, rc, P, t0, D):
    Wd = min(1.0, 0.2 * P) + 0.1
    acc = np.zeros((SZ, SZ)); oo = np.zeros((SZ, SZ)); n = 0
    for k in range(int(np.floor((t.min() - t0) / P)), int(np.ceil((t.max() - t0) / P)) + 1):
        a = np.abs(t - (t0 + k * P)); i = a < 0.4 * D; o = (a > D / 2 + 0.05) & (a < D / 2 + Wd)
        if i.sum() < 3 or o.sum() < 6: continue
        out = f[:, :, o].mean(axis=2); acc += out - f[:, :, i].mean(axis=2); oo += out; n += 1
    if not n: return None
    d, oo = acc / n, oo / n
    j = np.unravel_index(np.argmax(np.where(r <= 4.5, d, -np.inf)), d.shape); tp = (int(round(rc[0])), int(round(rc[1])))
    sd = 1.4826 * np.median(np.abs(d[r > 4.5] - np.median(d[r > 4.5])))
    return dict(n_ev_pix=n, peak_dist=float(np.hypot(j[0] - rc[0], j[1] - rc[1])), peak_diff=d[j], tgt_diff=d[tp],
                peak_ratio=d[j] / max(d[tp], 1e-9), peak_snr=d[j] / sd if sd > 0 else np.nan,
                tgt_frac_ppt=1e3 * d[tp] / oo[tp], peak_frac_ppt=1e3 * d[j] / max(oo[j], 1))


def run(k, n):
    os.makedirs(WORK, exist_ok=True)
    cov = pd.read_csv(os.path.join(HERE, 'ffi-coverage.csv')); e = ephemerides()
    for i, x in cov.iterrows():
        if i % n != k: continue
        p = f'{WORK}/{x.review_id}-{x.sector}.csv'
        if os.path.exists(p): continue
        z = e.loc[x.review_id]
        D = z.primary_duration_h / 24 if np.isfinite(z.primary_duration_h) and z.primary_duration_h > 0 else 0.1 * z.P ** (1 / 3)
        D = float(np.clip(D, 1 / 24, 1.5)); base = dict(sample=x['sample'], review_id=x.review_id, tier=x.tier, sector=x.sector,
                                                        P=z.P, D=D, table_ppt=z.primary_depth_ppt, tmag=z.tess_mag, sig_t=x.sig_t)
        rows = []
        try:
            t, f, r, rc = cutout(x.review_id, x.sector, x.cam, x.ccd, x.col, x.row)
            L = lightcurve(t, f, r); px = pixels(t, f, r, rc, z.P, z.t0, D) or {}
            if L is not None: rows = [dict(base, **ev, **px) for ev in events(*L, z.P, z.t0, D, x.sig_t)]
        except Exception as ex:
            print('error', x.review_id, x.sector, ex, flush=True)
        pd.DataFrame(rows or [base]).to_csv(p, index=False, float_format='%.5f')
        print(x.review_id, x.sector, len(rows), flush=True)


def summary():
    d = pd.concat([pd.read_csv(f) for f in glob.glob(f'{WORK}/*.csv')], ignore_index=True)
    cov = pd.read_csv(os.path.join(HERE, 'ffi-coverage.csv'))
    d = d.merge(cov[['review_id', 'sector']], on=['review_id', 'sector'])           # rows of this coverage only
    d['sample'] = d['sample'].astype(str); ev = d[d.depth.notna()].copy()
    ev[['sample', 'review_id', 'tier', 'sector', 'cycle', 't_pred', 'P', 'D', 'table_ppt', 'sig_t', 'depth', 'sd', 'z',
        'best_off', 'best_depth']].to_csv(os.path.join(HERE, 'ffi-events.csv'), index=False, float_format='%.5f')
    px = ev.drop_duplicates(['review_id', 'sector'])[['sample', 'review_id', 'tier', 'sector', 'n_ev_pix', 'peak_dist',
        'peak_diff', 'tgt_diff', 'peak_ratio', 'peak_snr', 'tgt_frac_ppt', 'peak_frac_ppt']].dropna(subset=['peak_dist'])
    px.to_csv(os.path.join(HERE, 'ffi-pixels.csv'), index=False, float_format='%.4f')
    ev['w'] = 1 / ev.sd ** 2
    g = ev.groupby('review_id').apply(lambda x: pd.Series(dict(
        sample=x['sample'].iloc[0], tier=x.tier.iloc[0], n_events=len(x), n_sectors=x.sector.nunique(),
        depth_ppt=1e3 * (x.depth * x.w).sum() / x.w.sum(), err_ppt=1e3 / np.sqrt(x.w.sum()), table_ppt=x.table_ppt.iloc[0],
        median_best_off_d=np.median(x.best_off), D=x.D.iloc[0])))
    g['z'] = g.depth_ppt / g.err_ppt; g['ratio'] = g.depth_ppt / g.table_ppt; g['testable'] = g.table_ppt / g.err_ppt >= 10
    g['detected'] = g.z >= 5
    pp = px.groupby('review_id').agg(pix_sectors=('sector', 'size'), peak_dist_min=('peak_dist', 'min'),
                                     peak_ratio_med=('peak_ratio', 'median'))
    q = px.assign(off=(px.peak_dist >= 1.4) & (px.peak_ratio >= 2)).groupby('review_id').off.all()
    g = g.join(pp).join(q.rename('peak_off_target'))
    g.to_csv(os.path.join(HERE, 'ffi-stars.csv'), float_format='%.4f')
    for smp in ['2026', 'arch']:
        P_(f'sample {smp}:')
        for t in ['confirmed', 'probable']:
            x = g[(g['sample'] == smp) & (g.tier == t)]; ok = x[x.testable]
            P_(f'  {t}: {len(x)} with measured events; {len(ok)} testable; eclipse at the predicted time (z >= 5) in '
               f'{ok.detected.sum()} ({ok.detected.mean():.0%}); FFI/table depth median {ok.ratio.median():.2f} '
               f'(16-84%: {ok.ratio.quantile(.16):.2f}-{ok.ratio.quantile(.84):.2f})')
            if smp == '2026': P_(f'    not detected: ' + ' '.join(f'{i} (z {r.z:.1f})' for i, r in ok[~ok.detected].iterrows()))
            y = x[x.detected & x.pix_sectors.notna()]
            P_(f'    pixels: {len(y)} detected stars with a difference image; peak off the target in every sector: '
               f'{int(y.peak_off_target.sum())} ' + ' '.join(y[y.peak_off_target.astype(bool)].index))
    open(os.path.join(HERE, 'ffi-ephemeris-test-output.txt'), 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'coverage': coverage()
    elif a == 'run': run(int(sys.argv[2]), int(sys.argv[3]))
    else: summary()
