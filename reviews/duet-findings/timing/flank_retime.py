"""Eclipse times with each event's baseline taken from its own flanks, for stars whose out-of-eclipse light is large
next to their eclipse (errata's test: a template or detrended fit can move a whole sector by tens of minutes once the
modulation amplitude passes about a quarter of the depth, while the medians stay at zero).
For each predicted primary: raw flux (QLP SAP, quality 0, every sector to 98 on the bucket via ffi-pixels/qlp_lc.py; the
2026 sectors from a 3 x 3 aperture on the full-frame cubes (background from the faintest third of an 11 x 11 cutout), cube mid-times moved
to the star) within +-2.5 T14 of the prediction; a polynomial (order 1 and 2 both run) is fitted to the flanks only
(0.7-2.5 T14 from the centre), the flux divided by it, and the review's trapezoid (its T14 and flat fraction) slid over
+-0.4 T14 in 0.5-min steps with its depth free; error from delta chi2 = 1 after scaling to reduced chi2 1. QLP times in
sectors 14-15, 80 and 85 are corrected with timing/time_offsets.py (correction_min). Sector means are weighted means with
the in-sector scatter as a floor; O-C against one line through all sectors, and the 2026 departure against the line
through the QLP sectors alone (the quantity timing/fold-review-2026-offsets.csv gives).
Run from the repository root: python3 reviews/duet-findings/timing/flank_retime.py TIC [TIC ...]
Writes timing/flank-retime-<TIC>.csv and prints a summary."""
import sys, os, json, csv
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); DF = os.path.join(HERE, '..')
REV = os.path.join(DF, '..', '2026-12-19-dr4-fold-review')
sys.path[:0] = [HERE, os.path.join(DF, 'ffi-pixels'), os.path.join(DF, 'novelty'), os.path.join(REV, 'scripts')]
import ffi_wcs as FW, tess_cube as TC, qlp_lc as Q, eclib as E
try:
    import time_offsets as TO
except Exception:
    TO = None
H = {r['tic']: r for r in csv.DictReader(open(os.path.join(REV, 'host-stars.csv')))}
for r in csv.reader(open(os.path.join(DF, '..', '..', 'overview', 'systems.csv'))):   # catalogue rows the review re-measured
    if len(r) > 4 and r[1] not in H and r[1].isdigit(): H[r[1]] = {'ra_deg': r[3], 'dec_deg': r[4]}


CLOCK = True   # QLP clock corrections on; flank_audit.py turns them off to compare like with like


def curves(tic, ra, dec, qs, fs):
    out = []
    for s in qs:
        p = Q.fetch(s, int(tic))
        if not p: continue
        d = Q.read(p); t = np.asarray(d['TIME'], float); f = np.asarray(d['SAP_FLUX'], float); q = np.asarray(d['QUALITY'])
        ok = np.isfinite(t) & np.isfinite(f) & (q == 0); t, f = t[ok], f[ok]
        if CLOCK and TO is not None and s in (14, 15, 80, 85):
            t = t - TO.correction_min(np.full(len(t), s), t, ra, dec, tic=str(tic)) / 1440
        out.append((s, 'qlp', t, f / np.nanmedian(f)))
    for s in fs:
        L = FW.locate(s, ra, dec)
        if not L: continue
        cam, ccd, col, row = L[0]; url = f'{TC.B}tess-s{s:04d}-{cam}-{ccd}-cube.fits'; Lay = TC.layout(url)
        c0, r0 = int(round(col)) - 5, int(round(row)) - 5
        fl, _ = TC.cutout(url, Lay, r0, c0, 11)
        tt = TC.times(url, Lay); t = 0.5 * (tt['TSTART'] + tt['TSTOP']); q = tt.get('QUALITY', tt.get('DQUALITY'))
        w = FW.cube_meta(s, cam, ccd)['wcs']
        t = t + (E.bary_delay(t, ra, dec) - E.bary_delay(t, w['CRVAL1'], w['CRVAL2']))
        ok = (q == 0) & np.isfinite(fl).all(axis=(0, 1)) & np.isfinite(t)
        med = np.nanmedian(fl[:, :, ok], axis=2); bk = np.median(fl[med <= np.percentile(med, 33)], axis=0)
        ax, ay = int(round(col - c0)), int(round(row - r0))
        ap = (fl - bk[None, None, :])[ay - 1:ay + 2, ax - 1:ax + 2].sum(axis=(0, 1)).astype(float)
        ok = E.ffi_clean(t, ap, bk, ok); out.append((s, 'ffi', t[ok], ap[ok] / np.median(ap[ok])))
    return out


