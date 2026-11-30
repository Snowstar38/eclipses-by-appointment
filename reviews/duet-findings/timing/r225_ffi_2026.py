"""R225 (TIC 325787864, 1.995 d, an astrometric tertiary candidate: RUWE 1.79, coplanar timing floor 1.1-1.8 min,
astrometric-timing-floor-output.txt): eclipse times from the 2026 full-frame images (sectors 99-101), which have no
light-curve product, against its 2019-2023 QLP times.
Whole-sector aperture light curves (ffi_band_phot.py; 1.5-px radius, 2.0 as a check; frames with background above
1.3x the sector median dropped) are timed with one fixed empirical template from QLP's 200-s sectors 64-65 and the
QLP ephemeris of ruwe_all_sectors.py; the QLP sectors are re-timed with the same template (cadence kernel for
sectors 11 and 38). FFI photometry of sectors 64-65 timed the same way checks FFI against QLP on the same eclipses.
Sector means take the scatter-scaled errors of ruwe_all_sectors.sector_means. Run from the repository root
(network: stpubdata; numpy, pandas, astropy). Prints to timing/r225-ffi-2026-output.txt, writes timing/r225-ffi-times.csv."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
import ruwe_all_sectors as R
import ffi_band_phot as F

OUT = 'reviews/duet-findings/timing/'
TIC, RA, DEC = 325787864, 187.248447999974, -67.9041973464545
L = []
def say(s=''):
    print(s); L.append(s); sys.stdout.flush()

ev, eph = R.run('R225', TIC, 1.99458364)
P, t0, D = eph['P'], eph['t0'], eph['D']; w = 2.2 * D
say(f"R225 TIC {TIC}: QLP ephemeris P {P:.8f} d, T0 {t0:.5f} BTJD, box {D * 24:.2f} h")
qlp = {R.sector(k): k for k in R.keys(TIC) if R.product(k) == 'qlp'}
T, Y = [], []
for s in (64, 65):
    t, f = R.load(qlp[s]); T.append(t); Y.append(R.flatten(t, f, P, t0, w))
T, Y = np.concatenate(T), np.concatenate(Y)
tx, ty = R.template((((T - t0) / P + 0.5) % 1 - 0.5) * P, Y, w)


def time_lc(t, f, sec, prod):
    y = R.flatten(t, f, P, t0, w); cad = np.median(np.diff(t)); rows = []
    for n in np.arange(np.ceil((t.min() - t0) / P - 0.1), np.floor((t.max() - t0) / P + 0.1) + 1):
        tc = t0 + n * P
        r = R.fit_event(t, y, tc, tx, ty, w, kern=np.sqrt(max(cad ** 2 - (200 / 86400) ** 2, 0)))
        if r is not None:
            rows.append(dict(sector=sec, product=prod, kind='pri', cycle=int(n), btjd=r[0], err_d=r[1], best=True))
    e = pd.DataFrame(rows); e['oc_min'] = (e.btjd - (t0 + e.cycle * P)) * 1440; e['err_min'] = e.err_d * 1440
    return e


def ffi_events(sectors, ap):
    out = []
    for sec, cam, ccd in sectors:
        ks = F.frames(sec, cam, ccd); a, b = F.utc_btjd(ks[0]), F.utc_btjd(ks[-1])
        lc = F.ffi_lc(RA, DEC, sec, cam, ccd, [(a - 1, b + 1)], ap=ap)
        ok = np.isfinite(lc['flux']) & (lc['flux'] > 0) & (lc['bkg'] < 1.3 * np.median(lc['bkg']))
        out.append(time_lc(lc['t'][ok], lc['flux'][ok] / np.median(lc['flux'][ok]), sec, 'ffi'))
    return pd.concat(out)


def table(sm):
    return ', '.join(f"s{r.sector} {r.oc_min:+.2f}±{r.err_min:.2f} ({r.n})" for r in sm.itertuples())


q_ev = pd.concat([time_lc(*R.load(qlp[s]), s, 'qlp') for s in (11, 38, 64, 65)])
q = R.sector_means(q_ev)
say('QLP sector means, fixed template (min): ' + table(q))
for ap in (1.5, 2.0):
    f6 = ffi_events(((64, 3, 1), (65, 3, 2)), ap)
    m = f6.merge(q_ev, on=['sector', 'cycle'], suffixes=('_f', '_q'))
    dd = m.oc_min_f - m.oc_min_q; ee = np.hypot(m.err_min_f, m.err_min_q); W = 1 / ee ** 2; mu = np.sum(W * dd) / W.sum()
    sc = np.sqrt(max(1, np.sum(W * (dd - mu) ** 2) / (len(dd) - 1)))
    say(f"FFI ({ap} px) minus QLP on the same {len(dd)} sector 64-65 eclipses: {mu:+.2f} ± {sc / np.sqrt(W.sum()):.2f} min")
res = {}
for ap in (1.5, 2.0):
    fe = ffi_events(((99, 4, 2), (100, 3, 3), (101, 3, 2)), ap); res[ap] = fe
    fm = R.sector_means(fe)
    s = f"2026 FFI ({ap} px) sector means (min): " + table(fm) + '; scatter/error about a line inside each sector '
    for sec, g in fe.groupby('sector'):
        c = np.polyfit(g.btjd, g.oc_min, 1); s += f"s{sec} {np.sqrt(np.sum(((g.oc_min - np.polyval(c, g.btjd)) / g.err_min) ** 2) / (len(g) - 2)):.1f} "
    say(s)
    allm = pd.concat([q, fm]); t = allm.btjd.values; y = allm.oc_min.values; e = allm.err_min.values
    x = (t - 2800) / 365.25; old = t < 3500; Wt = 1 / e ** 2
    A = np.vstack([np.ones_like(x), x]).T
    C = np.linalg.inv(A[old].T @ (A[old] * Wt[old, None])); c = C @ (A[old].T @ (Wt[old] * y[old]))
    pr = A[~old] @ c; pe = np.sqrt(np.einsum('ij,jk,ik->i', A[~old], C, A[~old]))
    Wn = Wt[~old]; mm = np.sum(Wn * (y[~old] - pr)) / Wn.sum(); me = np.sqrt(1 / Wn.sum() + pe.mean() ** 2)
    say(f"   2019-23 line (chi2 {np.sum(Wt[old] * (y[old] - A[old] @ c) ** 2):.1f}/{old.sum() - 2}) forecasts 2026 at {pr.mean():+.2f} ± {pe.mean():.2f}; "
        f"the 2026 sectors come {mm:+.2f} ± {me:.2f} min against it")
    for deg in (1, 2):
        A2 = np.vander(x, deg + 1); C2 = np.linalg.inv(A2.T @ (A2 * Wt[:, None])); c2 = C2 @ (A2.T @ (Wt * y))
        say(f"   all seven sectors, polynomial degree {deg}: chi2 {np.sum(Wt * (y - A2 @ c2) ** 2):.1f} for {len(x) - deg - 1}")
pd.concat([q_ev, res[1.5]]).to_csv(OUT + 'r225-ffi-times.csv', index=False, float_format='%.6f')
open(OUT + 'r225-ffi-2026-output.txt', 'w').write('\n'.join(L) + '\n')
