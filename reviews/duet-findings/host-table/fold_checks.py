"""Fold checks on ten host-table rows from every TESS sector on MAST's public bucket (SPOC 2-min, TESS-SPOC, QLP;
best product per sector, loaders shared with timing/ruwe_all_sectors.py).
Rows: R1094 and R1103 (which side of phase 0.5 the secondary is on), R1042, R1352, R1405, R1556 (P or 2P), and
R1796, R1724, R1624, R1749 (free secondary search). Each light curve is divided by a 1.5-d running median with
the primary masked, then folded on the adopted period and epoch (host-stars.csv; the epoch is re-centred on the
deepest box within +-0.02 phase). Reported: the primary's box depth; odd and even event depths; a free box scan
over phase 0.03-0.97 at three box widths (0.5, 1 and 1.5 times the tabled duration) giving the deepest dips with
S/N against the scatter of all box depths at that width (median and MAD), and the depth at the tabled secondary
phase and at 1 minus it. Needs numpy, pandas, astropy. Run from the repository root; prints to
host-table/fold-checks-output.txt and writes host-table/fold-checks.csv."""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'timing'))
import ruwe_all_sectors as R

HOST = 'reviews/2026-11-23-pipeline-and-survey-review/host-stars.csv'
IDS = ['R1094', 'R1103', 'R1042', 'R1352', 'R1405', 'R1556', 'R1796', 'R1724', 'R1624', 'R1749']
OUT = 'reviews/duet-findings/host-table/'


def curves(tic):
    ks = R.keys(tic); by = {}
    for k in ks:
        s, p = R.sector(k), R.product(k)
        if s not in by or ['spoc', 'tess-spoc', 'qlp'].index(p) < ['spoc', 'tess-spoc', 'qlp'].index(by[s][1]):
            by[s] = (k, p)
    out = {}
    for s, (k, p) in sorted(by.items()):
        try:
            r = R.load(k)
        except Exception:
            r = None
        if r is not None:
            out[s] = (p, r[0], r[1])
    return out


def boxdepth(ph, y, c, w):
    d = np.abs(((ph - c) + 0.5) % 1 - 0.5) < w / 2
    return (-np.mean(y[d]), np.std(y[d]) / np.sqrt(d.sum()), d.sum()) if d.sum() > 5 else (np.nan, np.nan, 0)


