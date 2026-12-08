"""The period-free review's uncounted PLAUSIBLE and PROBABLE leads (period-free-review.csv, not ACCEPTED_ADDITION) at Gaia's
conjunctions in the 2026 TESS full-frame images (sectors 99-110), which no review has read.

For each lead with a Gaia SB orbit in the main-search rows: conjunction times A (nu = pi/2 - omega) and B (3 pi/2 - omega)
from t_periastron + 389.0; a window of +-max(1.5 d, 2 hypot(P / (pi significance), n sigma_P)), at most P/4, about each
predicted time in sectors 99-110. Light: FFI-cube aperture photometry as in leads_ffi_test.py (15 x 15 px, radius 1.6 px,
background beyond 5 px, quality 0, 30-min bins). In each window a box (durations 0.25, 0.5, 1, 2 d, at most P/8; centres
every 0.05 d) on a linear baseline over +-(D/2 + 1.5 d), at least 60% of the box and of each side covered; its noise is the
robust spread (1.4826 MAD) of the same box at every position in the sector outside both windows, and z = depth / spread.
The best box per window is kept. Leads with z >= 5 in a window are printed with the binned light curve about the box for
reading by eye; the rest are listed by their best z.

Run from the repository root: python3 reviews/duet-findings/yield/plausible_ffi_2026.py
Needs numpy, pandas, astropy, tess-point; network (FFI cube byte ranges from MAST's public bucket).
Writes plausible-ffi-2026.csv and plausible-ffi-2026-output.txt."""
import os, sys, warnings
import numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from tess_stars2px import tess_stars2px_function_entry as s2p
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/yield/'
sys.path.insert(0, os.path.join(HERE, '..', 'novelty')); import tess_cube as TC
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
ROWS = 'reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv'


def leads():
    d = pd.read_csv('period-free-review.csv')
    d = d[d.physical_verdict.isin(['PLAUSIBLE', 'PROBABLE']) & (d.proposal_disposition != 'ACCEPTED_ADDITION')]
    g = pd.read_csv(ROWS).set_index('tic')
    out = []
    for x in d.itertuples():
        if x.tic not in g.index: continue
        r = g.loc[x.tic]
        if isinstance(r, pd.DataFrame): r = r.iloc[0]
        if not np.isfinite(r.t_periastron): continue
        o = s2p(int(x.tic), r.ra, r.dec)
        secs = [(int(s), int(c), int(k), float(cl), float(rw)) for s, c, k, cl, rw in zip(o[3], o[4], o[5], o[6], o[7]) if 98 < s <= 110]
        if secs: out.append((x.sample_id, int(x.tic), x.physical_verdict, r, secs))
    return out


def fetch(job):
    tic, (s, cam, ccd, col, row) = job
    try: TC.cached_cutout(s, cam, ccd, int(round(row)) - 8, int(round(col)) - 8, 15, f'tic{tic}'); return True
    except Exception: return False


def lc(tic, s, cam, ccd, col, row):
    try: d = TC.cached_cutout(s, cam, ccd, int(round(row)) - 8, int(round(col)) - 8, 15, f'tic{tic}')
    except Exception: return None
    f = d['flux']; yc, xc = 7 + (row - round(row)), 7 + (col - round(col))
    yy, xx = np.mgrid[:15, :15]; rr = np.hypot(yy - yc, xx - xc); ap = rr <= 1.6; bk = rr >= 5
    bkg = np.nanmedian(f[bk], axis=0); fl = np.nansum(f[ap] - bkg, axis=0)
    t = (d['TSTART'] + d['TSTOP'])/2; q = d['DQUALITY'] if 'DQUALITY' in d else d['QUALITY']
    ok = (q == 0) & np.isfinite(fl) & (fl > 0)
    if ok.sum() < 200: return None
    t, y = t[ok], fl[ok]/np.median(fl[ok]) - 1
    b = np.floor((t - t[0])/(30/1440)).astype(int); nb = np.bincount(b); k = nb > 0
    return np.bincount(b, t)[k]/nb[k], np.bincount(b, y)[k]/nb[k]


