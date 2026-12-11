"""Blind look at the ZTF appointment candidates of giant_appointments.py, and what the eclipses are.
Candidates: either conjunction with best-box z >= 6, above every null box, at least 15 null phases, z > 2 in g and in
r and in both halves of the data where they exist, and at least three cycles in the box; taken from the true
search (giant-ztf-search.csv) and from the quarter-period shift (giant-ztf-search-shifted.csv).
`pages <dir>` draws them shuffled together (seed 7), ten to a page, both conjunctions folded on DR4's orbit with the
best box shaded and no label but a code, P and the conjunction letter; giant-vetting-key.csv maps the codes.
Each was judged by eye as E (an eclipse: a dip with ingress and egress, in both bands where both exist, well
above the scatter), P (possible) or N; giant-vetting-verdicts.csv holds the verdicts by source_id and search.
`summary` unblinds them and, for the true search's E systems, gives the depth in g and in r at each conjunction (the
median relative flux inside the best box, or the predicted box where that conjunction has no detection) and the
box's offset from DR4's conjunction in units of the window's sigma.
Run from the repository root: python3 reviews/duet-findings/faint-giants/giant_vetting.py pages <dir> | summary
Writes giant-eclipsers.csv and giant-vetting-output.txt here.
Codes 258-291 are the candidates of the 248 targets whose light curves came later, shuffled with the same seed and
judged as a second blind set; giant-vetting-second-look.csv holds a second blind verdict on 38 codes of 150-257."""
import sys, os, importlib.util, numpy as np, pandas as pd
from types import SimpleNamespace
HERE = 'reviews/duet-findings/faint-giants/'
spec = importlib.util.spec_from_file_location('ga', HERE + 'giant_appointments.py')
ga = importlib.util.module_from_spec(spec); spec.loader.exec_module(ga)

def ew(a):
    e = a.eccentricity if np.isfinite(a.eccentricity) else 0.0
    return e, (a.arg_periastron if np.isfinite(a.arg_periastron) else 90.0)

def det(m, k):
    z = m[k + '_z']; ok = (z >= 6) & (z > m[k + '_nullmax']) & (m[k + '_nnull'] >= 15)
    bands = np.where(m[k + '_zg'].notna() & m[k + '_zr'].notna(), (m[k + '_zg'] > 2) & (m[k + '_zr'] > 2), True)
    halves = np.where(m[k + '_zh1'].notna() & m[k + '_zh2'].notna(), (m[k + '_zh1'] > 2) & (m[k + '_zh2'] > 2), True)
    return ok & bands & halves & (m[k + '_ncyc'] >= 3)

def candidates():
    T = pd.read_csv(HERE + 'giant-targets.csv').set_index('source_id'); out = []
    for lab, f in (('true', 'giant-ztf-search.csv'), ('shifted', 'giant-ztf-search-shifted.csv')):
        R = pd.read_csv(HERE + f)
        for _, r in R[det(R, 'A') | det(R, 'B')].iterrows():
            tr = T.loc[int(r.source_id)].to_dict()
            if lab == 'shifted': tr['t_periastron'] += 0.25 * tr['period']
            out.append((lab, int(r.source_id), tr, r.to_dict()))
    return out

def pages(outdir):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    items = candidates(); np.random.default_rng(7).shuffle(items); key = []; os.makedirs(outdir, exist_ok=True)
    for p in range(0, len(items), 10):
        ch = items[p:p + 10]; fig, axs = plt.subplots(len(ch), 2, figsize=(10, 1.9 * len(ch)), squeeze=False)
        for i, (lab, sid, tr, rs) in enumerate(ch):
            code = f'{p + i:03d}'; key.append(dict(code=code, search=lab, source_id=sid))
            r = SimpleNamespace(source_id=sid, **tr); L = ga.lcs(r); Tp = r.t_periastron + 936.875; P = r.period
            for j, k in enumerate('AB'):
                ax = axs[i][j]; c0 = ga.conj_phase(*ew(r), k)
                for b, t, f, s in L:
                    ax.plot((((t - Tp) / P - c0 + 0.5) % 1 - 0.5) * P, f, '.', ms=1.5, color='g' if b == 'g' else 'r', alpha=0.5)
                off = rs[k + '_off'] if np.isfinite(rs[k + '_off']) else 0; hw = rs[k + '_hw_d'] if np.isfinite(rs[k + '_hw_d']) else 0
                ax.axvspan(off - hw, off + hw, color='y', alpha=0.25); W = min(0.25 * P, 6)
                ax.set_xlim(-W, W); ax.set_ylim(-0.25, 0.12); ax.tick_params(labelsize=6); ax.set_title(f'{code}{k} P={P:.2f}', fontsize=7, pad=1)
        plt.tight_layout(pad=0.3); plt.savefig(f'{outdir}/blind{p // 10:02d}.png', dpi=70); plt.close()
    pd.DataFrame(key).to_csv(HERE + 'giant-vetting-key.csv', index=False)

