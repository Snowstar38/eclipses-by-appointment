"""The rule appoint.py uses for a window's centre and spread, and the main-search windows it implies at large omega errors.

appoint.py's source is not in the release, but the fresh-band cohorts saved every window (centre tc, spread sig,
half-width hw) beside the Gaia row it came from. This script draws Gaia's P, e, omega and T_p independently (normal,
e clipped to [0, 0.99]; 5,000 draws, two seeds), puts each draw's conjunction in the cycle after its own periastron,
and scores candidate centre rules against the saved centres, with the scatter between the two seeds as the floor:
  median rule   - wrap the draws to within P/2 of their median, take the median (spread: std of the same wrapped times)
  nominal rule  - wrap the draws to within P/2 of Gaia's nominal conjunction, take the mean
  plain mean    - mean of the unwrapped times
Then it applies the median rule to the main-search targets with omega errors of 60 deg or more (Gaia rows from
Fable 5.1's export), at the cycle nearest BTJD 2500, with hw = min(3 sig, 7 d) as in every saved window, checks R763,
and counts the yield model's expected detections whose nominal conjunction falls outside its window.

Run from the repository root: python3 reviews/duet-findings/gaia-errors/window_rule.py
Needs numpy and pandas. Writes window-rule-output.txt, window-rule-fresh.csv and window-rule-main.csv here.
"""
import glob, json, math, os, sys
sys.dont_write_bytecode = True
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = 'reviews/2026-11-26-fable51-main-search-gaia/main-search-gaia-rows.csv'
YLD = 'reviews/duet-findings/yield/main-search-yield.csv'
AUD = 'reviews/duet-findings/yield/periodfree-cut-audit.csv'
NUL = 'reviews/duet-findings/yield/null-vetoes-earthshine.csv'
N = 5000
SEEDS = 20     # other seeds, to see how much the window placement depends on the draw
BINS = [0, 10, 20, 30, 60, 90, 120, 180, 400]


def mean_anom(nu, e):
    E = 2*np.arctan2(np.sqrt(1 - e)*np.sin(nu/2), np.sqrt(1 + e)*np.cos(nu/2))
    return (E - e*np.sin(E)) % (2*np.pi)


def wrap(d, P):
    return (d/P + 0.5) % 1*P - P/2


def draws(mu, sd, seed):
    rng = np.random.default_rng(seed)
    P = rng.normal(mu['period'], sd['period'], N)
    e = np.clip(rng.normal(mu['eccentricity'], sd['eccentricity'], N), 0, 0.99)
    w = np.radians(rng.normal(mu['arg_periastron'], sd['arg_periastron'], N))
    tp = rng.normal(mu['t_periastron'], sd['t_periastron'], N) + 389
    return P, e, w, tp


def conj_times(D, kind, k):
    P, e, w, tp = D
    nu0 = np.pi/2 if kind == 'A' else 1.5*np.pi
    return tp + mean_anom(nu0 - w, e)/(2*np.pi)*P + k*P


def nominal(mu, kind, k):
    nu0 = np.pi/2 if kind == 'A' else 1.5*np.pi
    return mu['t_periastron'] + 389 + (k + mean_anom(nu0 - np.radians(mu['arg_periastron']), mu['eccentricity'])/(2*np.pi))*mu['period']


def median_rule(t, P):
    m = np.median(t); tw = m + wrap(t - m, P)
    return np.median(tw), tw.std()


KEYS = ('period', 'eccentricity', 'arg_periastron', 't_periastron')


