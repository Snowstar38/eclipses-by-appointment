"""Are the 19 probable systems that ZTF's free-phase search does not show really absent in ZTF, or missed?
ZTF's free-phase box search (ztf_eclipse_check.py) fails on a variable star even when the eclipse is there: its
z is standardised against all phases and p_trial against 40 other periods, and a spotted or pulsating star scores
high at every period. Here the eclipse phase is fixed from TESS instead, and the period's error is carried to ZTF.
TESS: every light curve on MAST's public bucket through sector 110 (novelty/dr4_eb_period_check.lightcurve;
flattened with a 2-d running median). A box of the tabled duration (else the best of 0.03-0.15 P, at most 0.6 d)
is scanned over phase and over periods within +-max(2e-4 P, 0.3 D / span) of the catalogue period; the best gives
T0 (the epoch nearest the middle of the TESS data), P_T, the depth and its error. sigma_P is the half range of the
periods whose z stays within 1 of the maximum (at least 0.02 D / span).
ZTF: the target source (ztf_lc.lightcurves within 2"), g and r separately normalised by their median in each
observing season (gaps over 60 d), then stacked. At each ZTF time the predicted phase from (T0, P_T); in-eclipse
points lie within 0.4 D of a predicted primary, baseline points 0.75-2.5 D from it on either side, so ellipsoidal
or reflection light cancels to first order. The measured depth is baseline median minus in-eclipse median (one
wild ZTF point cannot make it), its error 1.25 times the baseline scatter over the root of the in-eclipse count, and phase drift is the predicted time error at ZTF's
mean epoch, n sigma_P (n the cycle count from T0). The verdict compares the depth with the depth expected on the
target (the TESS depth over its 21" share of the ZTF r flux, ztf-eclipse-check-probable.csv's target_share):
`seen` where depth/error >= 5 and points below half the expected depth fall on at least 3 nights; `absent` where the drift is under 0.25 D, there are at least 8 in-eclipse points,
and the depth is below a third of the expected depth at 3 sigma (depth + 3 err < expected / 3); otherwise
`drift` (drift >= 0.25 D) or `untested`. For every row not `seen` the ZTF light is also searched for the
best box at periods within +-3 sigma_P of P_T and at 2 P_T, reported as z with its phase offset from TESS's; a
best box at P_T with z >= 7 within 0.5 D + drift of TESS's phase, and beating the same phase-restricted search at
40 trial periods within 0.8-1.25 P_T (free_p_null <= 0.05), makes the row `seen at the TESS phase (free box)`.
n_in_uniform is the in-eclipse count ZTF would have if its times were spread evenly over the orbit; ZTF observes
from one site at night, so a period near a whole number of days can leave an eclipse unsampled.
Needs numpy, pandas, pyarrow, fsspec, aiohttp, astropy, astropy-healpix. Run from the repository root:
python reviews/duet-findings/ztf/ztf_unseen_epoch.py [confirmed]; writes reviews/duet-findings/ztf/ztf-unseen-epoch.csv
(ztf-unseen-epoch-confirmed.csv for the 16 confirmed systems the free-phase search does not show, the control) and
prints reviews/duet-findings/ztf/ztf-unseen-epoch-output.txt (-confirmed-output.txt)."""
import importlib.util, sys, concurrent.futures as cf
import numpy as np, pandas as pd


