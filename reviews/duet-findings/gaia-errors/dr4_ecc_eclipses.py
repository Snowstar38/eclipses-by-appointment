"""Gaia DR4 eccentricities against the eclipses' own e cos w and e sin w.

Sample: the period-matched rows of reviews/2026-12-10-earthshine-dr4-p-or-2p/dr4-p-or-2p.csv
(|P_DR4/P - 1| < 1%) with a DR4 eccentricity error and a secondary eclipse detected at snr >= 7,
plus R1395 (EclipsingSpectroSB2, secondary at phase 0.507).

For each, every QLP sector up to s98 (KSPSAP flux, DET_FLUX in the newer QLP files; quality 0, divided by the sector median) is
fitted with two trapezoids sharing one ephemeris: free P, T0, and for each eclipse its depth,
total duration T14 and flat fraction T23/T14, plus the secondary's phase. Errors come from the
Jacobian scaled by the reduced chi^2 (at least 1).

    e cos w = (pi/2) (phase2 - 0.5)          (i near 90 deg; first order in e)
    e sin w = (T14_2 - T14_1) / (T14_2 + T14_1)
    e_ecl   = sqrt((e cos w)^2 + (e sin w)^2)

and the pull of DR4's e against e_ecl, (e_DR4 - e_ecl) / sqrt(sigma_DR4^2 + sigma_ecl^2).
Both sides are positive-definite, so near-circular orbits push the pulls positive. The phase is
the robust output; the duration columns (e sin w, e_ecl, pull) are a first look only: they
misread flat-bottomed and grazing eclipses (dr4_ecc_compare.py tests the phase alone).

usage: python3 dr4_ecc_eclipses.py [repo-root=.]   (NumPy, SciPy; network: TESS QLP on the
public S3 bucket, cached in ~/.cache/eba-qlp). Writes dr4-ecc-eclipses.csv next to this file.
"""
import csv, importlib.util, math, os, re, sys
import numpy as np
from scipy.optimize import least_squares

root = sys.argv[1] if len(sys.argv) > 1 else '.'
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('q', os.path.join(here, '..', 'ffi-pixels', 'qlp_lc.py'))
q = importlib.util.module_from_spec(spec); spec.loader.exec_module(q)


def sample():
    rows = list(csv.DictReader(open(os.path.join(root, 'reviews/2026-12-10-earthshine-dr4-p-or-2p/dr4-p-or-2p.csv'))))
    out = []
    for r in rows:
        P = float(r['adopted_period_days'])
        if not r['eccentricity'] or abs(float(r['period']) / P - 1) >= 0.01:
            continue
        m = re.search(r'secondary at phase ([\d.]+) \(snr ([\d.]+)', r['period_resolution'])
        if r['review_id'] == 'R1395':
            m2 = 0.5072
        elif m and float(m.group(2)) >= 7 and r['eccentricity_error']:
            m2 = float(m.group(1))
        else:
            continue
        out.append(dict(id=r['review_id'], tic=int(r['tic']), P=P, sol=r['solution_type'], e=float(r['eccentricity']),
                        se=float(r['eccentricity_error']) if r['eccentricity_error'] else float('nan'), ph2=m2))
    return out


def load(tic):
    T, F = [], []
    for s, p in q.sectors(tic):
        d = q.read(p, cols=('TIME', 'KSPSAP_FLUX', 'DET_FLUX', 'QUALITY'))
        k = 'KSPSAP_FLUX' if 'KSPSAP_FLUX' in d else 'DET_FLUX'
        if k not in d:
            continue
        ok = np.isfinite(d['TIME']) & np.isfinite(d[k]) & (d['QUALITY'] == 0)
        if ok.sum() < 100:
            continue
        f = d[k][ok]; T.append(d['TIME'][ok]); F.append(f / np.median(f))
    if not T:
        return None, None
    return np.concatenate(T), np.concatenate(F)


def trap(dt, depth, T14, fr):
    a = np.abs(dt); h14 = T14 / 2; h23 = fr * h14
    s = np.clip((h14 - a) / max(h14 - h23, 1e-6), 0, 1)
    return 1 - depth * s


