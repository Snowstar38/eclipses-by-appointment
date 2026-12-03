"""Eclipse times in every TESS sector for the ten accepted R systems that Gaia DR3 flags as astrometrically
perturbed (timing/gaia-ruwe-r-systems.csv with RUWE > 1.4 and a timing floor in astrometric-timing-floor-output.txt).
Light curves: SPOC 2-min, TESS-SPOC and QLP from MAST's public AWS bucket (stpubdata), every product in every
sector (cached in ~/.cache/eba-tess). Per sector the best product is used for timing (SPOC > TESS-SPOC > QLP);
the others are kept as a check on product offsets. QLP times from sectors 14-15 and 100 on are not used (their
clock is not barycentric; time_offsets.py).
Method: a BLS-style box fold over a narrow grid around the period gives a starting ephemeris; an empirical template
(median fold of the finest-cadence light curves, primary and, where it is significant, secondary; averaged over the
extra cadence of coarser light curves) is fitted to each event for a time shift, a depth
scale and a linear local baseline; errors from the chi-square curvature scaled by the event's residual scatter;
then the ephemeris is refitted and the template rebuilt (two passes). Writes timing/ruwe-all-sectors-events.csv
and timing/ruwe-all-sectors-summary.csv; print goes to timing/ruwe-all-sectors-output.txt.
Needs numpy, pandas, astropy. Run from the repository root."""
import os, re, sys, urllib.request, concurrent.futures as cf
import numpy as np, pandas as pd
from astropy.io import fits

B = 'https://stpubdata.s3.amazonaws.com/'
CACHE = os.path.expanduser('~/.cache/eba-tess')
OUT = 'reviews/duet-findings/timing/'
# review id: (TIC, starting period from the release's own measurements)
SYS = {'R113': (424249116, 3.253637069), 'R114': (229238588, 5.287442298), 'R173': (61107057, 5.27653775),
       'R225': (325787864, 1.99458364), 'R238': (240771237, 5.4961248), 'R393': (251798466, 9.06050881),
       'R423': (37531624, 6.30812866), 'R623': (165793290, 2.41025207), 'R625': (334608511, 2.59576247),
       'R630': (165992260, 9.19848012)}


def keys(tic):
    t = f'{int(tic):016d}'; tp = f'{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/'
    pre = [p for s in range(1, 111) for p in (f'tess/public/tid/s{s:04d}/{tp}', f'mast/hlsp/tess-spoc/s{s:04d}/target/{tp}',
                                              f'mast/hlsp/qlp/s{s:04d}/{tp}')]
    def ls(p):
        for _ in range(3):
            try:
                x = urllib.request.urlopen(B + '?list-type=2&prefix=' + p, timeout=40).read().decode()
                return [k for k in re.findall(r'<Key>([^<]+)</Key>', x) if k.endswith('lc.fits') or k.endswith('llc.fits')]
            except Exception:
                pass
        return []
    with cf.ThreadPoolExecutor(32) as ex:
        return [k for r in ex.map(ls, pre) for k in r if 'fast-lc' not in k]


def sector(k):
    return int(re.search(r'/s(\d{4})/', k).group(1))


def product(k):
    return 'spoc' if k.startswith('tess/public/tid') else ('tess-spoc' if 'tess-spoc' in k else 'qlp')


def load(k, raw=False):
    """raw=True takes QLP's SAP_FLUX: its detrended KSPSAP_FLUX/DET_FLUX removes eclipses longer than a few hours
    in some sectors (host-table/sparse_period_fix.py, r1785_period.py)."""
    os.makedirs(CACHE, exist_ok=True); f = os.path.join(CACHE, k.split('/')[-1])
    if not os.path.exists(f):
        for _ in range(3):
            try:
                urllib.request.urlretrieve(B + k, f + '.part'); os.rename(f + '.part', f); break
            except Exception:
                pass
    d = fits.open(f)[1].data; names = d.columns.names
    col = ('SAP_FLUX' if raw else ('KSPSAP_FLUX' if 'KSPSAP_FLUX' in names else ('DET_FLUX' if 'DET_FLUX' in names else 'SAP_FLUX'))) if 'qlp' in k else 'PDCSAP_FLUX'
    t, fl = np.array(d['TIME'], float), np.array(d[col], float)
    m = np.isfinite(t) & np.isfinite(fl) & (np.array(d['QUALITY']) == 0)
    t, fl = t[m], fl[m]
    if len(t) < 50:
        return None
    return t, fl / np.median(fl)