def one(tt, ff, tc, T14, fin, order):
    x = tt - tc; fl = (np.abs(x) > 0.7 * T14) & (np.abs(x) < 2.5 * T14)
    if fl.sum() < 2 * (order + 2) or (x[fl] < 0).sum() < order + 1 or (x[fl] > 0).sum() < order + 1: return None
    if (np.abs(x) < 0.5 * T14).sum() < 3: return None
    c = np.polyfit(x[fl], ff[fl], order); y = ff / np.polyval(c, x) - 1
    sel = np.abs(x) < 2.5 * T14; x, y = x[sel], y[sel]
    R = []
    for s in np.arange(-0.4 * T14, 0.4 * T14, 0.5 / 1440):
        A = -E.trap(x - s, T14, fin); den = (A * A).sum()
        if den <= 0: continue
        a = (A * y).sum() / den; R.append((((y - a * A) ** 2).sum(), s, a))
    R = np.array(R); i = np.argmin(R[:, 0])
    if i in (0, len(R) - 1) or R[i, 2] <= 0: return None
    red = R[i, 0] / max(len(x) - 3, 1); chi = (R[:, 0] - R[i, 0]) / red; w = R[chi < 1, 1]
    return R[i, 1] * 1440, max((w.max() - w.min()) / 2 * 1440, 0.25), R[i, 2] * 1e3


def wmean(v, e):
    v, e = np.asarray(v), np.asarray(e); w = 1 / e ** 2; m = (w * v).sum() / w.sum(); er = np.sqrt(1 / w.sum())
    return m, (max(er, np.std(v, ddof=1) / np.sqrt(len(v))) if len(v) > 1 else er)


