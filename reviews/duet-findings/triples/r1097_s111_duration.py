"""R1097's eclipse duration in TESS sector 111 (camera 1 single frames, to BTJD 4383.6 once the sector is complete), against the forecast from
its shrinking duration (duration-drift.csv; the sector-87 cube reference in duration-drift-2026.csv).

Photometry: single full-frame images in both sectors, cut out and measured the same way (timing/ffi_times.py
cutout/photometry, 1.6-px aperture, barycentric times): sector 111 from the catalogue_s111 cutout, sector 87 from
windows of +-0.35 d around each eclipse.
Fit: the duration survey's trapezoid (duration_drift_survey.fit) with the survey's ingress fraction fixed, on the
200-s frames and again on 30-min bins (the cube reference's binning), events on the switch-search ephemeris
with a common shift scanned as in duration_drift_ffi.measure.
Run from the repository root:  python3 reviews/duet-findings/triples/r1097_s111_duration.py
The depth is carried the same way: the cube's sector-6 and sector-87 depths (duration-drift-ffi.csv, one CCD)
give a rate that is applied to the single-frame sector-87 depth.
Writes r1097-s111-duration-output.txt.
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'timing'))
import duration_drift_survey as dds, duration_drift_vet as vet, ffi_times as F

RID = 'R1097'
cat = pd.read_csv('catalogue/systems-table.csv'); c = cat[cat.row_id == RID].iloc[0]
sw = pd.read_csv(os.path.join(HERE, 'switch-search-sectors.csv')); g = sw[sw.row_id == RID]
dr = pd.read_csv(os.path.join(HERE, 'duration-drift-sectors.csv')); d = dr[dr.row_id == RID]
s = pd.read_csv(os.path.join(HERE, 'duration-drift.csv')); s = s[s.row_id == RID].iloc[0]
ref = pd.read_csv(os.path.join(HERE, 'duration-drift-2026.csv')); ref = ref[(ref.row_id == RID) & (ref.sector == 87)].iloc[0]
P, T0 = float(g.P_fit.iloc[0]), float(g.T0.iloc[0]); f12 = float(d.f12.iloc[0])
T14 = float(np.median(d.T14_h)) / 24; D0 = float(np.median(d.depth_ppt)) / 1e3

from tess_stars2px import tess_stars2px_function_entry as t2p
o = t2p(int(c.tic), c.ra_deg, c.dec_deg); pos = {int(a): (int(b), int(k), cp, rp) for a, b, k, cp, rp in zip(o[3], o[4], o[5], o[6], o[7])}


def sector_lc(sec, tag):
    cam, ccd, cp, rp = pos[sec]; L = F.listing(sec, cam, ccd); lo, hi = F.ftime(L[0]), F.ftime(L[-1])
    E = np.arange(np.ceil((lo - T0) / P), np.floor((hi - T0) / P) + 1)
    z = F.cutout(RID, sec, cam, ccd, cp, rp, [(T0 + P * e - 0.35, T0 + P * e + 0.35) for e in E], tag=tag)
    t, bc, fl = F.photometry(z, R=1.6)
    return t - bc + F.bary(t - bc, c.ra_deg, c.dec_deg), fl

out = []
M = {}
def p(*a):
    print(*a); out.append(' '.join(str(x) for x in a))


def measure(tt, ff, cad, label):
    evs = dds.events(tt, ff, P, T0, T14 * 1.6)
    s0 = vet.shift_scan(evs, T14); evs = dds.events(tt, ff, P, T0 + s0, T14)
    one = np.array([dds.fit([v], cad, D0, T14, f12)[0][1] * 24 for v in evs])
    m = np.median(one); keep = np.abs(one - m) < max(5 * 1.4826 * np.median(np.abs(one - m)), 0.05)
    if (~keep).any(): p(f'{label}: dropped {(~keep).sum()} eclipse(s) with single-eclipse T14 {", ".join(f"{x:.3f}" for x in one[~keep])} h (partly covered)')
    evs = [v for v, k in zip(evs, keep) if k]; one = list(one[keep])
    q, e = dds.fit(evs, cad, D0, T14, f12)
    eT = e[1]
    if len(one) > 2: eT = max(eT, np.std(one, ddof=1) / 24 / np.sqrt(len(one)))
    M[label] = (q[0] * 1e3, e[0] * 1e3)
    p(f'{label}: {len(evs)} eclipses, depth {q[0]*1e3:.1f} +- {e[0]*1e3:.1f} ppt, T14 {q[1]*24:.4f} +- {eT*24:.4f} h'
      f' (single eclipses {", ".join(f"{x:.3f}" for x in one)} h)')
    return q[1] * 24, eT * 24


p(f'{RID}: P {P} d, survey ingress fraction {f12}, survey drift {s.drift_min_yr:+.2f} +- {s.drift_err:.2f} min/yr')
p(f'sector-87 cube reference: T14 {ref.T14_h:.4f} +- {ref.T14_err_h:.4f} h at BTJD {ref.btjd}')
for sec, tag in ((87, 'dur'), (111, 'cat')):
    tb, fl = sector_lc(sec, tag); M[sec, 't'] = np.mean(tb)
    M[sec, 200] = measure(tb, fl, 200 / 86400, f'sector {sec}, 200-s frames')
    B = pd.DataFrame(dict(k=np.round(tb / (30 / 1440)), t=tb, f=fl)).groupby('k').agg(t=('t', 'mean'), f=('f', 'mean'), n=('f', 'size'))
    B = B[B.n >= 5]
    M[sec, 30] = measure(B.t.values, B.f.values, 30 / 1440, f'sector {sec}, 30-min bins')
yr = (M[111, 't'] - M[87, 't']) / 365.25; fc = s.drift_min_yr * yr; fe = s.drift_err * yr
for k in (200, 30):
    (Ta, ea), (Tb, eb) = M[87, k], M[111, k]
    obs = (Tb - Ta) * 60; oe = np.hypot(ea, eb) * 60
    p(f'{k}-s' if k == 200 else '30-min', f'same photometry: change {obs:+.2f} +- {oe:.2f} min over {yr:.2f} yr; forecast {fc:+.2f} +- {fe:.2f} min;'
      f' z against forecast {(obs - fc) / np.hypot(oe, fe):+.2f}, against no change {obs / oe:+.2f}')
cu = pd.read_csv(os.path.join(HERE, 'duration-drift-ffi.csv')); cu = cu[cu.row_id == RID].set_index('sector')
y6 = (cu.loc[87, 'btjd'] - cu.loc[6, 'btjd']) / 365.25; lin = (cu.loc[87, 'depth_ppt'] - cu.loc[6, 'depth_ppt']) / y6
fr = cu.loc[87, 'depth_ppt'] / cu.loc[6, 'depth_ppt']
D87, D111 = M['sector 87, 200-s frames'][0], M['sector 111, 200-s frames']
p(f'cube depths: sector 6 {cu.loc[6, "depth_ppt"]:.1f} ppt, sector 87 {cu.loc[87, "depth_ppt"]:.1f} ppt over {y6:.2f} yr: {lin:+.2f} ppt/yr, x{fr:.3f}')
p(f'sector 111 depth {D111[0]:.1f} +- {D111[1]:.1f} ppt (single frames, CCD 4) against {D87:.1f} in sector 87 (CCD 1): forecast {D87 + lin * yr:.1f} (linear)'
  f' to {D87 * fr ** (yr / y6):.1f} (constant fraction); at {lin:+.1f} ppt/yr the eclipse is gone in about {-D111[0] / lin:.0f} yr')
open(os.path.join(HERE, 'r1097-s111-duration-output.txt'), 'w').write('\n'.join(out) + '\n')
