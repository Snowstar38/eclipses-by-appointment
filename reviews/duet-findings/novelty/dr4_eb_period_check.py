"""Which period is right when Gaia DR4's eclipsing-binary table disagrees with the catalogue's eclipse period?
The house's left join of the 2,050 catalogue rows against DR4 vari_eclipsing_binary (Duet Drive,
from-house-run98/analyse-output.txt) finds 155 of 381 DR4 periods match neither the eclipse period nor a 2x, 0.5x,
3x or 1/3x alias. Its ten highest-ranked disagreements are tested here in every TESS light curve on MAST's public
bucket through sector 110. When the house's join is in the repository
(reviews/2026-12-08-errata-run98-asks/dr4-eb-novelty.csv) every disagreement is tested; otherwise the ten (SPOC 2-min > TESS-SPOC > QLP SAP, per sector; helpers from yield/tess_gaia_fold.py).
For each period the box search is run over +-0.1% (pscan), its significance z is compared with the same search on
40 trial periods within 0.8-1.25 P (p_trial), and the depth of the deepest box is reported. A DR4 primary eclipse of
0.2-0.7 mag would be 170-480 ppt in TESS if it is on the target. Needs numpy, pandas, astropy. Run from the
repository root; prints to reviews/duet-findings/novelty/dr4-eb-period-check-output.txt."""
import importlib.util, os, sys, concurrent.futures as cf
import numpy as np

spec = importlib.util.spec_from_file_location('tgf', 'reviews/duet-findings/yield/tess_gaia_fold.py')
tgf = importlib.util.module_from_spec(spec); spec.loader.exec_module(tgf)

# row, TIC, eclipse period (catalogue), DR4 EB period, DR4 primary depth (mag); from the house's analyse-output.txt
TEN = [('R141', 289404005, 12.1223, 0.7119, 0.573), ('A48', 66900858, 43.1961, 27.1934, 0.370),
       ('R819', 382672776, 32.2145, 184.1847, 0.369), ('R1772', 275251270, 26.9104, 18.6742, 0.731),
       ('R174', 313274300, 14.3222, 17.9031, 0.254), ('R597', 314040568, 9.1805, 6.8853, 0.385),
       ('R1420', 95697669, 9.6835, 0.7905, 0.452), ('R537', 470627360, 14.4695, 12.1306, 0.426),
       ('R334', 365325928, 13.7835, 17.6872, 0.198), ('R1779', 353127280, 3.8699, 0.2484, 0.401)]


JOIN = 'reviews/2026-12-08-errata-run98-asks/dr4-eb-novelty.csv'


def disagreements():
    """The house's alias rule (1% tolerance on 1x, 2x, 0.5x, 3x, 1/3x), applied to its join."""
    import pandas as pd
    d = pd.read_csv(JOIN, dtype={'tic': str})
    d = d[pd.to_numeric(d.frequency, errors='coerce') > 0].drop_duplicates('row_id')
    out = []
    for r in d.itertuples():
        pe, pd4 = float(r.eclipse_period_d), 1 / float(r.frequency)
        if not np.isfinite(pe):
            continue
        if any(abs(pd4 - m * pe) / (m * pe) < 0.01 for m in (1, 2, 0.5, 3, 1 / 3)):
            continue
        out.append((r.row_id, int(r.tic), pe, pd4, float(r.derived_primary_ecl_depth)))
    return out


def keys(tic, smax=110):
    import re, urllib.request
    t = f'{int(tic):016d}'; tp = f'{t[0:4]}/{t[4:8]}/{t[8:12]}/{t[12:16]}/'
    pre = [p for s in range(1, smax + 1) for p in (f'tess/public/tid/s{s:04d}/{tp}', f'mast/hlsp/tess-spoc/s{s:04d}/target/{tp}', f'mast/hlsp/qlp/s{s:04d}/{tp}')]
    def ls(p):
        for _ in range(3):
            try:
                x = urllib.request.urlopen(tgf.B + '?list-type=2&prefix=' + p, timeout=40).read().decode()
                return [k for k in re.findall(r'<Key>([^<]+)</Key>', x) if k.endswith('lc.fits') or k.endswith('llc.fits')]
            except Exception:
                pass
        return []
    with cf.ThreadPoolExecutor(24) as ex:
        return [k for r in ex.map(ls, pre) for k in r]


