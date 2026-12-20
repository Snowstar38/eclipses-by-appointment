"""R692 (TIC 184398115, 21.076 d; Gaia DR4 SB2SB1 with a 486.9-d tertiary) eclipse by eclipse: mid-time, duration and
depth of every primary and secondary in its five TESS sectors (3: SPOC 2-min; 30: TESS-SPOC 10-min and QLP; 97: QLP;
3, 30, 97, 105, 106: the FFI cubes, switch_ffi_2026's photometry). Each event is divided by a line outside 0.65 T14 and
fitted with the duration survey's trapezoid (ingress fraction 0.451 from the survey, exposure-smeared; depth, T14 and
centre free). QLP times get the clock model of timing/time_offsets.py. Sector 3's one primary falls mostly in frames SPOC
flags (manual exclude, coarse point, desaturation; ffi-pixels/tpf_place.py), so the SPOC 2-min curve is read with every
frame kept (raw); the cube gives the same event with quality-0 frames alone.
Run from the repository root:  python3 reviews/duet-findings/triples/r692_events.py > reviews/duet-findings/triples/r692-events-output.txt
Writes r692-events.csv next to this script. Needs numpy, pandas, scipy, astropy, tess-point; network."""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, '..', 'timing'), os.path.join(HERE, '..', 'novelty'), os.path.join(HERE, '..', 'ffi-pixels'),
          os.path.join(HERE, '..', '..', '2026-12-19-dr4-fold-review', 'scripts')):
    sys.path.insert(0, p)
import duration_drift_survey as dds, switch_ffi_2026 as sf, ffi_wcs as FW, ruwe_all_sectors as ra, time_offsets as TO, eclib as E

TIC, RA, DEC = 184398115, 29.518646, -43.02987
P0 = 21.0755
# primary epoch from sector 3's cube; the secondary trails it by 12.3-12.9 d (it moves), so each event is searched
# +-0.2 d (primary) and +-0.45 d (secondary) around these before the fit
T0P, DSEC = 1385.275, 12.6
KINDS = {'pri': (T0P, 6.2 / 24, 0.2), 'sec': (T0P + DSEC, 5.2 / 24, 0.45)}


def series():
    out = []
    for k in ra.keys(TIC):
        s, p = ra.sector(k), ra.product(k)
        if p in ('spoc', 'tess-spoc', 'qlp'):
            x = ra.load(k, raw=True)
            if x is not None: out.append((s, p, x[0], x[1], float(np.median(np.diff(x[0])))))
    for s in (3, 30, 97, 105, 106):
        loc = FW.locate(s, RA, DEC)
        if not loc: continue
        cam, ccd, col, row = loc[0]
        try: x = sf.lc(s, cam, ccd, col, row)
        except Exception as ex: print(f'# s{s} cube failed: {ex!r}'[:120]); x = None
        if x is None: continue
        # cube mid-times are barycentric at the CCD's reference pixel: move them to the star (cube_retime.py)
        w = FW.cube_meta(s, cam, ccd)['wcs']; t = x[0] + (E.bary_delay(x[0], RA, DEC) - E.bary_delay(x[0], w['CRVAL1'], w['CRVAL2']))
        out.append((s, 'cube', t, 1 + x[1], 30 / 1440))   # switch_ffi_2026 bins the cube to 30 min
    return out


def main():
    rows = []
    for s, p, t, f, cad in series():
        for kind, (T00, T14, SW) in KINDS.items():
            for n in range(int(np.floor((t.min() - T00) / P0)) - 1, int(np.ceil((t.max() - T00) / P0)) + 2):
                tc = T00 + n * P0
                m = np.abs(t - tc) < 1.3
                if m.sum() < 15: continue
                # local shift scan: the eclipse can sit up to ~2 h from the line ephemeris
                best = None
                for sh in np.arange(-SW, SW + 1e-9, 0.005):
                    e = dds.events(t[m], f[m], P0, tc + sh, T14)
                    if len(e) != 1: continue
                    dt, y = e[0]; inn = np.abs(dt) < 0.3 * T14
                    if inn.sum() < 3: continue
                    v = np.mean(y[inn])
                    if best is None or v < best[0]: best = (v, sh)
                if best is None: continue
                e = dds.events(t[m], f[m], P0, tc + best[1], T14)
                try: q, er = dds.fit(e, cad, 0.3 if kind == 'pri' else 0.1, T14, 0.451)
                except Exception: continue
                if not np.all(np.isfinite(er)) or q[0] < 5 * er[0]: continue
                tm = tc + best[1] + q[2]
                corr = TO.correction_min(np.array([s]), np.array([tm]), RA, DEC, tic=TIC, spoc=np.array([False]))[0] if p == 'qlp' else 0.0
                rows.append(dict(sector=s, product=p, kind=kind, cycle=n, t_mid=tm - corr / 1440, t_err=er[2], clock_min=corr,
                                 depth_ppt=q[0] * 1e3, depth_err=er[0] * 1e3, T14_h=q[1] * 24, T14_err_h=er[1] * 24, n_pts=int(m.sum())))
    r = pd.DataFrame(rows).sort_values(['t_mid', 'product']); r.to_csv(os.path.join(HERE, 'r692-events.csv'), index=False, float_format='%.6f')
    for _, x in r.iterrows():
        print(f's{x.sector:3d} {x["product"]:9s} {x.kind} E{x.cycle:4d}  t {x.t_mid:.5f} +- {x.t_err*1440:5.2f} min (clock {x.clock_min:+.2f})  '
              f'T14 {x.T14_h:.3f} +- {x.T14_err_h:.3f} h  depth {x.depth_ppt:6.1f} +- {x.depth_err:.1f}  ({x.n_pts} pts)')


if __name__ == '__main__':
    main()