def summary():
    OUT = []
    def P_(s=''): print(s); OUT.append(str(s))
    T = pd.read_csv(HERE + 'giant-targets.csv').set_index('source_id')
    R = pd.read_csv(HERE + 'giant-ztf-search.csv').set_index('source_id'); S = pd.read_csv(HERE + 'giant-ztf-search-shifted.csv')
    V = pd.read_csv(HERE + 'giant-vetting-verdicts.csv')
    cand = {(l, s) for l, s, _, _ in candidates()}
    P_(f"searched (light curves within 1.5\"): {R[R.n.notna() & ~R.index.isin(T[T.solution_type=='EclipsingSpectroSB1'].index)].shape[0]} targets, "
       f"{R[R.n.notna() & R.index.isin(T[T.solution_type=='EclipsingSpectroSB1'].index)].shape[0]} controls")
    P_('candidates by search and verdict:'); P_(pd.crosstab(V.search, V.verdict).to_string())
    P_(f'candidates without a verdict: {len(cand - set(zip(V.search, V.source_id)))}')
    rows = []
    for s in V[(V.search == 'true') & (V.verdict == 'E')].source_id:
        if T.loc[s].solution_type == 'EclipsingSpectroSB1': continue
        a = SimpleNamespace(source_id=s, **T.loc[s].to_dict()); b = R.loc[s]; L = ga.lcs(a)
        Tp = a.t_periastron + 936.875; P = a.period; row = dict(source_id=s, ra=a.ra, dec=a.dec, g=a.g, bp_rp=a.bp_rp, m_g=a.m_g,
             R1=round(a.R1, 1), period=P, e=a.eccentricity, solution_type=a.solution_type, significance=a.significance, m2_min=round(a.M2, 2))
        for k in 'AB':
            sh = b[k + '_off'] / P if np.isfinite(b[k + '_off']) else 0
            c = (ga.conj_phase(*ew(a), k) + sh) % 1
            h = b[k + '_hw_d'] / P if np.isfinite(b[k + '_hw_d']) else 0.01
            for band in 'gr':
                ff = [(t, f) for bb, t, f, sg in L if bb == band]; d = np.nan
                if ff:
                    t = np.concatenate([x[0] for x in ff]); f = np.concatenate([x[1] for x in ff]); ph = ((t - Tp) / P) % 1
                    m = np.abs(((ph - c + 0.5) % 1) - 0.5) <= h
                    if m.sum() >= 3: d = -np.median(f[m])
                row[f'{k}_depth_{band}'] = round(d, 4)
            row[f'{k}_z'] = round(b[k + '_z'], 1); row[f'{k}_detected'] = bool(det(R.loc[[s]].reset_index(), k).iloc[0])
            row[f'{k}_offset_d'] = round(b[k + '_off'], 3); row[f'{k}_offset_sigma'] = round(sh / b[k + '_sph'], 2)
            row[f'{k}_time_btjd'] = round(Tp + (ga.conj_phase(*ew(a), k) + sh) * P, 4)
        rows.append(row)
    E = pd.DataFrame(rows); E.to_csv(HERE + 'giant-eclipsers.csv', index=False)
    P_(f'\nE systems in the true search: {len(E)}')
    P_(f"detected at A only {(E.A_detected & ~E.B_detected).sum()}, B only {(~E.A_detected & E.B_detected).sum()}, both {(E.A_detected & E.B_detected).sum()}")
    for k in 'AB':
        x = E[E[k + '_detected']]
        gr = (x[k + '_depth_g'] / x[k + '_depth_r'])[x[k + '_depth_r'] > 0.01]
        P_(f"{k} detections: median depth g {x[k+'_depth_g'].median():.3f}, r {x[k+'_depth_r'].median():.3f}; g/r median {gr.median():.2f} "
           f"(16-84% {gr.quantile(.16):.2f}-{gr.quantile(.84):.2f}, n {len(gr)}); |offset| median {x[k+'_offset_sigma'].abs().median():.2f} sigma, "
           f"beyond 2 sigma {(x[k+'_offset_sigma'].abs() > 2).sum()} of {len(x)}")
    both = E[(E.A_depth_r > 0) & (E.B_depth_r > 0)]
    P_(f"depth at B over depth at A (r): median {(both.B_depth_r / both.A_depth_r).median():.2f}; B deeper in {(both.B_depth_r > both.A_depth_r).sum()} of {len(both)}")
    P_(f"\nhosts of E systems: G {E.g.min():.2f}-{E.g.max():.2f}, P {E.period.min():.2f}-{E.period.max():.2f} d, M_G (no extinction) {E.m_g.min():.2f}-{E.m_g.max():.2f}, BP-RP {E.bp_rp.min():.2f}-{E.bp_rp.max():.2f}")
    pd.set_option('display.width', 250)
    P_(E[['source_id', 'g', 'bp_rp', 'period', 'e', 'R1', 'A_depth_g', 'A_depth_r', 'B_depth_g', 'B_depth_r', 'A_detected', 'B_detected', 'A_offset_sigma', 'B_offset_sigma']].to_string(index=False))
    open(HERE + 'giant-vetting-output.txt', 'w').write('\n'.join(OUT) + '\n')

if __name__ == '__main__':
    pages(sys.argv[2]) if sys.argv[1] == 'pages' else summary()