def box(t, y, c, D):
    sel = np.abs(t - c) < D/2 + 1.5; tt, yy = t[sel], y[sel]; x = tt - c; inb = np.abs(x) < D/2
    if inb.sum() < 0.6*48*D or (x < -D/2).sum() < 0.6*48*1.5 or (x > D/2).sum() < 0.6*48*1.5: return np.nan
    A = np.vstack([np.ones_like(x), x, -inb.astype(float)]).T
    return np.linalg.lstsq(A, yy, rcond=None)[0][2]


def t_of_nu(r, nu):
    e = r.eccentricity; E = 2*np.arctan(np.sqrt((1 - e)/(1 + e))*np.tan(nu/2))
    return r.t_periastron + 389.0 + (E - e*np.sin(E))/(2*np.pi)*r.period


def main():
    L = leads(); P_(f'{len(L)} uncounted PLAUSIBLE/PROBABLE leads with Gaia orbits and sectors 99-110')
    jobs = [(tic, sc) for _, tic, _, _, secs in L for sc in secs]
    with ThreadPoolExecutor(8) as ex: got = list(ex.map(fetch, jobs))
    P_(f'{sum(got)} of {len(jobs)} cutouts read')
    rows = []
    for sid, tic, verdict, r, secs in L:
        P = r.period; w = np.radians(r.arg_periastron)
        cen = {'A': t_of_nu(r, np.pi/2 - w), 'B': t_of_nu(r, 3*np.pi/2 - w)}
        Ds = [D for D in (0.25, 0.5, 1.0, 2.0) if D <= P/8]
        for s, cam, ccd, col, row in secs:
            z = lc(tic, s, cam, ccd, col, row)
            if z is None: continue
            t, y = z
            wins = []
            for k, c0 in cen.items():
                for n in range(int((t.min() - c0)//P) - 1, int((t.max() - c0)//P) + 2):
                    c = c0 + n*P; nn = abs(round((c - cen['A'])/P))
                    hw = min(max(1.5, 2*np.hypot(P/(np.pi*r.significance), nn*r.period_error)), P/4)
                    if c + hw > t.min() and c - hw < t.max(): wins.append((k, c, hw))
            if not wins: continue
            def inwin(c): return any(abs(c - cw) < hw + 1 for _, cw, hw in wins)
            for D in Ds:
                grid = np.arange(t.min() + D/2 + 1.5, t.max() - D/2 - 1.5, 0.05)
                if len(grid) == 0: continue
                dep = np.array([box(t, y, c, D) for c in grid])
                ref = dep[np.isfinite(dep) & ~np.array([inwin(c) for c in grid])]
                if len(ref) < 30: continue
                sd = 1.4826*np.median(np.abs(ref - np.median(ref)))
                for k, cw, hw in wins:
                    m = np.isfinite(dep) & (np.abs(grid - cw) <= hw)
                    if not m.any(): continue
                    j = np.argmax(np.where(m, dep, -np.inf))
                    rows.append(dict(sample_id=sid, tic=tic, verdict=verdict, P=P, e=r.eccentricity, sig=r.significance, sector=s, kind=k,
                                     t_pred=cw, hw=hw, D=D, t_box=grid[j], depth=1e3*dep[j], sd=1e3*sd, z=dep[j]/sd,
                                     frac_ref_deeper=float(np.mean(ref >= dep[j]))))
    df = pd.DataFrame(rows)
    df = df.sort_values('z', ascending=False).drop_duplicates(['tic', 'sector', 'kind', 't_pred'])
    df.to_csv(HERE + 'plausible-ffi-2026.csv', index=False, float_format='%.4f')
    summary(df)


def summary(df=None):
    if df is None: df = pd.read_csv(HERE + 'plausible-ffi-2026.csv')
    best = df.sort_values('z', ascending=False)
    P_(f'{best.tic.nunique()} leads with a covered window; windows with z >= 5: {int((best.z >= 5).sum())} in {best[best.z >= 5].tic.nunique()} leads')
    for x in best[best.z >= 5].itertuples():
        P_(f'  {x.sample_id} TIC {x.tic} ({x.verdict}) s{x.sector} {x.kind}: box {x.D:.2f} d at {x.t_box:.2f} ({x.t_box - x.t_pred:+.2f} d of {x.hw:.1f}), '
           f'{x.depth:.1f} ppt, z {x.z:.1f}, reference boxes as deep {x.frac_ref_deeper:.3f}')
    open(HERE + 'plausible-ffi-2026-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    summary() if sys.argv[1:] == ['summary'] else main()
