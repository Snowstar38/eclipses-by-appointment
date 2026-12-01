"""The 28 catalogued main-search targets whose catalogue epochs Gaia's errors cannot place (verdict `unresolvable` in
yield/catalogue-check.csv): fold every TESS light curve on Gaia's period and ask whether an eclipse sits at Gaia's
conjunctions, and whether the catalogue epoch is one.
Light curves: SPOC 2-min, TESS-SPOC and QLP from MAST's public AWS bucket (stpubdata), one product per sector
(SPOC > TESS-SPOC > QLP), cached in ~/.cache/eba-tess. Each is flattened with a 2-d running median. For four box
durations (0.1-0.6 d) a box is slid over 2000 phases; z is the box depth over its point error, standardised
against all phases (median and MAD), as the main search's window statistic is. The period is
stepped over Gaia's +-3 sigma (fold drift <= 0.05 d over the TESS baseline); the same search centred on 40 trial
periods within 0.8-1.25 P (p_trial) says whether the result is special to Gaia's period.
An eclipse at Gaia's period needs p_trial <= 0.05, z >= 8 and a steady depth (at least 3, and 75%, of the events
whose points span 70% of the box reach half the median depth). Needs numpy, pandas, astropy. Run from the repository root; writes
yield/tess-gaia-fold.csv (print to yield/tess-gaia-fold-output.txt)."""
import os, re, sys, urllib.request, concurrent.futures as cf
import numpy as np, pandas as pd
from types import SimpleNamespace
from astropy.io import fits

B = 'https://stpubdata.s3.amazonaws.com/'
CACHE = os.path.expanduser('~/.cache/eba-tess')
ROWS = 'reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv'
CHK = 'reviews/duet-findings/yield/catalogue-check.csv'
CAT = 'reviews/duet-findings/yield/catalogue-vs-gaia.csv'
DUR = [0.1, 0.2, 0.35, 0.6]


def keys(tic):
    t = f'{int(tic):016d}'; tp = f'{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/'
    pre = [p for s in range(1, 101) for p in (f'tess/public/tid/s{s:04d}/{tp}', f'mast/hlsp/tess-spoc/s{s:04d}/target/{tp}', f'mast/hlsp/qlp/s{s:04d}/{tp}')]
    def ls(p):
        for _ in range(3):
            try:
                x = urllib.request.urlopen(B + '?list-type=2&prefix=' + p, timeout=40).read().decode()
                return [k for k in re.findall(r'<Key>([^<]+)</Key>', x) if k.endswith('lc.fits') or k.endswith('llc.fits')]
            except Exception:
                pass
        return []
    with cf.ThreadPoolExecutor(24) as ex:
        return [k for r in ex.map(ls, pre) for k in r]


def sector(k):
    return int(re.search(r'/s(\d{4})/', k).group(1))


def rank(k):
    return 0 if k.startswith('tess/public/tid') else (1 if 'tess-spoc' in k else 2)


def load(k):
    os.makedirs(CACHE, exist_ok=True); f = os.path.join(CACHE, k.split('/')[-1])
    if not os.path.exists(f):
        urllib.request.urlretrieve(B + k, f + '.part'); os.rename(f + '.part', f)
    d = fits.open(f)[1].data
    names = d.columns.names
    # QLP: SAP_FLUX. Its detrended KSPSAP_FLUX/DET_FLUX removes eclipses longer than a few hours in some sectors
    # (host-table/r1643_depth.py); the 2-d running median below does the detrending here.
    col = 'SAP_FLUX' if 'qlp' in k else 'PDCSAP_FLUX'
    t, fl = d['TIME'], d[col]
    m = np.isfinite(t) & np.isfinite(fl) & (d['QUALITY'] == 0)
    t, fl = np.array(t[m], float), np.array(fl[m], float)
    if 'tess/public/tid' in k and len(t) > 0:            # bin 2-min data to 10 min
        b = np.floor((t - t[0]) / (10 / 1440)).astype(int); n = np.bincount(b)
        ok = n > 0; t = (np.bincount(b, t)[ok] / n[ok]); fl = (np.bincount(b, fl)[ok] / n[ok])
    if len(t) < 50:
        return None
    fl = fl / np.median(fl)
    trend = np.array([np.median(fl[np.abs(t - x) < 1.0]) for x in t])
    return t, fl / trend - 1


def conj(P, e, w, tp, kind):
    nu = (np.pi / 2 if kind == 'A' else 1.5 * np.pi) - w
    E = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(nu / 2), np.sqrt(1 + e) * np.cos(nu / 2))
    return tp + ((E - e * np.sin(E)) % (2 * np.pi)) / (2 * np.pi) * P


