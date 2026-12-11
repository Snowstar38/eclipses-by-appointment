"""The faint giants' ZTF eclipses (giant-eclipsers.csv, giant-eclipse-fits.csv) in TESS's QLP photometry.
TIC ids by position from the TIC HATS catalogue on MAST's bucket (nearest within 3"; giant-tess-tic.csv), sectors from
tess-point, QLP light curves (SAP_FLUX, QUALITY 0) up to sector 98 from MAST's bucket (cached in ~/.cache/eba-qlp).
Each conjunction's events inside a sector, on the ZTF fit's mid-times and DR4's period, are fitted with the ZTF model's
own shape for the TESS band (giant_eclipse_fit.model; the companion's surface brightness from the geometric mean of
its g and r temperatures against the giant's, blackbody at 800 nm; giant limb darkening u = (0.45, 0.20)) times a free
depth scale, shifted in time by a free offset within +-max(0.3 d, 0.3 T14), on a straight-line baseline over
+-2.5 T14. An event counts when the light curve covers half its T14 and both sides of it. Scale 1 is the depth the
ZTF fit predicts in TESS; QLP's SAP aperture takes neighbours' light, which lowers it. The period from the ZTF and
TESS mid-times together (weighted least squares on cycle numbers) is set against DR4's.
Fits used: the clean ones of giant_companions.py (k and a/R1 to 20%) and the rest, flagged.
Run from the repository root (numpy, pandas, scipy, astropy, astropy-healpix, pyarrow, fsspec, tess-point):
  python3 reviews/duet-findings/faint-giants/giant_tess.py
Writes giant-tess-tic.csv, giant-tess-events.csv, giant-tess.csv and giant-tess-output.txt here."""
import os, io, sys, importlib.util, urllib.request, concurrent.futures as cf, numpy as np, pandas as pd, warnings
from scipy.optimize import least_squares
warnings.filterwarnings('ignore')
HERE = 'reviews/duet-findings/faint-giants/'
spec = importlib.util.spec_from_file_location('gf', HERE + 'giant_eclipse_fit.py')
gf = importlib.util.module_from_spec(spec); spec.loader.exec_module(gf)
BK = 'https://stpubdata.s3.amazonaws.com/'
CACHE = os.path.expanduser('~/.cache/eba-qlp'); os.makedirs(CACHE, exist_ok=True)
OUT = []
def P_(s=''): print(s, flush=True); OUT.append(str(s))


def tic_ids(E, fn=None):
    fn = fn or HERE + 'giant-tess-tic.csv'
    if os.path.exists(fn):
        t = pd.read_csv(fn)
        if set(E.source_id) <= set(t.source_id): return t
    import fsspec, pyarrow.parquet as pq
    from astropy_healpix import HEALPix; import astropy.units as u
    B = BK + 'tess/public/hats/tic/tic/'
    Pi = pd.read_csv(io.StringIO(urllib.request.urlopen(B + 'partition_info.csv').read().decode())); parts = set(zip(Pi.Norder, Pi.Npix))
    fs = fsspec.filesystem('https'); out = []
    for r in E.itertuples():
        for k in range(12):
            pix = int(HEALPix(nside=2 ** k, order='nested').lonlat_to_healpix(r.ra * u.deg, r.dec * u.deg))
            if (k, pix) in parts: break
        with fs.open(f'{B}dataset/Norder={k}/Dir={pix // 10000 * 10000}/Npix={pix}.parquet', block_size=2 ** 20) as fh:
            pf = pq.ParquetFile(fh); names = [pf.metadata.row_group(0).column(j).path_in_schema for j in range(pf.metadata.num_columns)]
            dd = 3 / 3600; dr = dd / np.cos(np.radians(r.dec)); best = None
            for g in range(pf.num_row_groups):
                st = pf.metadata.row_group(g); ok = True
                for col, lo, hi in (('ra', r.ra - dr, r.ra + dr), ('dec', r.dec - dd, r.dec + dd)):
                    s = st.column(names.index(col)).statistics
                    if s is not None and s.has_min_max and (s.max < lo or s.min > hi): ok = False
                if not ok: continue
                t = pf.read_row_group(g, columns=['ID', 'ra', 'dec', 'GAIA', 'Tmag']).to_pandas()
                m = t[(abs(t.dec - r.dec) < dd) & (abs(t.ra - r.ra) < dr)].copy()
                if len(m):
                    m['sep'] = 3600 * np.hypot((m.ra - r.ra) * np.cos(np.radians(r.dec)), m.dec - r.dec)
                    x = m.sort_values('sep').iloc[0]
                    if best is None or x.sep < best[1]: best = (int(x.ID), x.sep, x.Tmag, x.GAIA)
        if best: out.append(dict(source_id=r.source_id, tic=best[0], sep_arcsec=round(best[1], 3), Tmag=best[2], tic_gaia=best[3]))
    t = pd.DataFrame(out); t.to_csv(fn, index=False); return t


def sectors(r):
    from tess_stars2px import tess_stars2px_function_entry as t2p
    res = t2p(r.source_id, r.ra, r.dec)
    return sorted(int(s) for s in res[3] if s <= 98)


