"""2026 full-frame-image eclipse times for two light-travel candidates from the no-depth sweep (timing/etv-sweep-nodepth-output.txt):
R069 (TIC 389527961, 4.801 d; sectors 1, 27 and 95, with sector 105 in 2026) and R167 (TIC 259853508, 9.283 d, a Gaia
SB1; sectors 9, 10, 36, 37 and 63, with sector 99 in 2026). Timed exactly as timing/ffi_heldout_2026.py (FFI-cube
cutouts, each cadence moved to the star's barycentric time, a symmetrised template from the star's own 200-s sectors
before 2026, smeared over the cadence in the 30- and 10-minute sectors), primaries and secondaries (at the phases
the sweep machinery measures: 0.500 and 0.6725). The linear ephemeris of the primaries before 2026 then predicts 2026.
Needs numpy, scipy, astropy, tess-point. Run from the repository root:
  python3 reviews/duet-findings/timing/ffi_ltt_2026.py > reviews/duet-findings/timing/ffi-ltt-2026-output.txt
Writes timing/ffi-ltt-2026.csv (one row per eclipse)."""
import sys, os
import numpy as np
from astropy.time import Time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ffi_heldout_2026 as H

# id: (TIC, RA, Dec, period, T0 near the first sector, secondary phase), ephemerides from ruwe_all_sectors.run
STARS = {'R069': (389527961, 314.47436309456, -38.66589905744, 4.800777780, 1.4997280 + 278 * 4.800777780, 0.500),
         'R167': (259853508, 153.407665055737, -52.5204937324239, 9.282874251, 3.0098116 + 167 * 9.282874251, 0.6725)}
FIRST = H.FIRST_2026


def main():
    out = open('reviews/duet-findings/timing/ffi-ltt-2026.csv', 'w')
    out.write('review_id,kind,sector,cycle,t_mid_btjd,err_min,depth_scale,n_points\n')
    for rid, (tic, ra, dec, P, T0, phs) in STARS.items():
        print(f'\n{rid} (TIC {tic}), period {P} d')
        D = H.load(tic, ra, dec)
        secs = [s for s in D if s < FIRST and D[s][2] < 5]
        res = {}
        for lab, off in (('primary', 0.0), ('secondary', phs)):
            t0, PP = T0 + off * P, P
            for _ in range(3):
                g, tm = H.template(D, t0, PP, secs); E = H.time_events(D, t0, PP, g, tm)
                fit = E[E[:, 0] < FIRST] if len(E) else E
                if len(fit) >= 2:
                    c, _, _ = H.lin(fit); t0 = c[0]
                    if lab == 'primary' and len(np.unique(fit[:, 0])) > 1: PP = c[1]
            res[lab] = E
            for r in E:
                out.write(f'{rid},{lab},{int(r[0])},{r[1]+off:.3f},{r[2]:.6f},{r[3]*1440:.3f},{r[4]:.4f},{int(r[5])}\n')
            print(f'   {lab}: template depth {-tm.min()*1e3:.0f} ppt (sectors {secs}); {len(E)} eclipses timed, {int(np.sum(E[:,0] >= FIRST)) if len(E) else 0} in 2026')
        Ep = res['primary']; fit = Ep[Ep[:, 0] < FIRST]
        (a, b), cov, chi = H.lin(fit)
        print(f'   primary ephemeris before 2026: T0 {a:.6f}, P {b:.7f} +- {np.sqrt(cov[1,1]):.7f} d; chi2 {chi:.1f} for {len(fit)-2}')
        for lab in ('primary', 'secondary'):
            E = res[lab]
            if not len(E): continue
            off = 0.0 if lab == 'primary' else None
            if lab == 'secondary':   # secondaries against the primary ephemeris, less their mean pre-2026 offset
                pre = E[E[:, 0] < FIRST]; o = ((pre[:, 2] - a) / b - pre[:, 1]); w = 1 / pre[:, 3] ** 2
                off = np.sum(o * w) / w.sum()
                print(f'   secondary phase before 2026: {off % 1:.5f}')
            for s in np.unique(E[:, 0]):
                m = E[:, 0] == s; n = E[m, 1]
                oc = (E[m, 2] - (a + b * (n + off))) * 1440; w = 1 / (E[m, 3] * 1440) ** 2
                sc = np.sqrt(max(1, np.sum(w * (oc - np.sum(oc * w) / w.sum()) ** 2) / max(m.sum() - 1, 1)))
                pe = np.sqrt(cov[0, 0] + n.mean() ** 2 * cov[1, 1] + 2 * n.mean() * cov[0, 1]) * 1440
                yr = Time(np.mean(E[m, 2]) + 2457000, format='jd').decimalyear
                print(f'     s{int(s):3d} ({yr:.1f}) {lab[:3]} {m.sum():2d}: O-C {np.sum(oc*w)/w.sum():+6.2f} +- {sc * w.sum()**-0.5:.2f} min '
                      f'(ephemeris error {pe:.2f}){" held out" if s >= FIRST else ""}')
    out.close()


if __name__ == '__main__':
    main()
