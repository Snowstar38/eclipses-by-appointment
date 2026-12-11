"""R755 in sector 111's first week of full-frame images (BTJD 4370.88-4377.69, camera 3 CCD 3; single calibrated
frames on MAST's bucket, no WCS yet): the depth at the row's ephemeris (switch_ffi_2026.measure, shift up to
+-2 T14) and the deepest box of width T14 anywhere in the frames (switch_ffi_history.free_box), on light from
timing/ffi_times.py's photometry (tess-point position refined by a centroid, 1.5-px aperture) in 30-min bins.
Run from the repository root (network; numpy, pandas, astropy, tess-point)."""
import sys, numpy as np
sys.argv = sys.argv[:1]
sys.path.insert(0, 'reviews/duet-findings/timing'); sys.path.insert(0, 'reviews/duet-findings/triples')
import ffi_times as F
import switch_ffi_2026 as S
import switch_ffi_history as H
r = S.rows().set_index('row_id').loc['R755']
tp = F.t2p(0, r.ra_deg, r.dec_deg); pos = {int(s): (int(c), int(k), cp, rp) for s, c, k, cp, rp in zip(tp[3], tp[4], tp[5], tp[6], tp[7])}
cam, ccd, cp, rp = pos[111]; L = F.listing(111, cam, ccd); lo, hi = F.ftime(L[0]), F.ftime(L[-1])
d = F.cutout('R755', 111, cam, ccd, cp, rp, [(lo - 0.01, hi + 0.01)], ra=r.ra_deg, dec=r.dec_deg)
t, bc, fl = F.photometry(d); tsc = t - bc; tb = tsc + F.bary(tsc, r.ra_deg, r.dec_deg)
b = np.floor((tb - tb.min()) / (30 / 1440)); u = np.unique(b)
tt = np.array([tb[b == k].mean() for k in u]); yy = np.array([np.median(fl[b == k]) for k in u])
m = S.measure(tt, yy, r.P, r.T0, r.W / 24) or {}
fd, ft = H.free_box(tt, yy, r.P, r.T0, r.W / 24)
mids = r.T0 + r.P * np.arange(np.ceil((tt.min() - r.T0) / r.P), np.floor((tt.max() - r.T0) / r.P) + 1)
print(f'R755 s111 camera {cam} CCD {ccd}: {len(t)} frames, BTJD {tt.min():.2f}-{tt.max():.2f}, {len(tt)} 30-min bins; '
      f'ephemeris P {r.P} d, T0 {r.T0}, T14 {r.W} h; predicted mid-eclipse(s) in range: {", ".join(f"{x:.2f}" for x in mids) or "none"}')
print(f'   at the ephemeris (shift up to +-2 T14): {max(m.get("depth", np.nan), m.get("depth_wide", np.nan)):.1f} +- {m.get("err", np.nan):.1f} ppt '
      f'(n_in {m.get("n_in", 0)}); deepest box anywhere {fd:.1f} ppt at BTJD {ft:.2f} (phase {((ft - r.T0) / r.P) % 1:.3f}); '
      f'bin scatter {1e3 * 1.4826 * np.median(np.abs(yy - np.median(yy))):.1f} ppt')
print('   on in sector 89: 283.1 ppt at the ephemeris (switch-ffi-history-output.txt)')
