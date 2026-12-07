"""How many day-long eclipses can the long-box search find on the circularised giants? An injection test.

giant_long_box.py searched the 401 main-search giants beyond the circularisation edge (fill 0.265-1, Gaia
significance >= 15, unfound, model depth >= 2 ppt) with long boxes at Gaia's conjunctions. Their isotropic eclipse
chance sums to 75, and the search's excess over its control is about ten systems. This injects, into each star's own
QLP light curves (the same files, binning, outlier cut, P/2-harmonic removal and box scan), a trapezoid eclipse at
conjunction B and runs the same candidate rule (two or more windows deeper than 1 ppt and than every control box,
on one period within 3 sigma_P of Gaia's).
Each trial draws the true conjunction from Gaia's errors (offset N(0, P/(pi sig)) at Gaia's epoch, period
N(P, sigma_P)), an impact parameter b uniform on 0-0.9 (duration = central duration x sqrt(1 - b^2), ingress a tenth
of it plus R2/(R1+R2) of it), and the depth the yield model gives the star (main-search-yield.csv depth_ppt), and
also at half and twice that depth. Stars the real search already flags (a candidate kind at the conjunctions or
the control) are left out, so an injection never sits on a real eclipse.
The efficiency at each star's model depth, weighted by its isotropic chance, gives the number of eclipsing systems
the search should find if every star's companion is the yield model's (main-sequence, minimum mass).
The expected finds are then set against the long-box finds by the companion's minimum mass, with the isotropic
chance and with the chance conditioned on the mass function (inclination_prior.py's posterior over cos i; flat q on
0.05-1 or Moe & Di Stefano's q, giant 1.0-2.0 Msun; the depth efficiency kept at the star's model depth). Stars the
real search flags take the mean efficiency of their model-depth bin.
Finds: the eclipsing giants the long-box search recovers or adds (the four catalogued eclipsers, R712, TIC 399188408,
331825104, 196915110 and F038 = TIC 369760020), and two tentative ones (Q005 = TIC 1535458, TIC 405869365).
Run from the repository root: python3 reviews/duet-findings/yield/giant_long_box_injection.py [trials per depth, default 3]
(or `summary` to redo the summary from the saved giant-long-box-injection.csv)
Needs numpy, pandas, astropy, tess-point; reads QLP from the public bucket (sectors <= 98).
Needs SciPy for the summary. Writes giant-long-box-injection.csv and giant-long-box-injection-output.txt.
"""
import os, sys, concurrent.futures as cf
import numpy as np, pandas as pd
sys.path.insert(0, 'reviews/duet-findings/yield')
import giant_long_box as G

HERE = 'reviews/duet-findings/yield/'
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)
NT = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] != 'summary' else 3
SCALES = (0.5, 1.0, 2.0)


def trap(x, tc, d, T, tau):
    ax = np.abs(x - tc); y = np.zeros_like(x)
    y[ax <= T / 2 - tau] = -d
    ing = (ax > T / 2 - tau) & (ax < T / 2); y[ing] = -d * (T / 2 - ax[ing]) / tau
    return y


def boxes(r, curves, kinds='AB'):
    """giant_long_box.one() on given curves: the deepest box in each conjunction and control window"""
    D0 = float(np.clip(r.dur_d, 0.6, 4.0))
    Ds = np.unique(np.clip(D0 * np.array([0.5, 0.7, 0.85, 1.0, 1.2]), 0.6, 4.0))
    ev = []
    for s, t, y in curves:
        x = (t - t.mean()) / 10; ph = 4 * np.pi * t / r.P
        A = np.vstack([np.ones_like(x), x, x ** 2, x ** 3, np.cos(ph), np.sin(ph)]).T
        c, *_ = np.linalg.lstsq(A, y, rcond=None); y = y - A[:, 4:] @ c[4:]
        cs, dep, dd, gain = G.scan(t, y, Ds)
        tm = t.mean()
        for kind in kinds:
            tc0 = G.conj(r, kind)
            n = np.round((tm - tc0) / r.P); tc = tc0 + n * r.P
            sig_c = np.hypot(r.P / (np.pi * max(r.significance, 1)), abs(n) * r.period_error)
            hw = float(np.clip(2 * sig_c, 1.5, r.P / 4))
            for lab, cc in (('', tc), ('ctl', tc + r.P / 4)):
                m = (np.abs(cs - cc) < hw) & np.isfinite(dep)
                if m.sum() < 0.6 * (2 * hw / 0.05): continue
                j = np.flatnonzero(m)[np.nanargmax(dep[m])]
                ev.append(dict(sector=s, kind=kind + lab, t=cs[j], depth=dep[j]))
    return pd.DataFrame(ev)