def fresh():
    rows, seen = [], set()
    for pop in sorted(glob.glob('reviews/**/fresh-band*/population.json', recursive=True)):
        if 'stage1' in pop: continue
        T = json.load(open(pop))['targets']; rd = os.path.join(os.path.dirname(pop), 'appointment-results')
        for tic, v in T.items():
            f = os.path.join(rd, f'{tic}.json')
            if tic in seen or not os.path.exists(f): continue
            seen.add(tic); d = json.load(open(f)); g = v['gaia']
            if d.get('circular_assumed_omega0') or g['arg_periastron'] in ('', None): continue
            mu = {k: float(g[k]) for k in KEYS}; sd = {k: float(g[k + '_error']) for k in KEYS}; P = mu['period']
            Ds = [draws(mu, sd, s) for s in (1, 2)]; done = set()
            for x in d.get('windows') or []:
                if x['kind'] in done: continue
                done.add(x['kind']); k = np.floor((x['tc'] - mu['t_periastron'] - 389)/P); nom = nominal(mu, x['kind'], k)
                r = dict(tic=tic, kind=x['kind'], P=P, e=mu['eccentricity'], w_err=sd['arg_periastron'], tc=x['tc'], sig=x['sig'],
                         nominal_phase=((nom - mu['t_periastron'] - 389)/P) % 1)
                for s, D in zip((1, 2), Ds):
                    t = conj_times(D, x['kind'], k); c, sg = median_rule(t, P); tn = nom + wrap(t - nom, P)
                    r[f'median_rule_{s}'] = wrap(c - x['tc'], P)/P; r[f'spread_ratio_{s}'] = sg/x['sig']
                    r[f'nominal_rule_{s}'] = wrap(tn.mean() - x['tc'], P)/P; r[f'plain_mean_{s}'] = wrap(t.mean() - x['tc'], P)/P
                rows.append(r)
    return pd.DataFrame(rows)


