"""Which catalogue tertiaries cross their eclipsing pair's orbit, and a search of their TESS light curves for the dips
a crossing makes.

Sample: the 129 catalogue triples with a Gaia DR4 astrometric outer orbit (P_out > 10 P_in, one solution per system;
errata's join reviews/2026-12-08-errata-run98-asks/dr4-orbits.csv). At either conjunction the tertiary passes
the pair at a distance between a_out(1 - e) and a_out(1 + e); a crossing of the disc of the pair's orbit (radius
a_in + R3) needs r |cos i_out| < a_in + R3 (M_tot 2.5, M12 1.8 Msun, R3 1.5 Rsun, r = a_out). prob = share of
i_out ~ N(i, sigma) that satisfies it.
Search (prob >= 0.5): SPOC/TESS-SPOC/QLP light curves (yield/tess_gaia_fold.py's loader, 2-d running median), the inner
eclipses folded out on the catalogue period (outer_conjunctions.residual), 0.5 d trimmed after every gap > 0.5 d.
Running means over 2 h and 6 h; an event is a run of means below -5 robust sigma (sigma of the same running mean over
the star's whole residual light curve) lasting >= 1 h, its centre and depth listed. `expect` gives the passages expected inside the data and the recovery of
an injected 4-h, 5-ppt dip.
Run from the repository root:
  python3 reviews/duet-findings/triples/tertiary_crossings.py           # geometry for all 129 + search; writes the CSVs
  python3 reviews/duet-findings/triples/tertiary_crossings.py expect    # writes tertiary-crossings-expected.csv
  python3 reviews/duet-findings/triples/tertiary_crossings.py summary   # writes tertiary-crossings-output.txt"""
import sys, numpy as np, pandas as pd
sys.argv_ = list(sys.argv); sys.argv = sys.argv[:1]
sys.path.insert(0, 'reviews/duet-findings/triples')
from outer_conjunctions import residual
sys.argv = sys.argv_
G = 2.959122e-4; RS = 0.00465047
HERE = 'reviews/duet-findings/triples/'


def geometry():
    d = pd.read_csv('reviews/2026-12-08-errata-run98-asks/dr4-orbits.csv')
    a = d[d.inclination.notna() & (d.nss_solution_type != 'EclipsingBinary')].copy()
    a['ifold'] = np.where(a.inclination > 90, 180 - a.inclination, a.inclination)
    t = a[a.period / a.eclipse_period_d > 10].sort_values('significance', ascending=False).drop_duplicates('row_id')
    rng = np.random.default_rng(0); out = []
    for _, r in t.iterrows():
        aout = (G * 2.5 * r.period ** 2 / (4 * np.pi ** 2)) ** (1 / 3); ain = (G * 1.8 * r.eclipse_period_d ** 2 / (4 * np.pi ** 2)) ** (1 / 3)
        si = r.inclination_error if np.isfinite(r.inclination_error) else 5.0
        ii = rng.normal(r.ifold, si, 20000); ii = np.where(ii > 90, 180 - ii, ii)
        lim = np.degrees(np.arccos((ain + 1.5 * RS) / aout))
        out.append(dict(row_id=r.row_id, tic=int(r.tic), solution=r.nss_solution_type, significance=r.significance, P_in=r.eclipse_period_d,
                        P_out=r.period, sP_out=r.period_error, e_out=r.eccentricity, i_out=r.ifold, si_out=si, i_needed=lim,
                        prob=np.mean(ii > lim), a_in_au=ain, a_out_au=aout,
                        crossing_d=2 * (ain + 1.5 * RS) / (2 * np.pi * aout / r.period)))
    return pd.DataFrame(out).sort_values('prob', ascending=False)


def events(t, y):
    gap = np.r_[True, np.diff(t) > 0.5]; start = t[gap]; endi = np.r_[np.where(gap)[0][1:] - 1, len(t) - 1]; end = t[endi]
    keep = np.ones(len(t), bool)
    for s, e in zip(start, end): keep &= ~(((t >= s) & (t < s + 0.5)) | ((t > e - 0.5) & (t <= e)))
    t, y = t[keep], y[keep]
    ev = []
    for w in (2 / 24, 6 / 24):
        cs = np.r_[0, np.cumsum(y)]; lo = np.searchsorted(t, t - w / 2); hi = np.searchsorted(t, t + w / 2)
        n = hi - lo; ok = n >= 4; m = np.where(ok, (cs[hi] - cs[lo]) / np.maximum(n, 1), 0)
        sd = 1.4826 * np.median(np.abs(m[ok] - np.median(m[ok])))
        z = np.where(ok, (m - np.median(m[ok])) / sd, 0)
        bad = z < -5
        i = 0
        while i < len(t):
            if bad[i]:
                j = i
                while j + 1 < len(t) and bad[j + 1] and t[j + 1] - t[j] < 0.1: j += 1
                if t[j] - t[i] >= 1 / 24:
                    k = i + np.argmin(z[i:j + 1])
                    ev.append(dict(window_h=round(w * 24), t_min=t[k], start=t[i], end=t[j], z=z[k], depth_ppt=-1e3 * m[k]))
                i = j + 1
            else:
                i += 1
    E = pd.DataFrame(ev)
    if len(E):   # merge 2-h and 6-h detections of one dip
        E = E.sort_values('z').reset_index(drop=True); used = np.zeros(len(E), bool); keepE = []
        for k in range(len(E)):
            if used[k]: continue
            near = (np.abs(E.t_min - E.t_min[k]) < 0.5); used |= near.values; keepE.append(k)
        E = E.loc[keepE].sort_values('t_min')
    return E, t.min(), t.max(), len(t)


