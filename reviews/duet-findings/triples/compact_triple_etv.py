"""R1094 and R1346: eclipse-time swings of 1-2 h that both eclipses share, too fast for light travel, so the
dynamical pull of a close third star.

Every TESS sector on MAST's public bucket, timed with the machinery of timing/ruwe_all_sectors.py with QLP read as SAP
flux (its detrended flux removes part of these 9.5-9.7 h eclipses: timing/long-eclipse-retime-output.txt), every
product kept. Per eclipse: time against the linear ephemeris of the primaries, and depth (median flattened flux within
a quarter box of the fitted centre). Per sector: primary and secondary means; the common motion (pri + sec)/2 and
the difference sec - pri.

Light travel: a delay that changes by dT within dt needs an orbit of semi-amplitude a12 sin i >= c dT / 2 (au) with
P2 <= 2 dt at most for a swing as fast as half an outer orbit, and Kepler's law then needs M_total >= a_out^3 / P2^2
with a_out >= a12; the minimum mass this implies is printed. Dynamical delay: for a coplanar third body the ETV
semi-amplitude scales as (3 / 8 pi) (m3 / M123) (P1^2 / P2) (1 - e2^2)^(-3/2) (Borkovits et al. 2003, 2016, leading
term for small inner eccentricity), so the outer period that gives the observed half-range is printed for m3 / M123 =
0.1-0.5 and e2 = 0-0.5.

Needs numpy, pandas, astropy. Run from the repository root (network: stpubdata); prints to
triples/compact-triple-etv-output.txt and writes triples/compact-triple-etv-events.csv."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/timing')
import ruwe_all_sectors as R

OUT = 'reviews/duet-findings/triples/'
_load = R.load
R.load = lambda k, raw=False: _load(k, raw=True)
SYS = {'R1094': (220481009, 52.145711), 'R1346': (384302932, 16.345797)}
L = []
def say(s=''):
    print(s); L.append(s); sys.stdout.flush()


def depth_of(ev, lcs, P, t0, D, w):
    out = []
    for r in ev.itertuples():
        t, f = lcs[(r.sector, r.product)]
        y = R.flatten(t, f, P, t0, w)
        m = np.abs(t - r.btjd) < D / 4
        out.append(-np.median(y[m]) if m.sum() >= 3 else np.nan)
    return out


allev = []
for rid, (tic, P0) in SYS.items():
    R.CACHE = os.path.join(os.path.expanduser('~/.cache/eba-tess'), 'ct-' + rid)
    ev, eph = R.run(rid, tic, P0, sec_min=8, durs=(0.06, 0.1, 0.15, 0.22, 0.3, 0.45))
    P, t0, D, g2 = eph['P'], eph['t0'], eph['D'], eph['sec_phase']; w = 2.2 * D
    lcs = {}
    for k in R.keys(tic):
        s, p = R.sector(k), R.product(k)
        if p == 'qlp' and (s in (14, 15) or s >= 100):
            continue
        r = R.load(k)
        if r is not None:
            lcs[(s, p)] = r
    ev['depth_ppt'] = np.array(depth_of(ev, lcs, P, t0, D, w)) * 1e3
    ev['year'] = 2000 + (ev.btjd + 2457000 - 2451544.5) / 365.25
    ev['review_id'] = rid
    allev.append(ev)
    say(f"\n{rid} TIC {tic}: P {P:.6f} d (primaries' linear ephemeris), T0 {t0:.4f} BTJD, box {D * 24:.1f} h, secondary at phase {g2:.4f}")
    sm = R.sector_means(ev)
    for s, g in sm.groupby('sector'):
        e = ev[(ev.sector == s) & ev.best]
        dp = ' '.join(f"{k[0]} {e[e.kind == k].depth_ppt.median():.0f}" for k in ('pri', 'sec') if (e.kind == k).any())
        yr = e.year.mean()
        say(f"   s{s:3d} {yr:8.3f} " + ', '.join(f"{r.kind} {r.oc_min:+7.1f} ± {r.err_min:4.1f} ({r.n})" for r in g.itertuples()) + f"; depth ppt {dp}; {g['product'].iloc[0]}")
    # products on the same eclipse
    pv = ev.pivot_table(index=['sector', 'kind', 'cycle'], columns='product', values='oc_min')
    pd_ = ev.pivot_table(index=['sector', 'kind', 'cycle'], columns='product', values='depth_ppt')
    cols = [c for c in ('spoc', 'tess-spoc') if c in pv.columns]
    for c in cols:
        if 'qlp' in pv.columns:
            d = (pv['qlp'] - pv[c]).dropna(); dd = (pd_['qlp'] - pd_[c]).dropna()
            say(f"   QLP SAP minus {c} on the same eclipses: times median {d.median():+.2f} min, max |{np.abs(d).max():.1f}| ({len(d)}); depths median {dd.median():+.1f} ppt")
    # common motion and difference
    pr = sm[sm.kind == 'pri'].set_index('sector'); se = sm[sm.kind == 'sec'].set_index('sector')
    both = pr.index.intersection(se.index)
    if len(both):
        say('   secondary minus primary by sector (min): ' + ', '.join(f"s{s} {se.loc[s, 'oc_min'] - pr.loc[s, 'oc_min']:+.1f}±{np.hypot(se.loc[s, 'err_min'], pr.loc[s, 'err_min']):.1f}" for s in both))
    # fastest change of the primaries between sectors
    p = pr.sort_values('btjd'); dt = np.diff(p.btjd.values); dT = np.diff(p.oc_min.values)
    rate = np.abs(dT) / dt; j = int(np.argmax(rate))
    say(f"   O-C range (sector means, both eclipses) {sm.oc_min.max() - sm.oc_min.min():.0f} min; fastest step between primary sector means "
        f"{dT[j]:+.1f} min in {dt[j]:.0f} d (s{p.index[j]} to s{p.index[j + 1]})")
    # light-travel bound
    c_au_min = 8.317  # light minutes per au
    a12 = abs(dT[j]) / 2 / c_au_min; P2max = 2 * dt[j] / 365.25
    say(f"   as light travel: a12 sin i >= {a12:.1f} au with P2 <= {P2max:.2f} yr, so M_total >= {a12 ** 3 / P2max ** 2:.0f} Msun")
    # dynamical scale
    A = (sm.oc_min.max() - sm.oc_min.min()) / 2 / 1440
    s = '   dynamical: P2 for the observed half-range ' + f"{A * 1440:.0f} min: "
    for q in (0.1, 0.3, 0.5):
        s += f"m3/M {q}: " + '/'.join(f"{3 / (8 * np.pi) * q * P ** 2 / A * (1 - e2 ** 2) ** -1.5 / 365.25:.1f}" for e2 in (0, 0.3, 0.5)) + ' yr (e2 0/0.3/0.5); '
    say(s)
pd.concat(allev).to_csv(OUT + 'compact-triple-etv-events.csv', index=False, float_format='%.5f')
open(OUT + 'compact-triple-etv-output.txt', 'w').write('\n'.join(L) + '\n')