def qlp(tic, s):
    t16 = f'{int(tic):016d}'; name = f'hlsp_qlp_tess_ffi_s{s:04d}-{t16}_tess_v01_llc.fits'
    p = os.path.join(CACHE, name)
    if not os.path.exists(p):
        u = f'{BK}mast/hlsp/qlp/s{s:04d}/{t16[0:4]}/{t16[4:8]}/{t16[8:12]}/{t16[12:16]}/{name}'
        try: urllib.request.urlretrieve(u, p)
        except Exception: open(p + '.missing', 'w').close(); return None
    from astropy.io import fits
    with fits.open(p) as h:
        d = h[1].data; t = np.array(d['TIME'], float); f = np.array(d['SAP_FLUX'], float); q = np.array(d['QUALITY'])
    m = (q == 0) & np.isfinite(t) & np.isfinite(f) & (f > 0)
    return t[m], f[m] / np.median(f[m])


UT = (0.45, 0.20)


def one_event(aR, b0, k, J, kind, tc, t, P, e, w):
    """One eclipse of giant_eclipse_fit's model in the TESS band (relative flux minus 1)."""
    b, rsep, vfac = gf.geometry(aR, b0, e, w, kind)
    z = np.hypot(b, 2 * np.pi * aR * vfac / P * (t - tc)); L2 = J * k ** 2
    if kind == 'A': return -gf.ld_depth(z, k, UT) / (1 + L2)
    return -L2 * gf.overlap(z, k) / (1 + L2)


def t14(fit):
    b, rsep, vfac = gf.geometry(fit.aR, fit.b0, fit.e, fit.w, 'B')
    v = 2 * np.pi * fit.aR * vfac / fit.P
    return 2 * np.sqrt(max((1 + fit.k) ** 2 - b ** 2, 0.01)) / v