def main():
    out = open(os.path.join(HERE, 'window-rule-output.txt'), 'w')
    say = lambda *a: print(*a, file=out)
    F = fresh(); F['seed_scatter'] = wrap(F.median_rule_1 - F.median_rule_2, 1.0)
    F.round(5).to_csv(os.path.join(HERE, 'window-rule-fresh.csv'), index=False)
    F['bin'] = pd.cut(F.w_err, BINS, right=False)
    med = lambda s: np.median(np.abs(s)); p90 = lambda s: np.quantile(np.abs(s), 0.9)
    say(f'1. Fresh-band windows: {F.tic.nunique()} targets, {len(F)} first windows (one per conjunction kind). |saved centre - rule| in units of P:')
    say('   omega error | n | sig/P | median rule: median, 90th pct | seed scatter: median, 90th pct | nominal rule: median, 90th | plain mean: median, 90th | spread ratio (rule/saved)')
    for b, s in F.groupby('bin', observed=True):
        say(f'   {str(b):>10} | {len(s):4} | {(s.sig/s.P).median():.3f} | {med(s.median_rule_1):.4f} {p90(s.median_rule_1):.4f} | {med(s.seed_scatter):.4f} {p90(s.seed_scatter):.4f} '
            f'| {med(s.nominal_rule_1):.4f} {p90(s.nominal_rule_1):.4f} | {med(s.plain_mean_1):.4f} {p90(s.plain_mean_1):.4f} | {s.spread_ratio_1.median():.3f}')
    t = F[(F.w_err >= 60) & (F.w_err < 90)]
    off = t[(t.median_rule_1.abs() > 0.03) & (t.median_rule_2.abs() > 0.03)]
    say(f'   At 60-90 deg, {len(off)} of {len(t)} windows sit more than 0.03 P from the rule on both seeds: '
        f'saved sig/P {(off.sig/off.P).min():.2f}-{(off.sig/off.P).max():.2f} for these against a median of {(t.sig/t.P).median():.2f}, offsets {off.median_rule_1.abs().min():.2f}-{off.median_rule_1.abs().max():.2f} P')

    G = pd.read_csv(ROWS, dtype={'tic': str, 'source_id': str}).drop_duplicates('tic')
    G = G[G.arg_periastron_error >= 60]
    Y = pd.read_csv(YLD, dtype={'tic': str}).set_index('tic')
    rows = []
    for _, g in G.iterrows():
        mu = {k: float(g[k]) for k in KEYS}; sd = {k: float(g[k + '_error']) for k in KEYS}; P = mu['period']
        D = draws(mu, sd, int(g.tic) % 2**32)
        k = np.round((2500 - mu['t_periastron'] - 389)/P)
        r = dict(tic=g.tic, P=P, e=mu['eccentricity'], w_err=sd['arg_periastron'], tp_err=sd['t_periastron'])
        others = [draws(mu, sd, 1000 + j) for j in range(SEEDS)]
        for kind in 'AB':
            t = conj_times(D, kind, k); c, sg = median_rule(t, P); hw = min(3*sg, 7.0); nom = nominal(mu, kind, k)
            outs = []
            for Dj in others:
                cj, sj = median_rule(conj_times(Dj, kind, k), P); outs.append(abs(wrap(cj - nom, P)) > min(3*sj, 7.0))
            r.update({f'{kind}_centre_from_tp_P': wrap(c - mu['t_periastron'] - 389, P)/P, f'{kind}_sig': sg, f'{kind}_hw': hw,
                      f'{kind}_centre_minus_nominal': wrap(c - nom, P), f'{kind}_nominal_outside': abs(wrap(c - nom, P)) > hw,
                      f'{kind}_outside_share_{SEEDS}_seeds': np.mean(outs)})
        if g.tic in Y.index:
            y = Y.loc[g.tic]; r.update(p_det=y.p_det, found=bool(y.found), periodfree=bool(y.periodfree), catalogued=bool(y.catalogued), review_id=y.review_id)
        rows.append(r)
    M = pd.DataFrame(rows); M.round(4).to_csv(os.path.join(HERE, 'window-rule-main.csv'), index=False)
    say(f'\n2. Main search, omega error >= 60 deg: {len(M)} targets (Gaia rows), windows from the median rule at the cycle nearest BTJD 2500')
    A = pd.read_csv(AUD, dtype={'tic': str}); E = pd.read_csv(NUL, dtype={'tic': str}).merge(A[['review_id', 'dphase']])
    e763 = E[E.review_id == 'R763'].iloc[0]; m763 = M[M.tic == e763.tic].iloc[0]
    g763 = G[G.tic == e763.tic].iloc[0]; obs = wrap(e763.find_t - e763.dphase*g763.period - g763.t_periastron - 389, g763.period)/g763.period
    say(f'   R763: rule centre {m763.A_centre_from_tp_P:+.3f} P (A), {m763.B_centre_from_tp_P:+.3f} P (B) from T_p; the main search window sat at {obs:+.3f} P')
    M['lost'] = (M.A_nominal_outside.astype(int) + M.B_nominal_outside.astype(int))/2*M.p_det
    for lo, hi in ((60, 90), (90, 120), (120, 400)):
        s = M[(M.w_err >= lo) & (M.w_err < hi)]
        say(f'   {lo:>3}-{hi:<3} deg: {len(s)} targets; nominal A outside its window {s.A_nominal_outside.mean():.2f}, B {s.B_nominal_outside.mean():.2f}; '
            f'median |centre - nominal| {np.median(np.abs(np.r_[s.A_centre_minus_nominal, s.B_centre_minus_nominal])):.1f} d; '
            f'expected detections {s.p_det.sum():.2f}, of them outside the windows {s.lost.sum():.2f}')
    for lo, hi in ((60, 90), (90, 400)):
        s = M[(M.w_err >= lo) & (M.w_err < hi)]; mu_in = 0.253*(s.p_det.sum() - s.lost.sum()); nf = int(s.found.sum())
        cdf = sum(math.exp(-mu_in)*mu_in**j/math.factorial(j) for j in range(nf + 1))
        say(f'   {lo:>3}-{hi:<3} deg: inside-window expectation at the search\'s rate {mu_in:.2f} finds; found {nf}; Poisson chance of {nf} or fewer {cdf:.2f}')
    for lo, hi in ((60, 90), (90, 400)):
        s = M[(M.w_err >= lo) & (M.w_err < hi)]; sh = np.r_[s[f'A_outside_share_{SEEDS}_seeds'], s[f'B_outside_share_{SEEDS}_seeds']]
        say(f'   {lo:>3}-{hi:<3} deg over {SEEDS} other seeds: nominal conjunction outside in {sh.mean():.2f} of windows; '
            f'seed-dependent (outside for some seeds, inside for others) for {((sh > 0) & (sh < 1)).mean():.2f} of conjunctions')
    say(f'   all: {M.lost.sum():.2f} expected detections outside their windows ({M.lost.sum()/M.p_det.sum():.2f} of {M.p_det.sum():.2f}); '
        f'at the search\'s found rate below 60 deg (0.253 per expected) that is {0.253*M.lost.sum():.1f} finds')
    f = M[M.found | M.periodfree | M.catalogued]
    for _, r in f.iterrows():
        say(f'   {r.review_id if isinstance(r.review_id, str) else "TIC " + r.tic}: found {r.found}, period-free {r.periodfree}, catalogued {r.catalogued}; '
            f'nominal A outside {r.A_nominal_outside}, B outside {r.B_nominal_outside}')
    out.close()


if __name__ == '__main__':
    main()
