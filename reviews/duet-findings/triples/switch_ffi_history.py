"""Eclipse depth in every TESS sector of a row, from the FFI cubes with one photometry (switch_ffi_2026.lc at each
cube's WCS position), and a phase-free check that a missing eclipse has not simply moved.

Per sector: the depth at the row's ephemeris (switch_ffi_2026.measure, shift up to +-2 T14), and, period-free, the
deepest box of width T14 anywhere in the sector (box mean against the ring 1-2.5 T14 either side, on the same
detrended light), with its time and phase. A sector whose free box is shallower than a quarter of the 'on' depth has
no eclipse of that size at any phase, whatever the period.

Run from the repository root:
  python3 reviews/duet-findings/triples/switch_ffi_history.py ROW [ROW ...]   # appends to switch-ffi-history.csv
  python3 reviews/duet-findings/triples/switch_ffi_history.py summary         # writes switch-ffi-history-output.txt Needs numpy, pandas, tess-point; network."""
import os, sys
import numpy as np, pandas as pd
from tess_stars2px import tess_stars2px_function_entry as s2p
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import switch_ffi_2026 as S
OUT = os.path.join(HERE, 'switch-ffi-history.csv')


def free_box(t, y, P, T0, W):
    hm = min(2.75 * W, max(0.75 * W, 0.35 * P))
    yb = y - S.runmed(t, y, max(4 * W, 0.75, 2 * hm + 1.0), np.zeros_like(t, bool))
    best = (-np.inf, np.nan)
    for tc in np.arange(t.min() + 1.5 * W, t.max() - 1.5 * W, W / 8):
        dt = t - tc; inn = np.abs(dt) < 0.25 * W; ring = (np.abs(dt) > W) & (np.abs(dt) < 2.5 * W)
        if inn.sum() >= 2 and ring.sum() >= 6 and np.isfinite(yb[inn]).all():
            dep = (np.nanmean(yb[ring]) - np.nanmean(yb[inn])) * 1e3
            if dep > best[0]: best = (dep, tc)
    return best


def row(rid):
    g = S.rows().set_index('row_id'); r = g.loc[rid]
    o = s2p(1, r.ra_deg, r.dec_deg); secs = sorted({int(s) for s in o[3] if s <= S.S1})
    out = []
    for s in secs:
        loc = S.FW.locate(s, r.ra_deg, r.dec_deg)
        if not loc: print(f'{rid} s{s}: not on a cube'); continue
        cam, ccd, col, rw = loc[0]
        try: x = S.lc(s, cam, ccd, col, rw)
        except Exception as e: print(f'{rid} s{s}: {e}'); continue
        if x is None: print(f'{rid} s{s}: no light'); continue
        m = S.measure(*x, r.P, r.T0, r.W / 24) or {}
        fd, ft = free_box(*x, r.P, r.T0, r.W / 24)
        ph = ((ft - r.T0) / r.P) % 1 if np.isfinite(ft) else np.nan
        e = dict(row_id=rid, sector=s, t0=float(x[0].min()), t1=float(x[0].max()), n=len(x[0]),
                 depth=max(m.get('depth', np.nan), m.get('depth_wide', np.nan)), shift_wide_h=m.get('shift_wide_h', np.nan),
                 err=m.get('err', np.nan), n_in=m.get('n_in', 0), free_depth=fd, free_t=ft, free_phase=ph)
        out.append(e)
        print(f"{rid} s{s} ({e['t0']:.1f}-{e['t1']:.1f}): ephemeris {e['depth']:.1f} +- {e['err']:.1f} ppt "
              f"(n_in {e['n_in']}); deepest box anywhere {fd:.1f} ppt at {ft:.2f} (phase {ph:.3f})", flush=True)
    if out: pd.DataFrame(out).to_csv(OUT, mode='a', header=not os.path.exists(OUT), index=False, float_format='%.6g')


def summary():
    d = pd.read_csv(OUT); L = []
    for rid in dict.fromkeys(d.row_id):
        for e in d[d.row_id == rid].itertuples():
            L.append(f"{rid} s{e.sector} ({e.t0:.1f}-{e.t1:.1f}): ephemeris {e.depth:.1f} +- {e.err:.1f} ppt (n_in {e.n_in}); "
                     f"deepest box anywhere {e.free_depth:.1f} ppt at {e.free_t:.2f} (phase {e.free_phase:.3f})")
    print('\n'.join(L)); open(os.path.join(HERE, 'switch-ffi-history-output.txt'), 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    if sys.argv[1:] == ['summary']: summary()
    else:
        for rid in sys.argv[1:]: row(rid)
