"""How honest are the eclipse-time errors behind the timing claims? Intra-sector scatter test.

Inside one TESS sector (about 27 d) no slow timing term (light travel, apsidal motion, period
change, a period error) does more than tilt the times, so a straight line per sector (its own
offset and slope, i.e. its own local period) leaves only noise and curvature from orbits
shorter than about 100 d. The scatter about that line, against the quoted errors, gives each
sector's error inflation f = sqrt(chi2 / (n - 2)); a pooled f per star and eclipse kind follows,
plus the extra white jitter that brings the pooled chi2 to its degrees of freedom. Sectors with
fewer than 4 events of a kind are skipped. A model comparison quoted with the formal errors
keeps its significance divided by f^2 (delta chi2 / f^2).

Tables (all in the repository): timing/etv4-times.csv and timing/ffi-times.csv (R371, R423,
R630, R660), timing/ruwe-all-sectors-events.csv (ten astrometric-flag R systems),
expanded-search/r1850-all-sectors-times.csv and r1842-all-sectors-times.csv,
timing/r623-events-earthshine.csv, triples/r969-times.csv, triples/a95-events.csv,
triples/fable-r1003/r1003_events_clock_corrected.csv (deep events, depth > 50 ppt).
usage (from the repository root): python3 reviews/duet-findings/timing/intra_sector_noise.py
"""
import math
import numpy as np
import pandas as pd

D = 'reviews/duet-findings/'


def tables():
    out = []
    e = pd.read_csv(D + 'timing/etv4-times.csv')
    for rid, g in e.groupby('rid'):
        out.append((rid, 'QLP etv4 pri', g.sector.values, g.cycle.values, g.t_mid_btjd.values, g.err_s.values))
    f = pd.read_csv(D + 'timing/ffi-times.csv')
    for rid, g in f.groupby('rid'):
        out.append((rid, 'FFI pri', g.sector.values, g.cycle.values, g.t_mid_btjd.values, g.err_s.values))
    r = pd.read_csv(D + 'timing/ruwe-all-sectors-events.csv')
    if 'best' in r:
        r = r[r.best.astype(str) == 'True']
    for (rid, k), g in r.groupby(['review_id', 'kind']):
        out.append((rid, f'all-sectors {k}', g.sector.values, g.cycle.values, g.btjd.values, g.err_d.values * 86400))
    for rid, fn in (('R1850', 'expanded-search/r1850-all-sectors-times.csv'), ('R1842', 'expanded-search/r1842-all-sectors-times.csv')):
        x = pd.read_csv(D + fn)
        for k, g in x.groupby('kind'):
            out.append((rid, f'TESS-SPOC {k}', g.sector.values, g.cycle.values, g.btjd.values, g.err_d.values * 86400))
    x = pd.read_csv(D + 'timing/r623-events-earthshine.csv')
    for k, g in x.groupby('family'):
        out.append(('R623', f'Earthshine {k}', g.sector.values, g.epoch.values, g.t_btjd.values, g.sigma_d.values * 86400))
    x = pd.read_csv(D + 'triples/r969-times.csv')
    for k, g in x.groupby('kind'):
        out.append(('R969', f'{k}', g.sector.values, g.cycle.values, g.btjd.values, g.err_d.values * 86400))
    x = pd.read_csv(D + 'triples/a95-events.csv')
    for k, g in x.groupby('kind'):
        out.append(('A95', f'{k}', g.sector.values, g.cycle.values, g.t_btjd.values, g.err_d.values * 86400))
    x = pd.read_csv(D + 'triples/fable-r1003/r1003_events_clock_corrected.csv'); x = x[x.depth_ppt > 50]
    out.append(('R1003', 'deep pri', x.sector.values, x.epoch.values, x.t_btjd.values, x.sigma_d.values * 86400))
    return out


def per_sector(sec, cyc, t, err):
    rows = []; chis = 0.0; dof = 0; res_all = []; err_all = []
    for s in np.unique(sec):
        m = sec == s
        if m.sum() < 4:
            continue
        E = cyc[m].astype(float); y = t[m] * 86400; w = 1 / err[m] ** 2
        B = np.column_stack([np.ones_like(E), E - E.mean()])
        c = np.linalg.solve(B.T @ (B * w[:, None]), B.T @ (w * y)); r = y - B @ c
        chi = float((r ** 2 * w).sum()); n = int(m.sum())
        rows.append((int(s), n, float(np.median(err[m])), float(r.std(ddof=2)), math.sqrt(chi / (n - 2))))
        chis += chi; dof += n - 2; res_all += list(r); err_all += list(err[m])
    return rows, chis, dof, np.array(res_all), np.array(err_all)


def offsets(sec, cyc, t, err):
    keep = np.isin(sec, [s for s in np.unique(sec) if (sec == s).sum() >= 2])
    sec, cyc, t, err = sec[keep], cyc[keep].astype(float), t[keep] * 86400, err[keep]
    secs = np.unique(sec)
    if len(secs) == 0 or len(t) - len(secs) - 1 < 1:
        return None, 0
    B = np.column_stack([cyc - cyc.mean()] + [(sec == s).astype(float) for s in secs]); w = 1 / err ** 2
    c = np.linalg.lstsq(B * np.sqrt(w)[:, None], t * np.sqrt(w), rcond=None)[0]
    dof = len(t) - len(secs) - 1
    return math.sqrt(float(((t - B @ c) ** 2 * w).sum()) / dof), dof


def jitter(res, err, dof):
    lo, hi = 0.0, 1e4
    if (res ** 2 / err ** 2).sum() <= dof:
        return 0.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if (res ** 2 / (err ** 2 + mid ** 2)).sum() > dof:
            lo = mid
        else:
            hi = mid
    return lo


print(f"{'star':6s} {'times':22s} {'sectors':>7s} {'n':>4s} {'median err':>10s} {'rms about lines':>15s} {'pooled f':>8s} {'jitter':>7s} {'f_offset (dof)':>15s}   per-sector f")
summary = []
for rid, lab, sec, cyc, t, err in tables():
    rows, chis, dof, res, er = per_sector(np.asarray(sec), np.asarray(cyc), np.asarray(t, float), np.asarray(err, float))
    fo, dfo = offsets(np.asarray(sec), np.asarray(cyc), np.asarray(t, float), np.asarray(err, float))
    fos = f"{fo:8.2f} ({dfo:3d})" if fo else f"{'':15s}"
    if not rows:
        if fo:
            print(f"{rid:6s} {lab:22s} {'':>7s} {'':>4s} {np.median(err):8.1f} s {'':>15s} {'':>8s} {'':>7s} {fos}")
            summary.append(dict(star=rid, times=lab, sectors=0, n=0, median_err_s=round(float(np.median(err)), 1), rms_s='', pooled_f='', jitter_s='', f_offset=round(fo, 2)))
        continue
    f = math.sqrt(chis / dof); j = jitter(res, er, dof)
    n = sum(r[1] for r in rows)
    print(f"{rid:6s} {lab:22s} {len(rows):7d} {n:4d} {np.median(er):8.1f} s {res.std():13.1f} s {f:8.2f} {j:5.0f} s {fos}   " +
          ' '.join(f"s{r[0]}:{r[4]:.1f}" for r in rows))
    summary.append(dict(star=rid, times=lab, sectors=len(rows), n=n, median_err_s=round(float(np.median(er)), 1),
                        rms_s=round(float(res.std()), 1), pooled_f=round(f, 2), jitter_s=round(j, 1), f_offset=round(fo, 2) if fo else ''))
pd.DataFrame(summary).to_csv(D + 'timing/intra-sector-noise.csv', index=False)
