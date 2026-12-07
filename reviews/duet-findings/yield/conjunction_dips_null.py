"""The false-alarm rate of the conjunction-dip scan (`conjunction_dips.py`): the same rule run at pseudo-conjunctions.
For every target of the scan, a pseudo-conjunction c is placed every 0.02 in phase wherever it lies more than
2 tol + 2 w_in from both of Gaia's conjunctions (tol and w_in as in the scan). At each c the scan's rule is applied
unchanged: the deepest dip within +-tol of c on the 200-phase stack, its z against the phases away from both true
conjunctions and from c, the stack flag (z < -5 and below every away phase) and the per-cycle consistency test (3+
cycles, 80% negative, median below -1 ppt and below -3 times the quadrature controls). The scan tests two conjunctions
per target, so twice a target's pass fraction, summed over the targets, is the number of false leads it expects.
Run from the repository root: python3 reviews/duet-findings/yield/conjunction_dips_null.py  (QLP files are cached under
$TMPDIR/qlp-ellipsoidal-main, shared with conjunction_dips.py; writes conjunction-dips-null.csv and
conjunction-dips-null-output.txt)."""
import os, sys, numpy as np, pandas as pd, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conjunction_dips import files, load, stacked, percycle, conjA, conjB_offset, HERE
OUT = []
def P_(*a): s = ' '.join(str(x) for x in a); print(s, flush=True); OUT.append(s)

def circ(x): return np.abs(((x + 0.5) % 1) - 0.5)

def one(r):
    from types import SimpleNamespace
    r = SimpleNamespace(**r)
    lc = load(files(int(r.tic), float(r.ra), float(r.dec)))
    if lc is None: return []
    T, F, S = lc; P = float(r.period); a = (r.M1 + r.M2)**(1/3)*(P/365.25)**(2/3)*215.03
    w_in = max(0.012, 0.5*r.R1/a/np.pi); tA = conjA(r); fB = conjB_offset(r); tol = max(0.01, float(r.sigma_T)/P)
    ph = (np.arange(200) + 0.5)/200; dd = np.array([stacked(T, F, S, tA + p*P, P, w_in)[0] for p in ph])
    true_far = (circ(ph) > 2*w_in) & (circ(ph - fB) > 2*w_in) & (circ(ph) > tol) & (circ(ph - fB) > tol)
    out = []
    for c in np.arange(0.0, 1.0, 0.02):
        if min(circ(c), circ(c - fB)) < 2*tol + 2*w_in: continue
        near = circ(ph - c) <= tol
        away = true_far & (circ(ph - c) > tol + 2*w_in)
        if np.isfinite(dd[away]).sum() < 20 or not np.isfinite(dd[near]).any(): continue
        med = np.nanmedian(dd[away]); mad = 1.4826*np.nanmedian(np.abs(dd[away] - med))
        d0 = np.nanmin(dd[near]); p0 = ph[near][np.nanargmin(dd[near])]
        flag = (d0 - med)/mad < -5 and d0 < np.nanmin(dd[away])
        cons = False; depth = np.nan
        if flag:
            v = percycle(T, F, S, tA + p0*P, P, w_in)
            ctl = np.concatenate([percycle(T, F, S, tA + (p0 + q)*P, P, w_in) for q in (0.25, 0.75)])
            depth = np.median(v)*1e3 if len(v) else np.nan
            cons = bool(len(v) >= 3 and np.sum(v < 0) >= 0.8*len(v) and np.median(v) < -1e-3 and len(ctl)
                        and np.median(v) < -3*np.median(np.abs(ctl)))
        out.append(dict(tic=int(r.tic), offset=round(c, 2), tol=tol, n_sectors=len(np.unique(S)), dip_ppt=d0*1e3,
                        z=(d0 - med)/mad, flag=bool(flag), consistent=cons, cyc_median_ppt=depth))
    return out

