"""The timing-variation candidates from etv_sweep_untimed.py, looked at closer: R968, R1533, R1608, R1259, R808, R1125
and R1257. Each is re-timed with ruwe_all_sectors.run (same light curves; the bucket listed only in the star's own
sectors), primaries and, where the secondary is detected (S/N >= 15), secondaries. Per sector: primary and secondary
O - C means against one ephemeris. Light travel moves both eclipses alike, apsidal motion moves them in opposite
directions. Fits to the primary sector means (errors with a 0.2 min floor): a line, a parabola (dP/dt, and the
line-of-sight acceleration it would mean as light travel) and a circular light-travel orbit over outer periods of
300-20,000 d. Needs numpy, pandas, scipy, astropy, tess-point. Network on first run. Run from the repository root:
  python3 reviews/duet-findings/timing/etv_sweep_candidates.py > reviews/duet-findings/timing/etv-sweep-candidates-output.txt
Writes timing/etv-sweep-candidates.csv (sector means of both eclipses).
"""
import os, sys, io, contextlib
import numpy as np, pandas as pd
from scipy.optimize import least_squares
from astropy.time import Time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruwe_all_sectors as R
import etv_sweep_untimed as S

IDS = ['R968', 'R1533', 'R1608', 'R1259', 'R808', 'R1125', 'R1257']
FLOOR = 0.2


def fits(x, y, e, P):
    e = np.hypot(e, FLOOR); out = {}
    for deg in (1, 2):
        A = np.vstack([x ** k for k in range(deg + 1)]).T / e[:, None]
        c, *_ = np.linalg.lstsq(A, y / e, rcond=None); chi = np.sum((y / e - A @ c) ** 2)
        cov = np.linalg.inv(A.T @ A) * max(1, chi / max(len(y) - deg - 1, 1))
        out[deg] = (chi, len(y) - deg - 1, c, cov)
    best = None; prof = []
    for Po in np.exp(np.linspace(np.log(300), np.log(20000), 80)):
        bb = None
        for ph in np.linspace(0, 2 * np.pi, 8, endpoint=False):
            r = least_squares(lambda p: (y - (p[0] + p[1] * x + p[2] * np.sin(2 * np.pi * x * 365.25 / Po + p[3]))) / e, [np.median(y), 0, 0.5 * (y.max() - y.min()), ph])
            c = np.sum(r.fun ** 2)
            if bb is None or c < bb[0]: bb = (c, abs(r.x[2]))
        prof.append((Po, *bb))
    return out, prof


def main():
    t = S.targets().set_index('row_id')
    rows = []
    for rid in IDS:
        r = t.loc[rid]; tic, P = int(r.tic), float(r.eclipse_period_d)
        ks = S.keys_in(tic, r.sectors); R.keys = lambda _t, _k=ks: _k
        with contextlib.redirect_stdout(io.StringIO()):
            ev, eph = R.run(rid, tic, P)
        sm = R.sector_means(ev)
        Pf = eph['P']
        print(f"\n{rid} (TIC {tic}): P {Pf:.7f} d, primary {r.primary_depth_ppt:.0f} ppt, Tmag {r.tess_mag:.2f}; secondary at phase "
              f"{eph['sec_phase']:.4f} (S/N {eph['sec_snr']:.0f}); {len(ev)} eclipses in {ev.sector.nunique()} sectors")
        pri = sm[sm.kind == 'pri'].set_index('sector'); sec = sm[sm.kind == 'sec'].set_index('sector')
        for s_ in pri.index:
            yr = Time(pri.loc[s_, 'btjd'] + 2457000, format='jd').decimalyear
            ss = f"secondary {sec.loc[s_, 'oc_min']:+6.2f} +- {sec.loc[s_, 'err_min']:.2f}" if s_ in sec.index else ''
            print(f"   s{int(s_):3d} {pri.loc[s_, 'product']:9s} ({yr:.2f}) primary {pri.loc[s_, 'oc_min']:+6.2f} +- {pri.loc[s_, 'err_min']:.2f} (n {int(pri.loc[s_, 'n'])})  {ss}")
            rows.append(dict(review_id=rid, sector=int(s_), product=pri.loc[s_, 'product'], year=round(yr, 3),
                             pri_oc_min=pri.loc[s_, 'oc_min'], pri_err_min=pri.loc[s_, 'err_min'], pri_n=int(pri.loc[s_, 'n']),
                             sec_oc_min=sec.loc[s_, 'oc_min'] if s_ in sec.index else np.nan,
                             sec_err_min=sec.loc[s_, 'err_min'] if s_ in sec.index else np.nan))
        both = pri.index.intersection(sec.index)
        if len(both) >= 3:
            a, b = pri.loc[both, 'oc_min'].values, sec.loc[both, 'oc_min'].values
            ea, eb = np.hypot(pri.loc[both, 'err_min'].values, FLOOR), np.hypot(sec.loc[both, 'err_min'].values, FLOOR)
            w = 1 / (ea ** 2 + eb ** 2); k = np.sum(w * a * b) / np.sum(w * a * a)
            print(f"   secondaries against primaries over {len(both)} sectors: slope {k:+.2f} (light travel +1, apsidal motion negative); "
                  f"primary range {a.max()-a.min():.1f} min, secondary range {b.max()-b.min():.1f} min")
        x = (pri.btjd.values - 3000) / 365.25; y = pri.oc_min.values; e = pri.err_min.values
        out, prof = fits(x, y, e, Pf)
        c1, d1 = out[1][:2]; c2, d2, cq, cvq = out[2]
        q = cq[2] / (1440 * 365.25 ** 2)                        # O-C curvature, days per day^2
        acc = 299792458.0 * 2 * q / 86400                         # m/s^2: d(O-C)/dt = v/c, d2(O-C)/dt2 = a/c
        print(f"   primaries: line chi2 {c1:.1f} for {d1}, parabola {c2:.1f} for {d2}; curvature {cq[2]:+.2f} +- {np.sqrt(cvq[2,2]):.2f} min/yr^2; "
              f"as light travel {acc*3.15576e4:+.2f} km/s per year along the line of sight")
        m = min(p[1] for p in prof); dof = len(y) - 4
        ok = [p for p in prof if p[1] < m + 4 * max(1, m / max(dof, 1))]
        bp = min(prof, key=lambda p: p[1])
        print(f"   circular light-travel orbit: best P_out {bp[0]:.0f} d, chi2 {m:.1f} for {dof}; P_out within scaled delta chi2 4: "
              f"{min(p[0] for p in ok):.0f}-{max(p[0] for p in ok):.0f} d, semi-amplitude {min(p[2] for p in ok):.1f}-{max(p[2] for p in ok):.1f} min; best semi-amplitude {bp[2]:.1f} min")
        k_ = abs(acc) / (6.674e-11 * 1.989e30 / 1.496e11 ** 2)
        print(f"   a light-travel tertiary needs m3/d^2 >= {k_:.1e} Msun/au^2 now: " + ', '.join(f'{m3} Msun within {np.sqrt(m3/k_):.0f} au' for m3 in (0.2, 0.5, 1.0)))
    pd.DataFrame(rows).to_csv('reviews/duet-findings/timing/etv-sweep-candidates.csv', index=False, float_format='%.4f')


if __name__ == '__main__':
    main()