def mod(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


ze = mod('ze', 'reviews/duet-findings/ztf/ztf_eclipse_check.py'); zl = ze.zl
ch = mod('ch', 'reviews/duet-findings/novelty/dr4_eb_period_check.py')
UNSEEN_CONFIRMED = ('R624 R630 R643 R651 R1054 R1091 R1168 R1179 R1222 R1236 R1338 R1358 R1381 R1410 R1487 '
                    'R1496').split()   # the control: confirmed systems the free-phase search does not show
UNSEEN = ('R603 R628 R670 R1026 R1337 R1537 R1597 R1598 R1616 R1628 R1638 R1641 R1642 R1665 R1674 R1685 R1701 '
          'R1763 R1778').split()


def box_scan(t, y, P, D, nph=2000, near=None):
    """Best box (depth over its error) of width D at period P: (z, phase of centre, depth, err); with
    near = (time, tolerance in days) only centres within the tolerance of that time's phase count."""
    ph = (t / P) % 1; w = D / P
    sig = 1.4826 * np.median(np.abs(y - np.median(y)))
    c = np.arange(nph) / nph
    best = (-np.inf, np.nan, np.nan, np.nan)
    o = np.argsort(ph); ps, ys = ph[o], y[o]
    ps2 = np.r_[ps, ps + 1]; cs = np.r_[0, np.cumsum(np.r_[ys, ys])]
    lo = np.searchsorted(ps2, c - w / 2 + 1); hi = np.searchsorted(ps2, c + w / 2 + 1)
    n = hi - lo; s = cs[hi] - cs[lo]
    ok = n >= 3
    if near is not None:
        ok &= np.abs(((c - (near[0] / P) % 1 + 0.5) % 1) - 0.5) * P < near[1]
    dep = np.where(ok, -s / np.maximum(n, 1), np.nan); z = dep / (sig / np.sqrt(np.maximum(n, 1)))
    if np.isfinite(z).any() and ok.any():
        i = np.nanargmax(z); best = (z[i], c[i], dep[i], sig / np.sqrt(n[i]))
    return best


def tess_ephem(t, y, P, D):
    span = np.ptp(t); half = max(2e-4 * P, 0.3 * D * P / span); step = 0.02 * D * P / span
    Ps = np.arange(P - half, P + half + step / 2, step)
    zs = np.array([box_scan(t, y, Q, D)[0] for Q in Ps])
    k = np.nanargmax(zs); Q = Ps[k]
    z, c, dep, err = box_scan(t, y, Q, D)
    ok = Ps[zs >= zs[k] - 1]; sP = max((ok.max() - ok.min()) / 2, 0.02 * D * Q / span)
    tm = np.median(t); n0 = np.round((tm - c * Q) / Q); T0 = (n0 + c) * Q
    return dict(P_T=Q, sigma_P=sP, T0=T0, tess_z=z, tess_depth=dep, tess_err=err, tess_span=span)


def seasons(t):
    o = np.argsort(t); g = np.r_[0, np.cumsum(np.diff(t[o]) > 60)]
    s = np.empty_like(g); s[o] = g; return s


def ztf_target(ra, dec):
    rows = [r for r in zl.lightcurves(ra, dec, 30.0) if r['sep'] < 2.0 and len(r['t']) >= 20]
    T, Y = [], []
    for r in rows:
        f = 10 ** (-0.4 * (r['mag'] - np.median(r['mag'])))
        s = seasons(r['t'])
        for k in np.unique(s):
            m = s == k
            if m.sum() >= 5:
                T.append(r['t'][m]); Y.append(f[m] / np.median(f[m]) - 1)
    if not T:
        return None, None
    return np.concatenate(T), np.concatenate(Y)


def one(r):
    try:
        return _one(r)
    except Exception as e:
        return dict(row_id=r.row_id, verdict=f'error ({type(e).__name__}: {e})'[:120])


def _one(r):
    P = r.eclipse_period_d
    out = dict(row_id=r.row_id, tic=int(r.tic), G=r.gaia_g_mag, P_cat=P, tess_table_depth_ppt=r.dep,
               target_share=r.target_share)
    t, y, used = ch.lightcurve(int(r.tic))
    if t is None:
        return dict(out, verdict='no TESS light curve')
    if np.isfinite(r.primary_duration_h):
        Ds = [r.primary_duration_h / 24]
    else:
        Ds = [min(f * P, 0.6) for f in (0.03, 0.06, 0.1, 0.15)]
    best = None
    for D in Ds:
        e = tess_ephem(t, y, P, D)
        if best is None or e['tess_z'] > best[1]['tess_z']:
            best = (D, e)
    D, e = best
    out.update(sectors=' '.join(map(str, used)), D_d=round(D, 4), P_T=e['P_T'], sigma_P=e['sigma_P'],
               T0=round(e['T0'], 5), tess_z=round(e['tess_z'], 1), tess_depth_ppt=round(1e3 * e['tess_depth'], 1))
    zt, zy = ztf_target(r.ra_deg, r.dec_deg)
    if zt is None:
        return dict(out, verdict='target not in ZTF')
    n = np.round((zt - e['T0']) / e['P_T']); dt = zt - (e['T0'] + n * e['P_T'])
    drift = abs(np.mean(n)) * e['sigma_P']
    inn = np.abs(dt) < 0.4 * D; base = (np.abs(dt) > 0.75 * D) & (np.abs(dt) < 2.5 * D)
    exp = r.dep / r.target_share if np.isfinite(r.target_share) and r.target_share > 0 else r.dep
    out.update(ztf_pts=len(zt), ztf_span_d=round(np.ptp(zt)), n_in=int(inn.sum()), n_base=int(base.sum()),
               n_in_uniform=round(len(zt) * 0.8 * D / e['P_T'], 1),
               drift_d=round(drift, 3), drift_over_D=round(drift / D, 2), expected_ppt=round(exp, 1))
    if inn.sum() >= 3 and base.sum() >= 5:
        b0 = np.median(zy[base]); sb = 1.4826 * np.median(np.abs(zy[base] - b0))
        dep = b0 - np.median(zy[inn]); err = 1.2533 * sb / np.sqrt(inn.sum())
        low = b0 - zy[inn] > 0.5e-3 * exp
        out.update(ztf_depth_ppt=round(1e3 * dep, 1), ztf_err_ppt=round(1e3 * err, 1), snr=round(dep / err, 1),
                   in_pts_below_half=int(low.sum()), nights_below_half=len(np.unique(np.floor(zt[inn][low] + 0.3))))
    else:
        dep = err = np.nan
    if np.isfinite(dep) and dep / err >= 5 and out['nights_below_half'] >= 3:
        v = 'seen'
    elif drift < 0.25 * D and inn.sum() >= 8 and np.isfinite(dep) and dep + 3 * err < 1e-3 * exp / 3:
        v = 'absent'
    elif drift >= 0.25 * D:
        v = 'drift'
    else:
        v = 'untested'
    out['verdict'] = v
    if v in ('drift', 'absent', 'untested'):
        res = []
        tol = (0.5 * D + drift)
        for mult in (1, 2):
            Pm = mult * e['P_T']; w = 3 * mult * e['sigma_P']; st = 0.05 * D * Pm / max(np.ptp(zt), 1)
            for Q in np.arange(Pm - w, Pm + w + st / 2, st):
                z, c, d_, _ = box_scan(zt, zy, Q, D)
                res.append((z, Q, c, d_, mult))
        # the best box at P_T (+-3 sigma_P) whose phase lies within 0.5 D + drift of TESS's
        Pm = e['P_T']; w = 3 * e['sigma_P']; st = 0.05 * D * Pm / max(np.ptp(zt), 1)
        rz = [box_scan(zt, zy, Q, D, near=(e['T0'], tol))[0] for Q in np.arange(Pm - w, Pm + w + st / 2, st)]
        out['tess_phase_z'] = round(np.nanmax(rz), 1) if np.isfinite(rz).any() else np.nan
        z, Q, c, d_, mult = max(res, key=lambda x: x[0])
        tq = ((e['T0'] / Q) % 1); off = ((c - tq + 0.5) % 1) - 0.5
        # null: the same box at TESS's phase (+- the allowed offset) for 40 trial periods within 0.8-1.25 P_T
        rng = np.random.default_rng(7); nz = []
        while len(nz) < 40:
            x = e['P_T'] * np.exp(rng.uniform(np.log(0.8), np.log(1.25)))
            if abs(x / e['P_T'] - 1) < 0.01:
                continue
            w = 3 * e['sigma_P'] * x / e['P_T']; st = 0.05 * D * x / max(np.ptp(zt), 1); bz = -np.inf
            for Q2 in np.arange(x - w, x + w + st / 2, st):
                z2 = box_scan(zt, zy, Q2, D, near=(e['T0'], tol))[0]
                if z2 > bz:
                    bz = z2
            nz.append(bz)
        out['free_p_null'] = round((1 + np.sum(np.array(nz) >= out['tess_phase_z'])) / 41, 3)
        out.update(free_z=round(z, 1), free_P=Q, free_mult=mult, free_depth_ppt=round(1e3 * d_, 1),
                   free_phase_off=round(off, 4))
        if out['tess_phase_z'] >= 7 and out['free_p_null'] <= 0.05:
            out['verdict'] = 'seen at the TESS phase (free box)'
    return out


def sample(tier='probable'):
    d = ze.sample(tier)
    p = pd.read_csv(f'reviews/duet-findings/ztf/ztf-eclipse-check-{tier}.csv')[['row_id', 'target_share']]
    d = d.merge(p, on='row_id', how='left')
    return d[d.row_id.isin(UNSEEN if tier == 'probable' else UNSEEN_CONFIRMED)]


if __name__ == '__main__':
    from types import SimpleNamespace
    tier = 'confirmed' if sys.argv[1:2] == ['confirmed'] else 'probable'
    args = [a for a in sys.argv[1:] if a != 'confirmed']
    s = sample(tier)
    if args:
        s = s[s.row_id.isin(args)]
    with cf.ProcessPoolExecutor(6) as ex:
        res = list(ex.map(one, [SimpleNamespace(**r) for r in s.to_dict('records')]))
    o = pd.DataFrame(res)
    if not args:
        o.to_csv('reviews/duet-findings/ztf/ztf-unseen-epoch' + ('-confirmed' if tier == 'confirmed' else '') + '.csv', index=False)
    pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
    print(o.to_string(index=False))