def flatten(t, f, P, t0, w):
    """divide by a 1.5-d running median computed with both eclipses masked"""
    ph = ((t - t0) / P + 0.5) % 1 - 0.5
    keep = np.abs(ph) > 0.75 * w / P
    out = np.empty_like(f)
    for i, x in enumerate(t):
        m = keep & (np.abs(t - x) < 0.75)
        out[i] = np.median(f[m]) if m.sum() > 10 else np.median(f[np.abs(t - x) < 0.75])
    return f / out - 1


def box_fold(t, y, P0, dPrel=4e-4, n=3000, durs=(0.06, 0.1, 0.15, 0.22)):
    best = None
    for P in P0 * (1 + np.linspace(-dPrel, dPrel, n // 10 + 1)):
        ph = (t / P) % 1
        o = np.argsort(ph); php, yy = ph[o], y[o]
        cs = np.concatenate([[0], np.cumsum(np.concatenate([yy, yy]))]); php2 = np.concatenate([php, php + 1])
        for D in durs:
            q = D / P; g = np.linspace(0, 1, 400, endpoint=False)
            a = np.searchsorted(php2, g); b = np.searchsorted(php2, g + q); cnt = b - a
            dep = -(cs[b] - cs[a]) / np.maximum(cnt, 1); s = dep * np.sqrt(cnt)
            i = np.argmax(s)
            if best is None or s[i] > best[0]:
                best = (s[i], P, (g[i] + q / 2) * P, D)
    return best[1], best[2] % best[1], best[3]


def template(ph, y, w, nb=60):
    edges = np.linspace(-1.5 * w, 1.5 * w, nb + 1); x = 0.5 * (edges[1:] + edges[:-1]); v = np.full(nb, np.nan)
    for i in range(nb):
        m = (ph >= edges[i]) & (ph < edges[i + 1])
        if m.sum() >= 5:
            v[i] = np.median(y[m])
    ok = np.isfinite(v)
    return x[ok], v[ok]


def fit_event(tt, yy, tc, tx, ty, w, kern=0.0):
    """shift, depth scale and linear baseline; the template is averaged over a box of width `kern` (the part of
    this light curve's cadence beyond the template's own); returns (time, error, n, rms) or None"""
    m = np.abs(tt - tc) < 1.5 * w
    if m.sum() < 15:
        return None
    t, y = tt[m], yy[m]
    inn = np.abs(t - tc) < 0.5 * w
    if inn.sum() < 5 or (t < tc - 0.3 * w).sum() < 3 or (t > tc + 0.3 * w).sum() < 3:
        return None
    if (t < tc - 0.55 * w).sum() < 3 or (t > tc + 0.55 * w).sum() < 3:
        return None
    sh = np.linspace(-0.25 * w, 0.25 * w, 201); chi = np.empty(len(sh))
    for j, s in enumerate(sh):
        mod = np.mean([np.interp(t - tc - s + u, tx, ty, left=0, right=0) for u in kern * np.linspace(-0.5, 0.5, 9)], axis=0)
        A = np.vstack([mod, np.ones_like(t), t - tc]).T
        c, *_ = np.linalg.lstsq(A, y, rcond=None); chi[j] = np.sum((y - A @ c) ** 2)
    j = int(np.argmin(chi))
    if j < 2 or j > len(sh) - 3:
        return None
    a, b, c0 = np.polyfit(sh[j - 2:j + 3], chi[j - 2:j + 3], 2)
    if a <= 0:
        return None
    s0 = -b / (2 * a); rms2 = chi[j] / (len(t) - 4)
    err = np.sqrt(rms2 / a)
    return tc + s0, err, len(t), np.sqrt(rms2)


def run(rid, tic, P0, sec_min=15, durs=(0.06, 0.1, 0.15, 0.22), sec_clear=False, sec_at=None):
    ks = keys(tic)
    lcs = {}
    # QLP's clock is not barycentric in sectors 14-15 and from 100 on (time_offsets.py): no QLP times from those
    ks = [k for k in ks if not (product(k) == 'qlp' and (sector(k) in (14, 15) or sector(k) >= 100))]
    for k in ks:
        try:
            r = load(k)
        except Exception:
            r = None
        if r is not None:
            lcs[(sector(k), product(k))] = r
    if not lcs:
        return None, None
    # starting ephemeris from all data, crudely flattened
    T = np.concatenate([v[0] for v in lcs.values()]); F = np.concatenate([v[1] - 1 for v in lcs.values()])
    P, t0, D = box_fold(T, F, P0, dPrel=2e-3 if rid in ('R113', 'R114', 'R173') else 2e-4, durs=durs)
    P, t0, D = box_fold(T, F, P, dPrel=2e-5, durs=(D,))
    w = 2.2 * D
    ev = []
    for it in range(3):
        data = {kk: (v[0], flatten(v[0], v[1], P, t0, w if it else 1.4 * w)) for kk, v in lcs.items()}
        allt = np.concatenate([d[0] for d in data.values()]); ally = np.concatenate([d[1] for d in data.values()])
        cad = {kk: float(np.median(np.diff(v[0]))) for kk, v in data.items()}
        # templates from the finest-cadence light curves when they cover the eclipses well, else from all
        cf = min(cad.values()); fine = [kk for kk in data if cad[kk] <= 1.5 * cf]
        ft = np.concatenate([data[kk][0] for kk in fine]); fy = np.concatenate([data[kk][1] for kk in fine])
        if (np.abs(((ft - t0) / P + 0.5) % 1 - 0.5) * P < w).sum() < 150:
            ft, fy, cf = allt, ally, max(cad.values())
        ph = ((ft - t0) / P + 0.5) % 1 - 0.5
        tx, ty = template(ph * P, fy, w)
        # secondary: deepest box away from primary
        # sec_clear: search for the secondary only where its fitting window (w either side) clears the primary
        # (w plus half the box), so that a secondary cannot lock onto the primary's wing
        lo = min(0.45, max(0.1, (w + 0.5 * D) / P + 0.005)) if sec_clear else 0.1
        phs = ((allt - t0) / P) % 1; grid = np.linspace(lo, 1 - lo, 321); depS = []
        for g in grid:
            m = np.abs(phs - g) < 0.5 * D / P; depS.append(-np.mean(ally[m]) if m.sum() > 20 else 0)
        g2 = grid[int(np.argmax(depS))] if sec_at is None else sec_at  # sec_at: a known secondary phase
        m2 = np.abs(phs - g2) < 0.5 * D / P
        noise = 1.4826 * np.median(np.abs(ally - np.median(ally)))
        snr2 = max(depS) / (noise / np.sqrt(max(m2.sum(), 1)))
        ph2 = ((ft - t0) / P - g2 + 0.5) % 1 - 0.5
        sx, sy = template(ph2 * P, fy, w)
        ev = []
        for (sec, prod), (tt, yy) in data.items():
            for kind, off, (xx, yv) in (('pri', 0.0, (tx, ty)), ('sec', g2, (sx, sy))):
                if kind == 'sec' and snr2 < sec_min:
                    continue
                n0 = np.ceil((tt.min() - t0) / P - off - 0.1); n1 = np.floor((tt.max() - t0) / P - off + 0.1)
                for n in np.arange(n0, n1 + 1):
                    tc = t0 + (n + off) * P
                    r = fit_event(tt, yy, tc, xx, yv, w, kern=np.sqrt(max(cad[(sec, prod)] ** 2 - cf ** 2, 0.0)))
                    if r is not None:
                        ev.append(dict(review_id=rid, tic=tic, sector=sec, product=prod, kind=kind, cycle=int(n),
                                       btjd=r[0], err_d=r[1], n=r[2], rms=r[3]))
        ev = pd.DataFrame(ev)
        if ev.empty:
            return None, None
        # clip outliers in O-C and refit ephemeris on best-product primaries
        best = ev.groupby('sector')['product'].agg(lambda s: sorted(s, key=['spoc', 'tess-spoc', 'qlp'].index)[0])
        ev['best'] = ev.apply(lambda r: best[r.sector] == r['product'], axis=1)
        p = ev[(ev.kind == 'pri') & ev.best]
        for _ in range(4):
            W = 1 / p.err_d ** 2; c = np.polyfit(p.cycle, p.btjd, 1, w=np.sqrt(W))
            res = p.btjd - np.polyval(c, p.cycle); z = np.abs(res) / p.err_d
            keep = z < max(5, 5 * np.median(z))
            if keep.all():
                break
            p = p[keep]
        P, t0 = c[0], c[1]
    ev['oc_min'] = (ev.btjd - (t0 + (ev.cycle + np.where(ev.kind == 'sec', g2, 0)) * P)) * 1440
    ev['err_min'] = ev.err_d * 1440
    return ev, dict(P=P, t0=t0, D=D, sec_phase=g2, sec_snr=snr2)


def sector_means(ev):
    rows = []
    for (sec, kind), g in ev[ev.best].groupby(['sector', 'kind']):
        z = g.oc_min; e = g.err_min
        med = np.median(z); good = np.abs(z - med) < 5 * max(1.4826 * np.median(np.abs(z - med)), np.median(e))
        g = g[good]; W = 1 / g.err_min ** 2
        m = np.sum(W * g.oc_min) / W.sum(); sc = np.sqrt(max(1, np.sum(W * (g.oc_min - m) ** 2) / max(len(g) - 1, 1)))
        rows.append(dict(sector=sec, kind=kind, product=g['product'].iloc[0], n=len(g), btjd=g.btjd.mean(),
                         oc_min=m, err_min=sc / np.sqrt(W.sum())))
    return pd.DataFrame(rows)


def main():
    only = sys.argv[1:] or list(SYS)
    allev, summ = [], []
    for rid in only:
        tic, P0 = SYS[rid]
        ev, eph = run(rid, tic, P0)
        if ev is None:
            print(rid, 'no light curves'); continue
        sm = sector_means(ev); allev.append(ev)
        pm = sm[sm.kind == 'pri']
        W = 1 / pm.err_min ** 2
        c1 = np.polyfit(pm.btjd, pm.oc_min, 1, w=np.sqrt(W)); chi1 = np.sum(W * (pm.oc_min - np.polyval(c1, pm.btjd)) ** 2)
        if len(pm) > 3:
            c2 = np.polyfit(pm.btjd, pm.oc_min, 2, w=np.sqrt(W)); chi2 = np.sum(W * (pm.oc_min - np.polyval(c2, pm.btjd)) ** 2)
        else:
            chi2 = np.nan
        print(f"{rid} TIC {tic}: P = {eph['P']:.8f} d, T0 = {eph['t0']:.5f} BTJD, box {eph['D']*24:.2f} h; secondary at phase "
              f"{eph['sec_phase']:.4f} (S/N {eph['sec_snr']:.0f}); {len(pm)} sectors with primaries, "
              f"{int((ev.kind=='pri').sum())} primary and {int((ev.kind=='sec').sum())} secondary event fits")
        print(f"   sector-mean primary O-C (min): " + ', '.join(f"s{int(r.sector)} {r.oc_min:+.2f}±{r.err_min:.2f}" for r in pm.itertuples()))
        sec = sm[sm.kind == 'sec']
        if len(sec):
            print(f"   secondary - primary (min):     " + ', '.join(
                f"s{int(r.sector)} {r.oc_min - pm.set_index('sector').oc_min.get(r.sector, np.nan):+.2f}" for r in sec.itertuples()))
        print(f"   linear chi2 {chi1:.1f} / {len(pm)-2} dof, quadratic chi2 {chi2:.1f}; range {pm.oc_min.max()-pm.oc_min.min():.2f} min")
        # product cross-check
        g = ev[ev.kind == 'pri'].groupby(['sector', 'product']).oc_min.median().unstack()
        if g.shape[1] > 1:
            for a in g.columns:
                for b in g.columns:
                    if a < b:
                        d = (g[a] - g[b]).dropna()
                        if len(d):
                            print(f"   {a} - {b}: median {d.median():+.2f} min over {len(d)} sectors")
        s = sm.copy(); s.insert(0, 'review_id', rid); summ.append(s)
    if allev and not sys.argv[1:]:
        pd.concat(allev).round(7).to_csv(OUT + 'ruwe-all-sectors-events.csv', index=False)
        pd.concat(summ).round(5).to_csv(OUT + 'ruwe-all-sectors-summary.csv', index=False)


if __name__ == '__main__':
    main()