def candidate(r, e):
    if not len(e): return '', ''
    conj, ctl = e[e.kind.isin(['A', 'B'])], e[e.kind.isin(['Actl', 'Bctl'])]
    out, out_c = '', ''
    for k, other in (('A', ctl), ('B', ctl), ('Actl', conj), ('Bctl', conj)):
        thr = max(other.depth.max() if len(other) else 1.0, 1.0)
        ok, _ = G.hits(e[e.kind == k], thr, r.P, r.period_error)
        if ok:
            if k in 'AB': out += k
            else: out_c += k
    return out, out_c


def star(r):
    tic = int(r.tic)
    try:
        res = G.s2p(tic, float(r.ra), float(r.dec)); secs = sorted(set(int(x) for x in res[3] if int(x) <= 98))
    except Exception:
        secs = []
    curves = []
    for s in secs:
        L = G.load(tic, s)
        if L is not None: curves.append((s, L[0], L[1]))
    rows = []
    if not curves: return tic, rows, 'none'
    real, real_c = candidate(r, boxes(r, curves))
    if real or real_c: return tic, rows, 'flagged'
    rng = np.random.default_rng(tic)
    R2 = max(float(r.M2), 0.08) ** 0.8
    for sc in SCALES:
        for k in range(NT):
            dt0 = rng.normal(0, r.P / (np.pi * max(r.significance, 1)))
            Ptrue = rng.normal(r.P, r.period_error)
            b = rng.uniform(0, 0.9)
            T = r.dur_d * np.sqrt(1 - b * b); tau = min(T * (0.1 + R2 / (r.R1 + R2)), 0.45 * T)
            tB = G.conj(r, 'B') + dt0
            inj = []
            for s, t, y in curves:
                n = np.round((t.mean() - tB) / Ptrue)
                yy = y.copy()
                for m in (n - 1, n, n + 1):
                    yy = yy + trap(t, tB + m * Ptrue, 1e-3 * sc * r.depth_ppt, T, tau)
                inj.append((s, t, yy))
            cand, cand_c = candidate(r, boxes(r, inj))
            rows.append(dict(tic=tic, scale=sc, trial=k, depth_ppt=sc * r.depth_ppt, T14_h=24 * T, b=b, found='B' in cand, ctl=cand_c != ''))
    return tic, rows, 'tested'


FIRM = {294257329, 324424395, 280051953, 313617927, 188908998, 399188408, 331825104, 196915110, 369760020}
TENT = {1535458, 405869365}


def chance_post(r, rng, prior='flat', giants=(1.0, 2.0), n_i=2000, n_m=24, gam=0.0):
    """eclipse chance (b < 1 at either conjunction of a circular orbit) over the posterior of cos i given f"""
    from inclination_prior import r2, mds, G as GG, MSUN, RSUN, DAY
    ci = (np.arange(n_i) + 0.5) / n_i; si = np.sqrt(1 - ci * ci); num = den = 0.
    f = r.M2 ** 3 / (1.4 + r.M2) ** 2            # giant-edge.csv's M2 is the minimum at M1 = 1.4
    for M1 in rng.uniform(*giants, n_m):
        M2 = np.full(n_i, max(r.M2, 1e-3))
        for _ in range(120): M2 = (f * (M1 + M2) ** 2) ** (1 / 3) / si
        q = M2 / M1; dfdm = si ** 3 * (3 * M2 ** 2 * (M1 + M2) - 2 * M2 ** 3) / (M1 + M2) ** 3
        phi = ((q >= 0.05) & (q <= 1)) * q ** gam if prior == 'flat' else mds(q)
        w = phi / dfdm
        if w.sum() == 0: continue
        a = ((GG * (M1 + M2) * MSUN * (r.P * DAY) ** 2) / (4 * np.pi ** 2)) ** (1 / 3) / RSUN
        num += (w * (a * ci / (r.R1 + r2(M2)) < 1)).sum(); den += w.sum()
    return num / den if den > 0 else np.nan