def lightcurve(tic):
    best = {}
    for k in keys(tic):
        s = tgf.sector(k)
        if s not in best or tgf.rank(k) < tgf.rank(best[s]):
            best[s] = k
    T, Y, used = [], [], []
    for s in sorted(best):
        try:
            r = tgf.load(best[s])
        except Exception:
            r = None
        if r is not None:
            T.append(r[0]); Y.append(r[1]); used.append(s)
    if not T:
        return None, None, []
    return np.concatenate(T), np.concatenate(Y), used


def test(t, y, P):
    # boxes of 0.1-0.6 d, or 3-15% of the period when the period is short, so no box spans the orbit
    tgf.DUR = [0.1, 0.2, 0.35, 0.6] if P > 4 else [f * P for f in (0.03, 0.06, 0.1, 0.15)]
    r = tgf.pscan(t, y, P, 1e-3 * P / 3)[0]
    (z, ph, D, dep), Q = r[0], r[3]
    trials = tgf.specificity(t, y, P, 1e-3 * P / 3, n=40)
    p = (1 + np.sum(trials >= z)) / (1 + len(trials))
    ev = tgf.event_depths(t, y, Q, ph, D)
    steady = (int(np.sum(ev > 0.5 * ev.max())), len(ev)) if len(ev) else (0, 0)
    return z, p, dep, D, Q, ph, steady


def ratio(pd4, pe, qmax=6, tol=2e-3):
    """Smallest p/q (q <= qmax) within tol of P_DR4 / P_eclipse."""
    x = pd4 / pe
    for q in range(1, qmax + 1):
        pp = round(x * q)
        if pp > 0 and abs(x - pp / q) / x < tol:
            return f'{pp}/{q}'
    return f'none with q <= {qmax} ({x:.4f})'


def one(row):
    name, tic, pe, pd4, dmag = row
    t, y, used = lightcurve(tic)
    if t is None:
        return f'{name} TIC {tic}: no TESS light curve on the bucket'
    out = [f'{name} TIC {tic}: sectors {used[0]}-{used[-1]} ({len(used)}), {len(t)} points, '
           f'rms {1e3 * 1.4826 * np.median(np.abs(y - np.median(y))):.2f} ppt; DR4 depth {dmag:.3f} mag = '
           f'{1e3 * (1 - 10 ** (-0.4 * dmag)):.0f} ppt']
    for lab, P in (('eclipse', pe), ('DR4 EB', pd4)):
        z, p, dep, D, Q, ph, (ns, nc) = test(t, y, P)
        out.append(f'   {lab:8s} P {P:9.4f} d: best P {Q:10.5f}, z {z:6.1f}, p_trial {p:.3f}, depth {1e3 * dep:7.2f} ppt '
                   f'(box {D:.2f} d, phase {ph:.3f}); {ns} of {nc} covered events reach half the deepest')
    out.append(f'   P_DR4 / P_eclipse = {ratio(pd4, pe)}')
    return '\n'.join(out)


if __name__ == '__main__':
    sel = TEN
    if os.path.exists(JOIN):
        sel = disagreements()
        print(f'{len(sel)} DR4 EB periods match neither the eclipse period nor a 2x, 0.5x, 3x or 1/3x alias', flush=True)
    if len(sys.argv) > 1:
        sel = [r for r in sel if r[0] in sys.argv[1:]]
    with cf.ProcessPoolExecutor(5) as ex:
        for s in ex.map(one, sel):
            print(s, flush=True)
