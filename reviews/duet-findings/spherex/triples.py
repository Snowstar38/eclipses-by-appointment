"""Triples solved without it, tested on SPHEREx's images of 2025-26: do the eclipses fall where the three-star orbits put them, or where a steady clock does?
 clocks  the rows of triples/compact (solutions.json): every eclipse is moved to the time its solution foretells, or to that of a straight line through the same TESS times; what counts is the light missing within half an eclipse of each
 light   R4920 and R4612, whose whole light curves are foretold (triples/r4920_photodyn.py, r4612_photodyn.py)
Run from the repository root:  python3 reviews/duet-findings/spherex/triples.py > reviews/duet-findings/spherex/triples-output.txt   (needs index-d2.parquet; reads the images it needs; writes triples.csv)"""
import os, sys, json, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
D = os.path.dirname(os.path.abspath(__file__)); H = D + '/../triples'; sys.path[:0] = [D, H, H + '/compact']; import spherex as S, depths as Q
RW = 'R4140 R4141 R4142 R4143 R4146 R4149 R4151 R4160 R4683 R4763 R4767 R4768 R4769 R4776 R4777'.split(); LIT = ['R4920', 'R4612']
C = pd.read_csv('catalogue/systems-table.csv', low_memory=False).drop_duplicates('row_id').set_index('row_id')


def images():
    f = S.CACHE + 'triples.parquet'
    if os.path.exists(f): return pd.read_parquet(f)
    O = []
    for d in range(1, 7): S.calib('swcs', d); S.calib('epsf', d)
    for r in RW + LIT: e = S.exposures(C.ra_deg[r], C.dec_deg[r]); e['row_id'] = r; e['ra'] = C.ra_deg[r]; e['dec'] = C.dec_deg[r]; O.append(e)
    d = S.measure(pd.concat(O)); d[d.a2.notna()].drop(columns='key').to_parquet(f); return pd.read_parquet(f)


def light(g, bad):
    """share missing in each image, against the star's images outside every candidate eclipse"""
    g = g.reset_index(drop=True); g['out'] = ~bad; g['corr'] = 1.; z = Q.star(g); g['y'] = 1 - np.exp(z.r); g['s'] = np.maximum(z.sc, np.hypot(g.e / g.f.clip(1e-6), .01)) * np.sqrt(1 + 1 / z.neff.clip(1)); g['ok'] = (z.neff > 2.5) & (z.sc < .15) & (g.worst < .5) & g.y.notna(); return g


def events(r):
    """eclipse times from the solution and from a line through the TESS times, for BTJD 3785-4375"""
    from clock import Fit, load, SOL
    Z = load(SOL); b = '01'[int(Z.get(f'{r}:1', [1e9])[0] < Z.get(f'{r}:0', [1e9])[0])]; F = Fit(r); y = np.array(Z[f'{r}:{b}'][1]); F.cal(y); F.oc(y); z = F.line.copy(); F.hi = 4400.; d = pd.read_csv(H + f'/compact/events/{r}.csv'); O = []
    for kd, T, off in (('pri', F.ts(y)[0], 0.), ('sec', F.ts(y)[1], F.ph)):
        i = np.argmin(np.abs(T[:, 0] - (F.T1 + off * F.Pm))); n = np.arange(len(T)) - i + F.n0; t = T[:, 0] + (z[0] + z[1] * (n + off - F.n0)) / 1440; g = d[d.kind == kd]
        if len(g) < 2: continue
        l = np.polyval(np.polyfit(g.cycle, g.btjd, 1, w=1 / np.hypot(g.err_min, 1)), n); O += [(kd, a, c) for a, c in zip(t, l) if 3785 < a < 4375]
    return pd.DataFrame(O, columns=['kind', 'model', 'line'])