def ell_ratio_draws(M2min, gam, n, rng):
    """draws of A_ell / A_pred(i = 90 deg, M1 = 1.4) over the posterior given f, prior q^gam on 0.05-1, M1 1-2"""
    ci = (np.arange(2000) + 0.5) / 2000; si = np.sqrt(1 - ci * ci)
    f = M2min ** 3 / (1.4 + M2min) ** 2; W, R = [], []
    for M1 in np.linspace(1.0, 2.0, 9):
        M2 = np.full(2000, M2min)
        for _ in range(100): M2 = (f * (M1 + M2) ** 2) ** (1 / 3) / si
        q = M2 / M1; dfdm = si ** 3 * (3 * M2 ** 2 * (M1 + M2) - 2 * M2 ** 3) / (M1 + M2) ** 3
        W.append(((q >= 0.05) & (q <= 1)) * q ** gam / dfdm)
        R.append((q * si ** 2 / (M1 + M2)) / (M2min / 1.4 / (1.4 + M2min)))   # q sin^2 i (R1/a)^3 at fixed P
    W, R = np.concatenate(W), np.concatenate(R)
    return rng.choice(R, size=n, p=W / W.sum()) if W.sum() > 0 else np.full(n, np.nan)


def ellipsoidal(t, rng):
    """The ellipsoidal light measures the inclination: A = 1.3 q (R1/a)^3 sin^2 i, so given f the in-phase amplitude
    over the minimum-mass, edge-on prediction is about sin i for small q (ellipsoidal_main.py: giants with P <= 28 d,
    significance >= 20). For the circularised giants there, the observed median of that ratio in each minimum-mass bin
    is set against its distribution under a q^gamma prior (draws of i from each star's posterior, plus its measured
    noise; 200 draws), and the long-box expectation is recomputed with that prior."""
    from scipy.stats import poisson
    e = pd.read_csv(HERE + 'ellipsoidal-main.csv')
    ge = pd.read_csv('reviews/duet-findings/circularisation/giant-edge.csv')[['tic', 'fill']]
    a = e.merge(ge, on='tic'); a = a[(a.fill >= 0.265) & (a.fill <= 1) & (a.sector_in_se > 0)].copy()
    a['r'] = a.A_inphase / a.A_pred
    bins = [(0, 0.6), (0.6, 0.85), (0.85, 10)]
    P_('')
    P_(f'Ellipsoidal light of the circularised giants with P <= 28 d ({len(a)}; ellipsoidal-main.csv): in-phase amplitude over the '
       f'edge-on minimum-mass prediction, observed median against the median under a q^gamma prior (90% range of 200 draws):')
    for gam in (0, 1, 2, 3):
        sims = np.array([ell_ratio_draws(r.M2, gam, 200, rng) + rng.normal(0, 1, 200) * r.sector_in_se / r.A_pred for r in a.itertuples()])
        parts = []
        for lo, hi in bins:
            mk = ((a.M2 >= lo) & (a.M2 < hi)).values; md = np.nanmedian(sims[mk], axis=0); obs = a[mk].r.median()
            parts.append(f'{lo}-{hi:g} Msun (n {mk.sum()}): obs {obs:.2f}, q^{gam} {np.median(md):.2f} ({np.percentile(md, 5):.2f}-{np.percentile(md, 95):.2f}), P(<=obs) {np.mean(md <= obs):.3f}')
        P_(f'   gamma {gam}: ' + '; '.join(parts))
    P_('Long-box expectation with the q^gamma prior (efficiency at the model depth):')
    for gam in (2, 3):
        p = np.array([chance_post(r, rng, gam=gam) for _, r in t.iterrows()])
        parts = []
        for lo, hi in [(0, 0.6), (0.6, 0.85), (0, 0.85), (0.85, 10)]:
            mk = ((t.M2 >= lo) & (t.M2 < hi)).values; ex = np.nansum(p[mk] * t.eff.values[mk]); fd = int((t.firm | t.tent).values[mk].sum())
            parts.append(f'{lo}-{hi:g}: {ex:.1f} expected, {fd} found (P {poisson.cdf(fd, ex):.1e})')
        P_(f'   gamma {gam}: ' + '; '.join(parts))