def fit(t, f, P, ph2):
    nb = int(min(400, max(60, len(t) // 10)))
    x = ((t - t[0]) / P) % 1; idx = np.floor(x * nb).astype(int) % nb
    med = np.array([np.median(f[idx == i]) if (idx == i).sum() > 2 else 1.0 for i in range(nb)])
    i1 = int(np.argmin(med)); T0 = t[0] + (i1 + 0.5) / nb * P
    d1 = 1 - med[i1]
    # width: bins below half depth around i1
    def width(ic, d):
        w = 1
        while w < nb // 4 and (1 - med[(ic + w) % nb] > d / 2 or 1 - med[(ic - w) % nb] > d / 2):
            w += 1
        return max(2 * w / nb * P * 1.4, 3 * 0.0208)
    W1 = width(i1, d1)
    # secondary: search near the stated phase relative to the primary
    lo, hi = int((i1 + (ph2 - 0.06) * nb)), int((i1 + (ph2 + 0.06) * nb))
    cand = [(med[k % nb], k % nb) for k in range(lo, hi)]
    m2, i2 = min(cand); d2 = max(1 - m2, 1e-4); W2 = width(i2, d2)
    phs = ((i2 - i1) / nb) % 1
    win = max(W1, W2) * 1.2
    def dtp(p, tt, off):
        P_, T0_ = p[0], p[1]
        c = np.round((tt - T0_) / P_ - off)
        return tt - (T0_ + (c + off) * P_)
    keep = (np.abs(dtp([P, T0], t, 0)) < win) | (np.abs(dtp([P, T0], t, phs)) < win)
    tt, ff = t[keep], f[keep]
    def model(p):
        P_, T0_, a1, w1, r1, a2, w2, r2, o2, c = p
        return c * np.minimum(trap(dtp([P_, T0_], tt, 0), a1, w1, r1), trap(dtp([P_, T0_], tt, o2), a2, w2, r2))
    p0 = [P, T0, d1, W1 / 1.4, 0.3, d2, W2 / 1.4, 0.3, phs, 1.0]
    lb = [P * (1 - 2e-4), T0 - 0.1 * W1, 0, 0.01, 0, 0, 0.01, 0, phs - 0.03, 0.9]
    ub = [P * (1 + 2e-4), T0 + 0.1 * W1, 1, 0.5 * P, 0.98, 1, 0.5 * P, 0.98, phs + 0.03, 1.1]
    p0 = np.clip(p0, np.array(lb) + 1e-9, np.array(ub) - 1e-9)
    sig = 1.4826 * np.median(np.abs(ff - np.median(ff)))
    sig = max(sig, 1e-5)
    best = None
    for fr0 in (0.0, 0.3, 0.6):
        p0[4] = p0[7] = fr0
        r = least_squares(lambda p: (ff - model(p)) / sig, p0, bounds=(lb, ub), loss='soft_l1', f_scale=3, x_scale='jac')
        if best is None or r.cost < best.cost:
            best = r
    r = best
    res = (ff - model(r.x)) / sig; chi2 = float(np.mean(res ** 2))
    J = r.jac
    try:
        cov = np.linalg.inv(J.T @ J) * max(chi2, 1.0)
        err = np.sqrt(np.diag(cov))
    except np.linalg.LinAlgError:
        err = np.full(len(r.x), np.nan)
    return r.x, err, chi2, keep.sum()


def main():
    S = sample(); out = []
    for s in S:
        t, f = load(s['tic'])
        if t is None:
            print(s['id'], 'no QLP'); continue
        x, e, chi2, n = fit(t, f, s['P'], s['ph2'])
        P_, T0_, a1, w1, r1, a2, w2, r2, o2, c = x
        ecw = math.pi / 2 * (o2 - 0.5); secw = math.pi / 2 * e[8]
        esw = (w2 - w1) / (w2 + w1); sesw = 2 * math.sqrt((w1 * e[6]) ** 2 + (w2 * e[3]) ** 2) / (w1 + w2) ** 2
        ee = math.hypot(ecw, esw); see = math.sqrt((ecw * secw) ** 2 + (esw * sesw) ** 2) / max(ee, 1e-9)
        see = max(see, math.hypot(secw, sesw) if ee < 2 * math.hypot(secw, sesw) else see)
        pull = (s['e'] - ee) / math.hypot(s['se'], see) if np.isfinite(s['se']) else float('nan')
        row = dict(review_id=s['id'], tic=s['tic'], P=round(P_, 7), solution_type=s['sol'], e_dr4=round(s['e'], 4),
                   e_dr4_err=round(s['se'], 4), phase2=round(o2, 5), phase2_err=round(e[8], 5),
                   depth1=round(a1, 5), T14_1_h=round(w1 * 24, 3), T14_1_err_h=round(e[3] * 24, 3), flat1=round(r1, 3),
                   depth2=round(a2, 5), T14_2_h=round(w2 * 24, 3), T14_2_err_h=round(e[6] * 24, 3), flat2=round(r2, 3),
                   ecosw=round(ecw, 4), ecosw_err=round(secw, 4), esinw=round(esw, 4), esinw_err=round(sesw, 4),
                   e_ecl=round(ee, 4), e_ecl_err=round(see, 4), pull=round(pull, 2), chi2=round(chi2, 2), n_points=n)
        out.append(row); print(row, flush=True)
    with open(os.path.join(here, 'dr4-ecc-eclipses.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)


if __name__ == '__main__':
    main()