def offsets(x, t_ev, n=4000, seed=1):
    """Offset (phase units) of an event time from Gaia's conjunctions A and B, with its spread over all elements."""
    rng = np.random.default_rng(seed); ee = lambda v: v if np.isfinite(v) else 0.0
    P = x.period + x.period_error * rng.standard_normal(n)
    e = np.clip(x.eccentricity + ee(x.eccentricity_error) * rng.standard_normal(n), 0, 0.95)
    w = np.radians(x.arg_periastron + ee(x.arg_periastron_error) * rng.standard_normal(n))
    tp = x.t_periastron + 389 + x.t_periastron_error * rng.standard_normal(n)
    out = {}
    for k in 'AB':
        d0 = ((t_ev - conj(x.period, x.eccentricity, np.radians(x.arg_periastron), x.t_periastron + 389, k)) / x.period + 0.5) % 1 - 0.5
        d = ((t_ev - conj(P, e, w, tp, k)) / P + 0.5) % 1 - 0.5
        out[k] = (d0, np.std((d - d0 + 0.5) % 1 - 0.5))
    return out


def scan(t, y, P, nb=2000):
    """Box search on phase-binned sums (cumulative sums over a doubled phase axis)."""
    ph = (t / P) % 1; sig = 1.4826 * np.median(np.abs(y - np.median(y)))
    b = np.minimum((ph * nb).astype(int), nb - 1)
    S = np.bincount(b, y, nb); N = np.bincount(b, None, nb).astype(float)
    cS = np.r_[0, np.cumsum(np.r_[S, S])]; cN = np.r_[0, np.cumsum(np.r_[N, N])]
    grid = np.arange(nb) / nb; best = None; prof = {}
    for D in DUR:
        w = max(1, int(round(D / P * nb))); i0 = (np.arange(nb) - w // 2) % nb
        s_, n_ = cS[i0 + w] - cS[i0], cN[i0 + w] - cN[i0]
        ok = n_ >= 8; dep = np.where(ok, -s_ / np.maximum(n_, 1), np.nan); zr = np.where(ok, dep / (sig / np.sqrt(np.maximum(n_, 1))), np.nan)
        if np.sum(np.isfinite(zr)) < 10: continue
        med = np.nanmedian(zr); mad = 1.4826 * np.nanmedian(np.abs(zr - med))
        z = (zr - med) / mad; prof[D] = (z, dep)
        i = np.nanargmax(z)
        if best is None or z[i] > best[0]:
            best = (z[i], grid[i], D, dep[i])
    if best is None: best = (-np.inf, np.nan, DUR[0], np.nan)
    return best, prof, sig


def pscan(t, y, P0, dP, nsig=3.0, step=0.5):
    """Best box over periods P0 +- nsig dP, stepped so the fold drifts by at most step x 0.1 d over the baseline."""
    T = np.ptp(t); h = max(nsig * dP, 1e-6); st = step * 0.1 * P0 / T
    Ps = np.arange(P0 - h, P0 + h + st / 2, st) if h > st else np.array([P0])
    best = None
    for Q in Ps:
        r = scan(t, y, Q)
        if best is None or r[0][0] > best[0][0]:
            best = (r[0], r[1], r[2], Q)
    return best, len(Ps)


def specificity(t, y, P, dP, n=40, seed=2):
    """The same period-range search centred on n trial periods within 0.8-1.25 P (none within 1% of P)."""
    rng = np.random.default_rng(seed); zs = []
    while len(zs) < n:
        Q = P * np.exp(rng.uniform(np.log(0.8), np.log(1.25)))
        if abs(Q / P - 1) < 0.01:
            continue
        zs.append(pscan(t, y, Q, dP * Q / P)[0][0][0])
    return np.array(zs)


def second(prof, P, ph1, D1):
    """Strongest box at least 3 durations of phase away from the first."""
    best = None
    for D, (z, dep) in prof.items():
        g = np.arange(len(z)) / len(z); far = np.abs((g - ph1 + 0.5) % 1 - 0.5) > 1.5 * (D + D1) / P
        if (far & np.isfinite(z)).any():
            i = np.nanargmax(np.where(far, z, -np.inf))
            if best is None or z[i] > best[0]:
                best = (z[i], g[i], D, dep[i])
    return best


def events(t, P, ph, D):
    n = np.round((t / P) - ph); tc = (n + ph) * P
    return len(np.unique(n[np.abs(t - tc) < D / 2]))


def event_depths(t, y, P, ph, D):
    """Depth of each event whose points span at least 70% of the box."""
    n = np.round((t / P) - ph); m = np.abs(t - (n + ph) * P) < D / 2; out = []
    for c in np.unique(n[m]):
        k = m & (n == c)
        if np.ptp(t[k]) >= 0.7 * D:
            out.append(-np.mean(y[k]))
    return np.array(out)


def main():
    chk = pd.read_csv(CHK, dtype={'tic': str}); u = chk
    g = pd.read_csv(ROWS, dtype={'tic': str}).drop_duplicates('tic').set_index('tic')
    cat = pd.read_csv(CAT, dtype={'tic': str})
    with cf.ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as ex:
        rows = list(ex.map(one, [(SimpleNamespace(**r._asdict()), g.loc[r.tic], cat[cat.tic == r.tic]) for r in u.itertuples()]))
    out = pd.DataFrame(rows)
    out.to_csv('reviews/duet-findings/yield/tess-gaia-fold.csv', index=False)
    return out


def one(args):
    r, x, c = args; P = x.period
    if True:   # one target
        ks = sorted(keys(r.tic), key=lambda k: (sector(k), rank(k)))
        use = {}
        for k in ks:
            use.setdefault(sector(k), k)
        parts = [load(k) for k in use.values()]
        parts = [p for p in parts if p is not None]
        if not parts:
            return dict(tic=r.tic, verdict=r.verdict, band=r.band, solution=r.solution, P_gaia=P, ecc=x.eccentricity, sectors=0, gaia_period_eclipse=False)
        t = np.concatenate([p[0] for p in parts]); y = np.concatenate([p[1] for p in parts])
        ((z1, ph1, D1, d1), prof, sig, Pb), nP = pscan(t, y, P, x.period_error)
        if not np.isfinite(z1):   # too few points in phase for any box
            return dict(tic=r.tic, verdict=r.verdict, band=r.band, solution=r.solution, P_gaia=P, ecc=x.eccentricity, sectors=len(parts), gaia_period_eclipse=False)
        zt = specificity(t, y, P, x.period_error)
        P = Pb
        s2 = second(prof, P, ph1, D1)
        t1 = (np.round(t.mean() / P - ph1) + ph1) * P
        o1 = offsets(x, t1)
        o2 = offsets(x, (np.round(t.mean() / P - s2[1]) + s2[1]) * P) if s2 else None
        dd = event_depths(t, y, P, ph1, D1); steady = int(np.sum(dd > 0.5 * np.median(dd)))
        cphase = [((ct / P) - ph1 + 0.5) % 1 - 0.5 for ct in c.t0_cat.dropna()]
        res = (dict(tic=r.tic, verdict=r.verdict, band=r.band, solution=r.solution, P_gaia=round(x.period, 5), P_gaia_err=round(x.period_error, 5), P_fold=round(P, 5), dP_sigma=round((P - x.period) / x.period_error, 2), n_periods=nP, ecc=round(x.eccentricity, 3),
                         ecc_err=round(x.eccentricity_error, 3) if np.isfinite(x.eccentricity_error) else np.nan,
                         sectors=len(parts), sectors_list=' '.join(str(s) for s in use), rms_ppt=round(1e3 * sig, 2),
                         z1=round(z1, 1), z_trial_median=round(np.median(zt), 1), z_trial_90=round(np.percentile(zt, 90), 1), p_trial=round((np.sum(zt >= z1) + 1) / (len(zt) + 1), 3), phase1=ph1, dur1_d=D1, depth1_ppt=round(1e3 * d1, 2), events1=events(t, P, ph1, D1), full_events1=len(dd), steady_events1=steady,
                         off1_A=round(o1['A'][0], 4), off1_B=round(o1['B'][0], 4), err_A=round(o1['A'][1], 4), err_B=round(o1['B'][1], 4),
                         z2=round(s2[0], 1) if s2 else np.nan, phase2=s2[1] if s2 else np.nan, dur2_d=s2[2] if s2 else np.nan,
                         depth2_ppt=round(1e3 * s2[3], 2) if s2 else np.nan, events2=events(t, P, s2[1], s2[2]) if s2 else 0,
                         off2_A=round(o2['A'][0], 4) if o2 else np.nan, off2_B=round(o2['B'][0], 4) if o2 else np.nan,
                         window_z=r.z, cat_phase_from_eclipse1=' '.join(f'{v:+.3f}' for v in cphase)))
        res['gaia_period_eclipse'] = bool(res['p_trial'] <= 0.05 and res['z1'] >= 8 and steady >= 3 and steady >= 0.75 * len(dd))
        print(r.tic, 'done', flush=True, file=sys.stderr)
        return res


if __name__ == '__main__':
    o = main()
    pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
    print(o.drop(columns=['sectors_list', 'cat_phase_from_eclipse1']).to_string(index=False))
    e = o[o.gaia_period_eclipse]
    print(f'\neclipse at Gaia\'s period (p_trial <= 0.05, z >= 8, >= 3 and >= 75% of well-covered events at least half the median depth): '
          f'{len(e)} of {len(o)}')
    for r in e.itertuples():
        k = 'A' if abs(r.off1_A) / r.err_A < abs(r.off1_B) / r.err_B else 'B'
        print(f'  {r.tic} {r.band} P {r.P_fold} ({r.dP_sigma:+.1f} sigma from Gaia), depth {r.depth1_ppt} ppt, {r.dur1_d} d box, '
              f'{r.steady_events1}/{r.full_events1} events; offset from conjunction {k} {getattr(r, "off1_" + k):+.3f} +- {getattr(r, "err_" + k):.3f}; '
              f'window z {r.window_z}; catalogue epochs at {r.cat_phase_from_eclipse1} in phase from it')
    for b, q in o.groupby('band'):
        print(f'  {b}: {int(q.gaia_period_eclipse.sum())} of {len(q)}')
