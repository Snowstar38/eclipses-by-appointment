"""A111 (TIC 20379300, P = 32.606 d, Gaia e = 0.45): its primary-to-secondary interval timed in one photometry in
every TESS sector (9, 36, 63, 90 and the 2026 sector 100, which has no light-curve product).
The light-curve products disagree on the shallow secondary: in sectors 36 and 63 the TESS-SPOC (PDCSAP) and QLP (SAP)
secondary times differ by 17-21 min, more than four times their errors, while the primaries agree. So every sector is
measured here from the calibrated full-frame images (ffi_band_phot.py; 2.0-px radius aperture, 1.5 and 2.5 px as
checks; frames with background above 2.5x the 10th percentile of the eclipse windows dropped; only frames within
3 box-lengths of each eclipse read), flattened as in ruwe_all_sectors.py and timed with one empirical template per
eclipse built from the 200-s sectors (63, 90, 100) folded on the light-curve ephemeris (cadence kernel for the
30-min sector 9 and the 10-min sector 36). The light-curve products are timed with the same templates for comparison.
The secondary-minus-primary shift per sector, and a weighted line through it (scatter term as in apsidal_survey.py),
give the drift. Run from the repository root (network: stpubdata; numpy, pandas, astropy).
Prints to timing/a111-ffi-output.txt and writes timing/a111-ffi-times.csv."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
import ruwe_all_sectors as R
import ffi_band_phot as F
from apsidal_survey import drift, signed

_load = R.load
R.load = lambda k, raw=False: _load(k, raw=True)   # QLP's SAP flux (apsidal_sap.py)

OUT = 'reviews/duet-findings/timing/'
TIC, RA, DEC, P0 = 20379300, 167.75847, -28.97234, 32.60569
SECTORS = ((9, 2, 3), (36, 2, 3), (63, 1, 1), (90, 1, 1), (100, 1, 2))
L = []
def say(s=''):
    print(s); L.append(s); sys.stdout.flush()

ev, eph = R.run('A111', TIC, P0, sec_min=30, durs=(0.04, 0.06, 0.1, 0.15, 0.22, 0.3))
P, t0, D, g2 = eph['P'], eph['t0'], eph['D'], eph['sec_phase']; w = 2.2 * D
say(f"A111 TIC {TIC}: light-curve ephemeris P {P:.6f} d, T0 {t0:.5f} BTJD, box {D * 24:.2f} h, secondary at phase {g2:.4f} (S/N {eph['sec_snr']:.0f})")


def windows(a, b):
    out = []
    for off in (0.0, g2):
        for n in np.arange(np.floor((a - t0) / P - off) - 1, np.ceil((b - t0) / P - off) + 2):
            tc = t0 + (n + off) * P
            if a - 3 < tc < b + 3:
                out.append((tc - 3 * w, tc + 3 * w))
    return out


def ffi(ap):
    out = {}
    for sec, cam, ccd in SECTORS:
        ks = F.frames(sec, cam, ccd); a, b = F.utc_btjd(ks[0]), F.utc_btjd(ks[-1])
        lc = F.ffi_lc(RA, DEC, sec, cam, ccd, windows(a, b), ap=ap)
        ok = np.isfinite(lc['flux']) & (lc['flux'] > 0) & (lc['bkg'] < 2.5 * np.percentile(lc['bkg'], 10))
        out[sec] = (lc['t'][ok], lc['flux'][ok] / np.median(lc['flux'][ok]))
    return out


def products():
    out = {}
    for k in R.keys(TIC):
        s, p = R.sector(k), R.product(k)
        if p == 'qlp' and (s in (14, 15) or s >= 100):
            continue
        r = R.load(k)
        if r is not None:
            out[(s, p)] = r
    return out


def make_templates(data):
    T, Y = [], []
    for t, f in data:
        T.append(t); Y.append(R.flatten(t, f, P, t0, w))
    T, Y = np.concatenate(T), np.concatenate(Y)
    tx, ty = R.template((((T - t0) / P + 0.5) % 1 - 0.5) * P, Y, w)
    sx, sy = R.template((((T - t0) / P - g2 + 0.5) % 1 - 0.5) * P, Y, w)
    return (tx, ty), (sx, sy)


def time_lc(t, f, sec, prod, tpl, cf):
    y = R.flatten(t, f, P, t0, w); cad = float(np.median(np.diff(t))); rows = []
    for kind, off, (xx, yv) in (('pri', 0.0, tpl[0]), ('sec', g2, tpl[1])):
        for n in np.arange(np.ceil((t.min() - t0) / P - off - 0.1), np.floor((t.max() - t0) / P - off + 0.1) + 1):
            tc = t0 + (n + off) * P
            r = R.fit_event(t, y, tc, xx, yv, w, kern=np.sqrt(max(cad ** 2 - cf ** 2, 0)))
            if r is not None:
                rows.append(dict(sector=sec, product=prod, kind=kind, cycle=int(n), btjd=r[0], err_d=r[1], n=r[2], rms=r[3],
                                 best=True, oc_min=(r[0] - tc) * 1440, err_min=r[1] * 1440))
    return pd.DataFrame(rows)


def shifts(e):
    m = R.sector_means(e); out = {}
    for s, g in m.groupby('sector'):
        if set(g.kind) == {'pri', 'sec'}:
            p, q = g[g.kind == 'pri'].iloc[0], g[g.kind == 'sec'].iloc[0]
            out[s] = (p.btjd, q.oc_min - p.oc_min, np.hypot(p.err_min, q.err_min), p.oc_min, q.oc_min, p.err_min, q.err_min)
    return m, out


def fmt(e):
    return ', '.join(f"s{r.sector} {r.kind} {r.oc_min:+.2f}±{r.err_min:.2f}" for r in e.itertuples())


fc = pd.read_csv(OUT + 'apsidal-forecast.csv').set_index('review_id').loc['A111']
fa, fg = signed(dict(sec_phase=g2), fc)
FF = {ap: ffi(ap) for ap in (2.0, 1.5, 2.5)}
LC = products()
res = {}
for ap in (2.0, 1.5, 2.5):
    data = FF[ap]
    tpl = make_templates([data[s] for s in (63, 90, 100)]); cf = 200 / 86400
    fe = pd.concat([time_lc(*data[s], s, f'ffi{ap}', tpl, cf) for s in data]); res[ap] = fe
    m, sh = shifts(fe)
    say(f"\nFFI {ap} px, events (min against the light-curve ephemeris): " + fmt(fe))
    say('   secondary minus primary by sector: ' + ', '.join(f"s{s} {v[1]:+.2f}±{v[2]:.2f}" for s, v in sh.items()))
    if len(sh) >= 3:
        t = np.array([v[0] for v in sh.values()]); d = np.array([v[1] for v in sh.values()]); e = np.array([v[2] for v in sh.values()])
        s_, se_, jit = drift(t, d, e); mu = np.sum(d / e ** 2) / np.sum(1 / e ** 2)
        say(f"   drift {s_:+.3f} ± {se_:.3f} min/yr (scatter term {jit:.2f} min; chi2 about a constant {np.sum(((d - mu) / e) ** 2):.1f} for {len(d) - 1}); "
            f"forecast {fa:+.3f} (GR alone {fg:+.3f})")
    if ap == 2.0:
        tplA = tpl
        pr = fe[fe.kind == 'pri']; c = np.polyfit(pr.cycle, pr.btjd, 1, w=1 / pr.err_d)
        say(f"   FFI primaries alone: P {c[0]:.6f} d; residuals " + ', '.join(f"s{r.sector} {(r.btjd - np.polyval(c, r.cycle)) * 1440:+.2f}±{r.err_min:.2f}" for r in pr.itertuples()))
        se = fe[fe.kind == 'sec']
        say('   secondaries against that primary ephemeris (+ g2 P): ' + ', '.join(
            f"s{r.sector} {(r.btjd - np.polyval(c, r.cycle) - g2 * c[0]) * 1440:+.2f}±{r.err_min:.2f}" for r in se.itertuples()))

say('\nLight-curve products timed with the 2.0-px FFI templates:')
pe = pd.concat([time_lc(t, f, s, p, tplA, 200 / 86400) for (s, p), (t, f) in sorted(LC.items())])
for (s, p), g in pe.groupby(['sector', 'product']):
    ff = res[2.0][res[2.0].sector == s]
    line = f"   s{s} {p:9s}: " + fmt(g)
    for kind in ('pri', 'sec'):
        a = g[g.kind == kind]; b = ff[ff.kind == kind]
        mm = a.merge(b, on='cycle', suffixes=('', '_f'))
        if len(mm):
            line += f"; {kind} minus FFI {np.mean(mm.oc_min - mm.oc_min_f):+.2f}"
    say(line)
pd.concat([pe, res[2.0], res[1.5], res[2.5]]).to_csv(OUT + 'a111-ffi-times.csv', index=False, float_format='%.6f')
open(OUT + 'a111-ffi-output.txt', 'w').write('\n'.join(L) + '\n')