def main():
    h = pd.read_csv(HOST).set_index('review_id'); rows = []; L = []
    for rid in IDS:
        r = h.loc[rid]; tic = int(r.tic); P = float(r.adopted_period_days); t0 = float(r.adopted_epoch_btjd)
        Dd = float(r.duration_h) / 24
        lc = curves(tic)
        if not lc:
            L.append(f'{rid}: no light curves'); continue
        t = np.concatenate([v[1] for v in lc.values()])
        y = np.concatenate([R.flatten(v[1], v[2], P, t0, 1.6 * Dd) for v in lc.values()])
        ph = ((t - t0) / P) % 1
        # re-centre
        cs = np.linspace(-0.02, 0.02, 81); dd = [boxdepth(ph, y, c, Dd / P)[0] for c in cs]
        c0 = cs[int(np.nanargmax(dd))]; ph = (ph - c0) % 1
        t = t; cyc = np.floor((t - t0) / P - c0 + 0.5).astype(int)
        dp, dpe, _ = boxdepth(ph, y, 0.0, Dd / P)
        odd, even = (cyc % 2 == 1), (cyc % 2 == 0)
        do = boxdepth(ph[odd], y[odd], 0, Dd / P); de = boxdepth(ph[even], y[even], 0, Dd / P)
        noise = 1.4826 * np.median(np.abs(y - np.median(y)))
        scans = []
        for f in (0.5, 1.0, 1.5):
            w = f * Dd / P; lo = max(0.03, 0.75 * Dd / P + w / 2); grid = np.arange(lo, 1 - lo, w / 4)
            dep = np.array([boxdepth(ph, y, g, w)[0] for g in grid])
            ok = np.isfinite(dep); med = np.median(dep[ok]); mad = 1.4826 * np.median(np.abs(dep[ok] - med))
            for i in np.argsort(-np.nan_to_num(dep, nan=-1))[:40]:
                scans.append((grid[i], f, dep[i], (dep[i] - med) / mad))
        # keep distinct peaks
        scans.sort(key=lambda x: -x[3]); peaks = []
        for s in scans:
            if all(abs(((s[0] - p[0]) + 0.5) % 1 - 0.5) > 0.02 for p in peaks):
                peaks.append(s)
            if len(peaks) == 4:
                break
        sp = float(r.secondary_phase) if np.isfinite(r.secondary_phase) else np.nan
        at = {}
        for nm, g in (('tab', sp), ('mirror', 1 - sp), ('half', 0.5)):
            if np.isfinite(g):
                at[nm] = boxdepth(ph, y, g, Dd / P)
        # per-event depths at the primary and at the deepest off-primary dip
        evl = []
        for nm, g in (('pri', 0.0), ('dip', peaks[0][0])):
            n = np.floor((t - t0) / P - c0 - g + 0.5).astype(int)
            for k in np.unique(n):
                m = (n == k) & (np.abs(((ph - g) + 0.5) % 1 - 0.5) < 0.5 * Dd / P)
                if m.sum() >= 4:
                    sec = [s for s, v in lc.items() if v[1].min() - 0.1 <= t[m].mean() <= v[1].max() + 0.1][0]
                    evl.append(f"{nm} c{k} s{sec} {-np.mean(y[m]) * 1e3:.1f}")
        L_ev = '   events (kind cycle sector ppt): ' + ', '.join(evl)
        # out-of-eclipse harmonics of P on the unflattened curves (short periods only)
        harm = ''
        if P < 4:
            A1, A2 = [], []
            for s_, (p_, tt, ff) in lc.items():
                pp = ((tt - t0) / P - c0) % 1; keep = (np.abs(((pp) + 0.5) % 1 - 0.5) > 0.9 * Dd / P)
                if np.isfinite(r.secondary_phase):
                    keep &= np.abs(((pp - r.secondary_phase) + 0.5) % 1 - 0.5) > 0.9 * Dd / P
                tt, ff, pp = tt[keep], ff[keep] - 1, pp[keep]
                x = (tt - tt.mean()) / (np.ptp(tt) + 1e-9)
                M = np.vstack([np.ones_like(x), x, x ** 2, np.cos(2 * np.pi * pp), np.sin(2 * np.pi * pp), np.cos(4 * np.pi * pp), np.sin(4 * np.pi * pp)]).T
                cf_, res, *_ = np.linalg.lstsq(M, ff, rcond=None)
                sd = np.std(ff - M @ cf_) * np.sqrt(np.diag(np.linalg.inv(M.T @ M)))
                A1.append((cf_[3], sd[3])); A2.append((cf_[5], sd[5]))
            harm = ('   out-of-eclipse cos(2 pi phase) by sector (ppt): ' + ', '.join(f"{a * 1e3:+.2f}±{b * 1e3:.2f}" for a, b in A1) +
                    '; cos(4 pi phase): ' + ', '.join(f"{a * 1e3:+.2f}±{b * 1e3:.2f}" for a, b in A2))
        secs = sorted(lc); prods = sorted(set(v[0] for v in lc.values()))
        L.append(f"{rid} TIC {tic}: P {P} d, {len(secs)} sectors ({','.join(map(str, secs))}; {'/'.join(prods)}), epoch shift {c0 * P * 24:+.2f} h; "
                 f"primary {dp * 1e3:.1f} ± {dpe * 1e3:.1f} ppt (table {r.depth_ppt}); odd {do[0] * 1e3:.1f} ± {do[1] * 1e3:.1f} ({do[2]} pts), "
                 f"even {de[0] * 1e3:.1f} ± {de[1] * 1e3:.1f} ({de[2]} pts); odd-even {(do[0] - de[0]) / np.hypot(do[1], de[1]):+.1f} sigma")
        L.append("   deepest off-primary dips: " + '; '.join(f"phase {p:.3f} (box x{f}) {d * 1e3:.1f} ppt, S/N {z:.1f}" for p, f, d, z in peaks))
        L.append("   at phases: " + '; '.join(f"{nm} {g:.3f}: {v[0] * 1e3:.1f} ± {v[1] * 1e3:.1f} ppt" for nm, g, v in
                                            ((k, {'tab': sp, 'mirror': 1 - sp, 'half': 0.5}[k], v) for k, v in at.items())))
        rows.append(dict(review_id=rid, tic=tic, P_d=P, n_sectors=len(secs), sectors=' '.join(map(str, secs)), epoch_shift_h=round(c0 * P * 24, 3),
                         prim_ppt=round(dp * 1e3, 2), prim_err_ppt=round(dpe * 1e3, 2), odd_ppt=round(do[0] * 1e3, 2), odd_err=round(do[1] * 1e3, 2),
                         even_ppt=round(de[0] * 1e3, 2), even_err=round(de[1] * 1e3, 2),
                         best_dip_phase=round(peaks[0][0], 4), best_dip_ppt=round(peaks[0][2] * 1e3, 2), best_dip_snr=round(peaks[0][3], 1),
                         best_dip_box=peaks[0][1],
                         **{f'{k}_phase_ppt': round(v[0] * 1e3, 2) for k, v in at.items()},
                         **{f'{k}_phase_err': round(v[1] * 1e3, 2) for k, v in at.items()}))
        L.append(L_ev)
        if harm:
            L.append(harm)
        print('\n'.join(L[-5:])); sys.stdout.flush()
    pd.DataFrame(rows).to_csv(OUT + 'fold-checks.csv', index=False)
    open(OUT + 'fold-checks-output.txt', 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