def main():
    T = pd.read_csv(HERE + 'giant-targets.csv').set_index('source_id')
    E = pd.read_csv(HERE + 'giant-eclipsers.csv'); F = pd.read_csv(HERE + 'giant-eclipse-fits.csv').set_index('source_id')
    tic = tic_ids(E).set_index('source_id')
    P_(f'eclipsers {len(E)}; TIC matches {len(tic)} (separation median {tic.sep_arcsec.median():.2f}", max {tic.sep_arcsec.max():.2f}"; '
       f'Tmag {tic.Tmag.min():.2f}-{tic.Tmag.max():.2f})')
    jobs = []
    for r in E.itertuples():
        if r.source_id not in tic.index or r.source_id not in F.index: continue
        for s in sectors(r): jobs.append((r.source_id, int(tic.loc[r.source_id, 'tic']), s))
    with cf.ThreadPoolExecutor(12) as ex: lcs = list(ex.map(lambda j: qlp(j[1], j[2]), jobs))
    LC = {}
    for (sid, _, s), lc in zip(jobs, lcs):
        if lc is not None: LC.setdefault(sid, []).append((s, lc))
    P_(f'sectors up to 98 on the stars: {len(jobs)}; QLP light curves found: {sum(len(v) for v in LC.values())} for {len(LC)} stars')
    EV = []; ST = []
    for sid, lst in LC.items():
        fr = F.loc[sid]; tr = T.loc[sid]
        if not np.isfinite(fr.aR): continue
        e = fr.e; w = tr.arg_periastron if np.isfinite(tr.arg_periastron) else 90.0
        fit = pd.Series(dict(aR=fr.aR, b0=fr.b0, k=fr.k, e=e, w=w, P=fr.P))
        T2 = np.sqrt(fr.T2_g * fr.T2_r) if np.isfinite(fr.T2_g * fr.T2_r) else 6000.0
        Jt = gf.bb(800e-9, T2) / gf.bb(800e-9, fr.T1)
        dur = t14(fit); hw = 2.5 * dur; smax = max(0.3, 0.3 * dur)
        clean = (fr.k_err / fr.k < 0.2) and (fr.aR_err / fr.aR < 0.2)
        for s, (t, f) in lst:
            for kind, tc0 in (('A', fr.tA), ('B', fr.tB)):
                n0 = np.ceil((t.min() - tc0) / fr.P); n1 = np.floor((t.max() - tc0) / fr.P)
                for n in np.arange(n0 - 1, n1 + 2):
                    tc = tc0 + n * fr.P
                    m = np.abs(t - tc) < hw
                    if m.sum() < 30: continue
                    tt, ff = t[m], f[m]
                    inn = np.abs(tt - tc) < dur / 2
                    span = (tt[inn].max() - tt[inn].min()) if inn.sum() > 2 else 0
                    if span < 0.5 * dur or (tt < tc - dur / 2).sum() < 10 or (tt > tc + dur / 2).sum() < 10: continue
                    band = np.full(len(tt), 't')
                    def mod(p):
                        sc, sh, c0, c1 = p
                        return c0 + c1 * (tt - tc) + sc * one_event(fr.aR, fr.b0, fr.k, Jt, kind, tc + sh, tt, fr.P, e, w)
                    sig = 1.4826 * np.median(np.abs(np.diff(ff))) / np.sqrt(2)
                    best = None
                    for sh0 in (-smax / 2, 0.0, smax / 2):
                        res = least_squares(lambda p: (ff - 1 - mod(p)) / sig, [1.0, sh0, 0.0, 0.0], bounds=([-5, -smax, -1, -1], [5, smax, 1, 1]))
                        if best is None or res.cost < best.cost: best = res
                    rr = (ff - 1 - mod(best.x)) / sig; s2 = max(np.mean(rr ** 2), 1.0)
                    try: cov = np.linalg.pinv(best.jac.T @ best.jac) * s2; er = np.sqrt(np.diag(cov))
                    except Exception: er = [np.nan] * 4
                    pred = -np.min(mod([1.0, best.x[1], 0, 0]))
                    EV.append(dict(source_id=sid, sector=s, kind=kind, cycle=int(n), t_pred=tc, scale=best.x[0], scale_err=er[0],
                                   shift_d=best.x[1], shift_err=er[1], pred_depth=pred, npts=int(m.sum()), clean=clean))
    EV = pd.DataFrame(EV); EV.to_csv(HERE + 'giant-tess-events.csv', index=False, float_format='%.6g')
    P_(f'covered events: {len(EV)} ({(EV.kind == "A").sum()} at A, {(EV.kind == "B").sum()} at B) on {EV.source_id.nunique()} stars')
    for sid, g in EV.groupby('source_id'):
        fr = F.loc[sid]; row = dict(source_id=sid, clean=bool(g.clean.iloc[0]), n_events=len(g))
        for k in 'AB':
            h = g[(g.kind == k) & np.isfinite(g.scale_err) & (g.scale_err > 0)]
            if len(h):
                wt = 1 / h.scale_err ** 2; row[f'{k}_n'] = len(h); row[f'{k}_scale'] = (h.scale * wt).sum() / wt.sum(); row[f'{k}_scale_err'] = wt.sum() ** -0.5
                row[f'{k}_pred_depth'] = h.pred_depth.median()
        # period from ZTF mid-times and TESS event times (B and A each referred to their own ZTF time)
        cyc, tim, err = [], [], []
        for k, tz, ez in (('A', fr.tA, fr.tA_err), ('B', fr.tB, fr.tB_err)):
            h = g[(g.kind == k) & np.isfinite(g.shift_err) & (g.shift_err > 0) & (g.scale > 3 * g.scale_err)]
            if np.isfinite(ez) and ez > 0 and len(h):
                cyc += [0] + list(h.cycle); tim += [0.0] + list(h.t_pred + h.shift_d - tz - h.cycle * fr.P); err += [ez] + list(h.shift_err)
        if len(set(cyc)) >= 2:
            X = np.array(cyc, float); y = np.array(tim); wv = 1 / np.array(err) ** 2
            A = np.column_stack([np.ones_like(X), X]); Wm = A.T @ (A * wv[:, None])
            sol = np.linalg.solve(Wm, A.T @ (y * wv)); ce = np.sqrt(np.diag(np.linalg.inv(Wm)))
            row.update(dP=sol[1], dP_err=ce[1], P_tess=fr.P + sol[1], dr4_P_err=T.loc[sid, 'period_error'], baseline_cycles=int(X.max() - X.min()))
        ST.append(row)
    S = pd.DataFrame(ST); S.to_csv(HERE + 'giant-tess.csv', index=False, float_format='%.7g')
    for k in 'AB':
        h = S[S[f'{k}_n'].notna()] if f'{k}_n' in S else S.iloc[0:0]
        det = h[h[f'{k}_scale'] > 3 * h[f'{k}_scale_err']]
        P_(f'{k}: stars with covered events {len(h)}; eclipse seen (scale > 3 sigma) {len(det)}; scale median {det[f"{k}_scale"].median():.2f} '
           f'(16-84% {np.nanpercentile(det[f"{k}_scale"], 16):.2f}-{np.nanpercentile(det[f"{k}_scale"], 84):.2f}); '
           f'not seen: {", ".join(str(x) for x in h[h[f"{k}_scale"] <= 3 * h[f"{k}_scale_err"]].source_id)}')
    sh = EV[(EV.scale > 3 * EV.scale_err)]
    P_(f'time offsets of seen events from the ZTF ephemeris: median |shift| {np.median(np.abs(sh.shift_d)) * 24:.2f} h; '
       f'|shift| / error median {np.median(np.abs(sh.shift_d / sh.shift_err)):.2f}')
    if 'dP' in S:
        p = S[S.dP.notna()]
        pull = p.dP / np.hypot(p.dP_err, p.dr4_P_err)
        P_(f'periods from ZTF + TESS: {len(p)} stars; median error {p.dP_err.median():.5f} d against DR4\'s {p.dr4_P_err.median():.5f} d; '
           f'(P - DR4) / combined error: rms {np.sqrt(np.mean(pull ** 2)):.2f}, beyond 3: {(np.abs(pull) > 3).sum()}')
    P_(); P_(S.round(4).to_string(index=False))
    open(HERE + 'giant-tess-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