def summary(q, d):
    from scipy.stats import poisson
    t = q.copy()
    t['eff'] = t.tic.map(d[d.scale == 1.0].groupby('tic').found.mean())
    t['dbin'] = pd.cut(t.depth_ppt, [2, 3, 5, 10, 1e3])
    t['eff'] = t.eff.fillna(t.dbin.map(t.groupby('dbin', observed=False).eff.mean()).astype(float))
    rng = np.random.default_rng(3)
    t['p_flat'] = [chance_post(r, rng) for _, r in t.iterrows()]
    t['p_flat2'] = [chance_post(r, rng, giants=(1.0, 3.0)) for _, r in t.iterrows()]
    t['p_mds'] = [chance_post(r, rng, 'mds') for _, r in t.iterrows()]
    t['firm'] = t.tic.isin(FIRM); t['tent'] = t.tic.isin(TENT)
    P_('')
    P_('Expected long-box finds (efficiency at the model depth x chance) against the finds, by companion minimum mass:')
    P_('   M2 (Msun)   stars  isotropic  posterior flat q  (giant 1-3 Msun)  posterior MDS q   finds (+ tentative)   P(<= finds | flat)')
    for lo, hi in [(0, 0.6), (0.6, 0.85), (0.85, 1.2), (1.2, 10), (0, 0.85), (0.85, 10), (0, 10)]:
        x = t[(t.M2 >= lo) & (t.M2 < hi)]
        ef = np.nansum(x.p_flat * x.eff)
        P_(f'   {lo:4.2f}-{hi:<5g} {len(x):5d}  {np.sum(x.pgeo * x.eff):8.1f}  {ef:12.1f}  {np.nansum(x.p_flat2 * x.eff):14.1f}  '
           f'{np.nansum(x.p_mds * x.eff):14.1f}     {x.firm.sum():3d} (+{x.tent.sum()})          {poisson.cdf(x.firm.sum() + x.tent.sum(), ef):.1e}')
    P_(f'   (posterior chance blank where no q <= 1 meets f at 1-2 Msun: {t.p_flat.isna().sum()} stars, chance zero there)')
    ellipsoidal(t, rng)
    t.drop(columns='dbin').to_csv(HERE + 'giant-long-box-injection-stars.csv', index=False, float_format='%.4f')


def main():
    q = G.targets(401)
    P_(f'{len(q)} targets, isotropic chance summed {q.pgeo.sum():.1f}; {NT} trials at each of {SCALES} x the model depth')
    rows, state = [], {}
    with cf.ProcessPoolExecutor(4) as ex:
        for tic, rr, st in ex.map(star, [r for _, r in q.iterrows()]):
            rows += rr; state[tic] = st
    d = pd.DataFrame(rows); d.to_csv(HERE + 'giant-long-box-injection.csv', index=False, float_format='%.4f')
    q['state'] = q.tic.map(state)
    P_('stars: ' + ', '.join(f'{k} {v}' for k, v in q.state.value_counts().items()))
    t = q[q.state == 'tested'].set_index('tic')
    for sc in SCALES:
        e = d[d.scale == sc].groupby('tic').found.mean()
        w = t.pgeo.reindex(e.index)
        P_(f'   depth x {sc}: recovered {100 * d[d.scale == sc].found.mean():.0f}% of injections; chance-weighted efficiency {np.sum(w * e) / w.sum():.2f}; '
           f'control flagged in {100 * d[d.scale == sc].ctl.mean():.0f}%')
    e1 = d[d.scale == 1.0].groupby('tic').found.mean()
    t['eff'] = e1
    # efficiency against depth, duration and sectors
    P_('')
    P_('efficiency at the model depth by model depth:')
    for lo, hi in [(2, 3), (3, 5), (5, 10), (10, 1e3)]:
        x = t[(t.depth_ppt >= lo) & (t.depth_ppt < hi)]
        P_(f'   {lo}-{hi:g} ppt: {len(x)} stars, efficiency {x.eff.mean():.2f}, chance summed {x.pgeo.sum():.1f}, expected finds {np.sum(x.pgeo * x.eff):.1f}')
    P_('by central duration:')
    for lo, hi in [(0, 48), (48, 72), (72, 1e3)]:
        x = t[(24 * t.dur_d >= lo) & (24 * t.dur_d < hi)]
        P_(f'   {lo}-{hi:g} h: {len(x)} stars, efficiency {x.eff.mean():.2f}')
    fl = q[q.state == 'flagged']; no = q[q.state == 'none']
    exp_t = np.sum(t.pgeo * t.eff)
    P_('')
    P_(f'expected finds among the {len(t)} tested stars: {exp_t:.1f} (chance {t.pgeo.sum():.1f}); the {len(fl)} flagged stars carry chance {fl.pgeo.sum():.1f}, '
       f'the {len(no)} without light curves {no.pgeo.sum():.1f}')
    summary(q, d)
    open(HERE + 'giant-long-box-injection-output.txt', 'w').write('\n'.join(OUT) + '\n')


def summary_only():
    q = G.targets(401)
    d = pd.read_csv(HERE + 'giant-long-box-injection.csv')
    OUT.extend(open(HERE + 'giant-long-box-injection-output.txt').read().split('\n')[:21])
    summary(q, d)
    open(HERE + 'giant-long-box-injection-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    summary_only() if len(sys.argv) > 1 and sys.argv[1] == 'summary' else main()