if __name__ == '__main__':
    m = pd.read_csv(os.path.join(HERE, 'ellipsoidal-main.csv'))
    g = pd.read_csv('reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv')
    d = m.merge(g[['tic', 'ra', 'dec', 'period', 't_periastron', 'eccentricity', 'arg_periastron']], on='tic')
    d['eccentricity'] = d.eccentricity.fillna(0.); d['arg_periastron'] = d.arg_periastron.fillna(90.)
    real = pd.read_csv(os.path.join(HERE, 'conjunction-dips.csv'))
    with cf.ProcessPoolExecutor(os.cpu_count()) as ex: res = [y for x in ex.map(one, d.to_dict('records'), chunksize=4) for y in x]
    R = pd.DataFrame(res); R.round(4).to_csv(os.path.join(HERE, 'conjunction-dips-null.csv'), index=False)
    n_t = R.tic.nunique(); per = R.groupby('tic')[['flag', 'consistent']].mean()
    P_(f'{len(R)} pseudo-conjunctions on {n_t} of {len(d)} targets ({len(R)/n_t:.1f} per target; targets whose tolerance leaves no room are skipped)')
    P_(f'stack flag at {R.flag.mean()*100:.2f}% of pseudo-conjunctions; flag and per-cycle consistent at {R.consistent.mean()*100:.2f}% '
       f'({int(R.consistent.sum())} on {R[R.consistent].tic.nunique()} targets)')
    P_(f'expected false leads over the {n_t} targets (two conjunctions each): flagged {2*per.flag.sum():.1f}, consistent {2*per.consistent.sum():.1f}; '
       f'scaled to all {len(d)} targets: consistent {2*per.consistent.sum()*len(d)/n_t:.1f}')
    for lo, hi in ((0, 0.03), (0.03, 0.06), (0.06, 1)):
        q = R[(R.tol >= lo) & (R.tol < hi)]
        if len(q): P_(f'  window tolerance {lo:.2f}-{hi:.2f}: {len(q)} pseudo-conjunctions on {q.tic.nunique()} targets, flagged {q.flag.mean()*100:.2f}%, consistent {q.consistent.mean()*100:.2f}%')
    sh = R[R.consistent]
    shallow = lambda q: q.consistent & (q.cyc_median_ppt > -10)
    real['tol'] = real.sigma_T_phase
    for lo, hi in ((0, 0.03), (0.03, 0.06), (0.06, 1)):
        q = R[(R.tol >= lo) & (R.tol < hi)]; nt = real[(real.tol >= lo) & (real.tol < hi)]
        exp = 2*q.assign(s=shallow(q)).groupby('tic').s.mean().mean()*len(nt) if len(q) else np.nan
        obs = nt[nt.consistent & (nt[['A_cyc_median_ppt', 'B_cyc_median_ppt']].min(axis=1) > -10)]
        P_(f'  tolerance {lo:.2f}-{hi:.2f}: {len(nt)} scanned targets; shallow (above -10 ppt) false leads expected {exp:.2f}; '
           f'shallow consistent at the true conjunctions: {len(obs)} ({", ".join(str(t) for t in obs.tic)})')
    P_('false consistent leads by per-cycle median (ppt): ' + ', '.join(f'TIC {t} {x:+.1f}' for t, x in zip(sh.tic, sh.cyc_median_ppt)))
    for t in (240186635, 143328896, 296752400, 118724354, 121277143, 405590521, 64701575, 380395732, 233530521):
        q = R[R.tic == t]
        if not len(q): P_(f'  TIC {t}: no room for a pseudo-conjunction'); continue
        P_(f'  TIC {t}: {len(q)} pseudo-conjunctions, flagged {int(q.flag.sum())}, consistent {int(q.consistent.sum())}; z min {q.z.min():+.1f}, median {q.z.median():+.1f}')
    open(os.path.join(HERE, 'conjunction-dips-null-output.txt'), 'w').write('\n'.join(OUT) + '\n')