def search(C):
    rows = []
    for _, c in C[C.prob >= 0.5].iterrows():
        res = residual(c.tic, c.P_in)
        if res is None: print(c.row_id, 'no light curves', flush=True); continue
        t, y, *_ = res
        E, t0, t1, n = events(t, y)
        print(f'{c.row_id}: {n} points, BTJD {t0:.0f}-{t1:.0f}, {len(E)} events', flush=True)
        for _, e in E.iterrows():
            rows.append(dict(row_id=c.row_id, tic=c.tic, P_out=c.P_out) | dict(e))
    return pd.DataFrame(rows)


def expect():
    """Expected conjunction passages inside the TESS data (random outer phase, conjunctions half an orbit apart, a
    passage counted when data fall within half a crossing time, capped at 10 d, of it) and the search's recovery of a
    4-h, 5-ppt box injected at 20 random data times."""
    C = pd.read_csv(HERE + 'tertiary-crossings-geometry.csv'); rng = np.random.default_rng(3); rows = []
    for _, c in C[C.prob >= 0.5].iterrows():
        r = residual(int(c.tic), c.P_in)
        if r is None: continue
        t, y = r[0], r[1]; n = []
        for _ in range(400):
            ph = rng.uniform(0, c.P_out); cnt = 0
            for off in (0, c.P_out / 2):
                for kk in np.arange(np.floor((t.min() - ph - off) / c.P_out) - 1, np.ceil((t.max() - ph - off) / c.P_out) + 1):
                    if np.any(np.abs(t - (ph + off + kk * c.P_out)) < min(c.crossing_d, 20) / 2): cnt += 1
            n.append(cnt)
        hit = 0
        for _ in range(20):
            tc = rng.choice(t); yy = y.copy(); yy[np.abs(t - tc) < 2 / 24] -= 0.005
            E, *_ = events(t, yy); hit += bool(len(E) and np.any(np.abs(E.t_min - tc) < 0.2))
        rows.append(dict(row_id=c.row_id, prob=c.prob, passages=np.mean(n), expected=c.prob * np.mean(n), recovery=hit / 20))
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(HERE + 'tertiary-crossings-expected.csv', index=False, float_format='%.4g')


def summary():
    C = pd.read_csv(HERE + 'tertiary-crossings-geometry.csv'); E = pd.read_csv(HERE + 'tertiary-crossings-events.csv')
    X = pd.read_csv(HERE + 'tertiary-crossings-expected.csv').set_index('row_id')
    L = [f'129 tertiaries; expected number whose tertiary crosses the pair\'s orbit (sum of prob): {C.prob.sum():.1f}; prob >= 0.5: {(C.prob >= 0.5).sum()}', '']
    for _, c in C[C.prob >= 0.5].iterrows():
        e = E[E.row_id == c.row_id]
        L.append(f'{c.row_id:6s} P_in {c.P_in:7.3f}  P_out {c.P_out:7.1f}  i {c.i_out:5.2f} +- {c.si_out:4.2f} (needs > {c.i_needed:5.2f})  prob {c.prob:.2f}  '
                 f'crossing {c.crossing_d:4.1f} d   passages in data {X.loc[c.row_id, "expected"] if c.row_id in X.index else float("nan"):4.2f}  '
                 f'recovery {X.loc[c.row_id, "recovery"] if c.row_id in X.index else float("nan"):.2f}   dips {len(e)}')
        for _, x in e.iterrows():
            L.append(f'         {x.window_h:.0f}-h dip at BTJD {x.t_min:8.3f} ({x.start:.2f}-{x.end:.2f})  z {x.z:6.1f}  depth {x.depth_ppt:5.2f} ppt')
    L += ['', f'expected passages inside TESS data (both conjunctions, every passage a dip): {X.expected.sum():.1f}; '
          f'weighted by recovery of a 4-h 5-ppt dip: {(X.expected * X.recovery).sum():.1f}']
    # two node models: random node (the tertiary's path crosses the line of the pair's stars, each within a_in/2 of the
    # centre, at a_in/2 |sin dOmega|) and a shared node (coplanar: the path runs parallel to the pair's, so it only
    # touches a star when the offset r |cos i| is under R1 + R3 = 3 Rsun)
    rng = np.random.default_rng(5); tot = {}; tot_all = {}
    for m in ('random node', 'shared node'):
        tot[m] = tot_all[m] = 0.0
        for _, c in C.iterrows():
            ii = rng.normal(c.i_out, c.si_out, 20000); ii = np.where(ii > 90, 180 - ii, ii)
            b = c.a_out_au * np.cos(np.radians(ii))
            tgt = (c.a_in_au / 2) * np.abs(np.sin(rng.uniform(0, np.pi, 20000))) + 3 * RS if m == 'random node' else 3 * RS
            p = np.mean(b < tgt); tot_all[m] += p
            if c.row_id in X.index: tot[m] += p * X.loc[c.row_id, 'passages'] * X.loc[c.row_id, 'recovery'] * 0.5
        L.append(f'{m}: systems whose tertiary can touch a pair star {tot_all[m]:.1f} of 129; dip clusters expected in the 24 searched '
                 f'light curves (one conjunction per orbit dips, recovery-weighted) {tot[m]:.1f}')
    print('\n'.join(L)); open(HERE + 'tertiary-crossings-output.txt', 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'expect':
        expect()
    elif len(sys.argv) > 1 and sys.argv[1] == 'summary':
        summary()
    else:
        C = geometry(); C.to_csv(HERE + 'tertiary-crossings-geometry.csv', index=False, float_format='%.6g')
        E = search(C); E.to_csv(HERE + 'tertiary-crossings-events.csv', index=False, float_format='%.6g')