if __name__ == '__main__':
    A = images(); print(len(A), 'images'); from clock import Fit; tot = np.zeros(4); W = []
    for r in RW:
        try: e = events(r)
        except Exception as x: print(r, 'no clock:', repr(x)[:80]); continue
        g = A[A.row_id == r]; d = pd.read_csv(H + f'/compact/events/{r}.csv'); T = float(C.primary_duration_h[r]) / 24 if str(C.primary_duration_h[r]) not in ('nan', '') else .15; t = g.t.values
        near = {}
        for k in ('model', 'line'): j = np.abs(t[:, None] - e[k].values[None]).argmin(1); near[k] = (t - e[k].values[j], e.kind.values[j], j)
        g = light(g, (np.abs(near['model'][0]) < .65 * T) | (np.abs(near['line'][0]) < .65 * T)); o = [r, T * 24]; J = near['model'][2]; sh = np.abs(e.model - e.line).values[J] * 1440
        for k in ('model', 'line'):
            x, kd, _ = near[k]; m = np.clip((.5 - np.abs(x / T)) / .325, 0, 1); best = 0; amp = []
            for q in ('pri', 'sec'): s = g.ok.values & (m > 0) & (kd == q); u = (m[s] ** 2 / g.s[s] ** 2).sum(); a = max((m[s] * g.y[s] / g.s[s] ** 2).sum() / u, 0) if u > 0 else 0; best += a * a * u; amp.append(a); 
            z = np.zeros(len(g)); 
            for q, a in zip(('pri', 'sec'), amp): z += a * m * (kd == q)
            any_ = g.ok.values & ((np.abs(near['model'][0]) < .6 * T) | (np.abs(near['line'][0]) < .6 * T)); chi = (np.clip((g.y - z) / g.s, -6, 6)[any_] ** 2).sum(); o += [int((g.ok.values & (m > .3)).sum()), round(100 * amp[0], 1), round(100 * amp[1], 1), chi]
        o += [(np.clip(g.y / g.s, -6, 6)[any_] ** 2).sum(), int(any_.sum()), np.median(sh[any_]) if any_.any() else np.nan]; W.append(o)
    w = pd.DataFrame(W, columns='row_id T_h n_model pri_model sec_model chi2_model n_line pri_line sec_line chi2_line chi2_none images apart_min'.split()); w.round(3).to_csv(D + '/triples.csv', index=False); print(w.round(1).to_string(index=False)); k = w.chi2_none - w[['chi2_model', 'chi2_line']].min(axis=1) > 25; v = w[k]; print(f'{len(v)} rows with eclipses caught: chi2 {v.chi2_model.sum():.0f} on the three-star clocks, {v.chi2_line.sum():.0f} on straight ones, {v.chi2_none.sum():.0f} with none, for {v.images.sum()} images')
    for r in LIT:
        g = A[A.row_id == r].sort_values('t'); t = g.t.values
        if r == 'R4920': import r4920_photodyn as R; x = np.array(json.load(open(H + '/r4920-solution.json'))['x']); m = 1 - R.flux(x, t, np.full(len(t), .0013), f=t.max() - R.TR + 5, b=R.TR - t.min() + 5 if t.min() < R.TR else 10)
        else: import r4612_photodyn as R; x = np.array(json.load(open(H + '/r4612-solution.json'))['x']); m = 1 - R.flux(x, t, fwd=t.max() - R.TR + 10)
        g = light(g, m > .002); k = g.ok.values & (m > .01); a = (m * g.y / g.s ** 2)[k].sum() / (m ** 2 / g.s ** 2)[k].sum(); ae = (m ** 2 / g.s ** 2)[k].sum() ** -.5; print(f'{r}: {k.sum()} images inside foretold eclipses; the light missing is {a:.2f} +- {ae:.2f} of that foretold; chi2 {(np.clip((g.y - m) / g.s, -6, 6)[k] ** 2).sum():.0f} as foretold, {(np.clip(g.y / g.s, -6, 6)[k] ** 2).sum():.0f} with none')