def run(tic, write=True):
    say_lines = []
    def say(x): say_lines.append(x)
    d = json.load(open(os.path.join(REV, 'stars', tic, 'phot.json')))
    P, T0, T14, fin = d['P'], d['T0'], d['T14_h'] / 24, d['fin']
    secs = sorted({e[4] for e in d['events']}); qs = [s for s in secs if s <= 98]; fs = [s for s in secs if s > 98]
    ph2 = d['secondary']['phase'] if d.get('secondary_detected') else None
    T14s = d.get('secondary_fit', {}).get('T14_h', d['T14_h']) / 24
    rows = []; srows = []
    for s, k, t, f in curves(tic, float(H[tic]['ra_deg']), float(H[tic]['dec_deg']), qs, fs):
        for n in range(int(np.floor((t.min() - T0) / P)) - 1, int(np.ceil((t.max() - T0) / P)) + 1):
            for which, tc, TT, bag in ((0, T0 + n * P, T14, rows), (1, T0 + (n + ph2) * P if ph2 else None, T14s, srows)):
                if tc is None: continue
                m = np.abs(t - tc) < 2.6 * TT
                if m.sum() < 8: continue
                r1 = one(t[m], f[m], tc, TT, fin, 1); r2 = one(t[m], f[m], tc, TT, fin, 2)
                if r1 and r2: bag.append((s, k, n, tc + r1[0] / 1440, r1[0], r1[1], r2[0], r2[1], r1[2]))
    SEC = {}
    for (s, k, n, tt, o1, e1, o2, e2, dp) in srows: SEC.setdefault(s, []).append((n, o1, e1))
    rows = np.array([r[2:] for r in rows], float), [r[:2] for r in rows]
    A, lab = rows; sec = np.array([l[0] for l in lab]); kind = np.array([l[1] for l in lab])
    out = []
    for col, ecol, name in ((2, 3, 'line'), (4, 5, 'quadratic')):
        y, e = A[:, col], A[:, ecol]; n = A[:, 0]
        good = np.abs(y - np.median(y)) < 5 * 1.4826 * np.median(np.abs(y - np.median(y))) + 3 * e
        c = np.polyfit(n[good], y[good], 1, w=1 / e[good]); r = y - np.polyval(c, n)
        S = {s: wmean(r[good & (sec == s)], e[good & (sec == s)]) for s in sorted(set(sec[good]))}
        qm = good & (kind == 'qlp'); fm = good & (kind == 'ffi'); depart = None
        if qm.sum() > 3 and fm.sum() > 1 and len(set(sec[qm])) > 1:
            cq = np.polyfit(n[qm], y[qm], 1, w=1 / e[qm]); depart = wmean((y - np.polyval(cq, n))[fm], e[fm])
        out.append((name, S, depart, good.sum()))
    say(f'TIC {tic}: P {P:.6f} d, T14 {T14*24:.2f} h, depth {d["depth_ppt"]:.1f} ppt, out-of-eclipse harmonics {d.get("harm_amp_ppt")} ppt; {len(A)} events')
    for name, S, dep, ng in out:
        say(f'  flank {name} ({ng} events): ' + '; '.join(f's{s} {v[0]:+.1f}+-{v[1]:.1f}' for s, v in S.items())
              + (f'; 2026 departure from the QLP line {dep[0]:+.1f} +- {dep[1]:.1f} min' if dep else ''))
    if SEC:
        PR = {}
        for (s_, k_), a in zip(lab, A): PR.setdefault(s_, []).append((a[2], a[3]))
        seps = {}
        for s_ in sorted(SEC):
            if s_ not in PR or len(SEC[s_]) < 2: continue
            mp = wmean([x[0] for x in PR[s_]], [x[1] for x in PR[s_]]); ms = wmean([x[1] for x in SEC[s_]], [x[2] for x in SEC[s_]])
            seps[s_] = (ms[0] - mp[0], np.hypot(ms[1], mp[1]))
        say('  secondary minus primary (flank line, min, about the review phase): ' + '; '.join(f's{x} {v[0]:+.1f}+-{v[1]:.1f}' for x, v in seps.items()))
        q = [v for x, v in seps.items() if x <= 98]; f2 = [v for x, v in seps.items() if x > 98]
        if q and f2:
            a, b = wmean(*zip(*q)), wmean(*zip(*f2)); say(f'  separation QLP {a[0]:+.1f} +- {a[1]:.1f}, 2026 {b[0]:+.1f} +- {b[1]:.1f}: change {b[0]-a[0]:+.1f} +- {np.hypot(a[1], b[1]):.1f} min')
    if write:
     with open(os.path.join(HERE, f'flank-retime-{tic}.csv'), 'w') as fh:
        fh.write('sector,product,cycle,btjd,oc_line_min,err_line_min,oc_quad_min,err_quad_min,depth_ppt\n')
        for (s, k), a in zip(lab, A):
            fh.write(f'{s},{k},{int(a[0])},{a[1]:.6f},{a[2]:.2f},{a[3]:.2f},{a[4]:.2f},{a[5]:.2f},{a[6]:.1f}\n')
    return dict(tic=tic, lines=say_lines, out=out, A=A, sec=sec, kind=kind, P=P, T0=T0)


if __name__ == '__main__':
    for tic in sys.argv[1:]:
        r = run(tic)
        print('\n'.join(r['lines']), flush=True)
