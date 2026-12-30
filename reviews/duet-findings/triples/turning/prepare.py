"""TESS's light of the pairs that turning.py solves: light.npz (points at the eclipses and between them) and events.json (the eclipses' times, depths and lengths), and factors.json.
Archive light (QLP to sector 98, TGLC to 55 for fainter stars: sweep.py) is one star's light through one kind of aperture, its neighbours' share steady; the full-frame cubes (../compact/psf.py) carry on from there.
The two differ in depth by up to four times, star by star, so the cubes are scaled to the archive's depth in sectors that both have (factors.json: cube over archive).
Run from the repository root:  python3 reviews/duet-findings/triples/turning/prepare.py [ROW ...]    (or prepare.py ztf ROW ... : ZTF's points into ztf.csv.gz; all rows some 15 min, most of it cube cut-outs; needs tess-point, astropy)"""
import os, sys, json, numpy as np, pandas as pd
os.environ['OMP_NUM_THREADS'] = '1'
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from scipy.optimize import least_squares
D = os.path.dirname(os.path.abspath(__file__)) + '/'; sys.path[:0] = [D, D + '../compact', D + '../../edge-on/unseen']
import sweep as W
ROWS = 'R5441 R5463 R5510 R5537 R5569 R5579 R5595 R5628 R5653 R5658 R7566 R8549 R8942 R8964 R9054 R9371 R9416 R9578 R9607 R9675 R9684 R9690 R10467 R10663 R5807'.split()
SHARED = dict(R5807=(39, 65), R5595=(36, 62, 90), R9371=(39, 66, 93), R9054=(64,), R9607=(5, 32), R8549=(37, 64), R5537=(39, 66, 93), R9690=(39, 66, 93), R9684=(35,), R9578=(53,), R8942=(37,), R10663=(37,), R10467=(27,), R9675=(45,))
SKIP = {'R9578': lambda s: s > 55 and s not in (59, 79, 86)}      # of its many sectors late in the mission, three


def hosts():
    B = W.B; return pd.concat([pd.read_csv(B + x + '/host-stars.csv', low_memory=False) for x in ('2026-12-28-hidden-pairs', '2026-12-28-more-hidden-pairs', '2026-12-29-fainter-pairs')]).set_index('review_id')


def events(h, L):
    """(which, turn, sector, middle, error, depth, half length, depth error) of every eclipse seen: trapezoids over a sloping line"""
    P, T0, f, w, O = h.period_days, h.epoch_btjd, h.secondary_phase, h.duration_h / 24, []
    for s, (t, y) in sorted(L.items()):
        for ph, nm in ((0, 'A'), (f, 'B')):
            for n in np.arange(np.ceil((t[0] - T0) / P - ph), (t[-1] - T0) / P - ph + 1):
                c = T0 + (n + ph) * P; H = min(max(1.6 * w, .35), 1.2); sp = min(.03 * P, .35); k = abs(t - c) < H + sp
                if k.sum() < 12: continue
                x, z = t[k] - c, y[k] / np.median(y[k]); b = np.round(x / max(np.median(np.diff(x)), 1 / 72.)); x, z = np.array([(x[b == v].mean(), z[b == v].mean()) for v in np.unique(b)]).T
                def res(p): d = 1 - p[1] * np.clip((p[2] - abs(x - p[0])) / (p[2] * max(.05, min(1, p[3]))), 0, 1); A = np.vander(x, 2) * d[:, None]; return z - A @ np.linalg.lstsq(A, z, rcond=None)[0]
                g = min((least_squares(res, [a, .03, w / 2, .9], loss='soft_l1', f_scale=.002, x_scale=[.02, .01, .05, .2], bounds=([-sp - .01, -.1, w * .2, .05], [sp + .01, .95, w * 1.1, 1])) for a in np.linspace(-sp, sp, 7)), key=lambda g: g.cost); p = g.x
                sg = 1.48 * np.median(abs(res(p))); i = abs(x - p[0]) < p[2] * .6
                if i.sum() < 2 or (x < p[0] - p[2]).sum() < 2 or (x > p[0] + p[2]).sum() < 2: continue
                O.append((nm, int(n), s, c + p[0], np.sqrt(np.linalg.pinv(g.jac.T @ g.jac)[0, 0]) * sg, p[1], p[2], sg / np.sqrt(i.sum())))
    return O


def ztf(rows):
    sys.path[:0] = [D + '../../ztf']; import ztf_fast as Z
    H = hosts().loc[rows]; H = H[H.dec_deg > -28]; n = f'turning{int(H.gaia_dr3.astype("int64").sum() % 10 ** 6)}'; Z.fetch(pd.DataFrame(dict(source_id=H.gaia_dr3.astype('int64'), ra=H.ra_deg, dec=H.dec_deg)).reset_index(drop=True), n, 2)
    d = pd.read_parquet(Z.OUT + n + '-000.parquet'); d['row'] = d.source_id.map({int(v): k for k, v in H.gaia_dr3.items()}); d['t'] += 69.2 / 86400; a = pd.read_csv(D + 'ztf.csv.gz'); d = d[d.band.isin(['g', 'r'])][['row', 'obj', 'band', 't', 'mag']].round({'t': 5, 'mag': 4}); print(d.groupby('row').size()); pd.concat([a[~a.row.isin(d.row)], d]).to_csv(D + 'ztf.csv.gz', index=False)


def cube(a):
    import psf
    try: t, y = psf.star(str(a[0]), a[1], a[2], a[3], 10); k = np.isfinite(t + y); return t[k], y[k] / np.median(y[k])
    except Exception as e: print(a[:2], repr(e)[:80]); return None


def row(a):
    from common import clean
    r, h, looks = a; tic = int(h.tic); h = h.copy(); h['secondary_phase'] = h.secondary_phase if h.secondary_phase == h.secondary_phase else .5; _, kind, L = W.star((tic, int(h.gaia_dr3), looks)); last = max(L); new = [s for s, _, _ in looks if s > (98 if kind == 'QLP' else 55) and s not in L]
    if r in SKIP: new = [s for s in new if not SKIP[r](s)]
    F = 1.
    if new:
        S = SHARED.get(r, ()); 
        with ThreadPoolExecutor(4) as p: C = dict(zip([*S, *new], p.map(cube, [(tic, s, float(h.ra_deg), float(h.dec_deg)) for s in [*S, *new]])))
        q = []
        for s in S:
            if C[s] is None or s not in L: continue
            u, v = events(h, {s: L[s]}), events(h, {s: C[s]}); z = [(np.median([e[5] for e in u if e[0] == n] or [np.nan]), np.median([e[5] for e in v if e[0] == n] or [np.nan])) for n in 'AB']; z = [x for x in z if x[0] > .012 and x[1] > .004]
            if z: q.append(sum(x[1] for x in z) / sum(x[0] for x in z))
        F = float(np.median(q)) if q else 1.
        for s in new:
            if C[s] is not None: L[s] = (C[s][0], 1 - (1 - C[s][1]) / F)
    E = events(h, L); P, T0, f, w = h.period_days, h.epoch_btjd, h.secondary_phase, h.duration_h / 24; keep = []; T, Y, R = [], [], []
    good = [l for l in E if l[4] < .012 and max(.0035, 6 * l[7]) < l[5] < .9 and .4 * w < 2 * l[6] < 2.5 * w]
    for nm in 'AB':
        for s in {l[2] for l in good}:
            M = [l for l in good if l[0] == nm and l[2] == s]
            if M: m = np.median([l[3] - l[1] * P for l in M]); d = np.median([l[5] for l in M]); keep += [l for l in M if abs(l[3] - l[1] * P - m) < max(.02, 5 * l[4]) and .6 * d < l[5] < 1.5 * d]
    keep.sort(key=lambda l: l[3]); hw = np.median([l[6] for l in keep]) * 1.25 + .04; H = min(hw + .45, .22 * P)
    for s, (t, y) in sorted(L.items()):
        t, y = np.asarray(t, float), np.asarray(y, float) / np.median(y); use = np.ones(len(t), bool); cs = []
        for nm, ph in (('A', 0), ('B', f)):
            M = sorted((l for l in keep if l[0] == nm), key=lambda l: abs(l[3] - t.mean()))[:3]; off = np.median([l[3] - (T0 + (l[1] + ph) * P) for l in M]) if M else 0.; cs += [T0 + (n + ph) * P + off for n in range(int((t[0] - T0) / P) - 3, int((t[-1] - T0) / P) + 3)]
        for c in cs:
            if not t[0] - .3 < c < t[-1] + .3: continue
            k = abs(t - c) < H; o = k & (abs(t - c) > hw); ok = (abs(t - c) < hw * .6).sum() >= 3 and min((o & (t < c)).sum(), (o & (t > c)).sum()) >= 4 and max(np.diff(t[k])) < .35
            if ok:
                p = np.polyfit(t[o] - c, y[o], 1); z = y[k] / np.polyval(p, t[k] - c); n = 1.48 * np.median(abs(y[o] / np.polyval(p, t[o] - c) - 1)); b = np.round(t[k] * 48)
                if n < .012:
                    for v in np.unique(b): i = b == v; T.append(t[k][i].mean()); Y.append(z[i].mean()); R.append(max(n, .0008) / np.sqrt(min(3, i.sum())))
            use &= ~k
        X, Z = clean(t, y, 24 * w); k = np.isfinite(Z) & use; b = np.floor(X[k] * 8)
        for v in np.unique(b): i = b == v; T.append(X[k][i].mean()); Y.append(np.median(Z[k][i])); R.append(.004)
    o = np.argsort(T); mid = np.median([l[3] for l in keep]); A = min((l for l in keep if l[0] == 'A'), key=lambda l: abs(l[3] - mid)); B = sorted((l for l in keep if l[0] == 'B'), key=lambda l: abs(l[3] - A[3]))[:3]; ph = float(np.median([(l[3] - A[3]) / P % 1 for l in B])) if B else f; ev = keep
    while len(ev) > 30: ev = ev[::2] if len(ev) > 58 else [l for i, l in enumerate(ev) if i % 3]
    J = dict(P3=float(h.dr4_period_days), e3=float(h.dr4_e), tic=tic, P=float(P), phase=ph, near=[float(A[3]), float(A[3] + ph * P)], b=.5, light=kind, events=[[round(float(l[3]), 4), round(float(l[4]), 4), l[0], round(float(100 * l[5]), 2), round(float(l[6]), 4)] for l in ev])
    return r, np.array([T, Y, R])[:, o], J, F


if __name__ == '__main__' and sys.argv[1:2] == ['ztf']: ztf(sys.argv[2:]); sys.exit()
if __name__ == '__main__':
    H = hosts(); Q = sys.argv[1:] or ROWS; h = H.loc[Q].reset_index(); J = W.looks(h); T = D + 'light.npz'; O = dict(np.load(T)) if os.path.exists(T) else {}; E = json.load(open(D + 'events.json')) if os.path.exists(D + 'events.json') else {}; K = json.load(open(D + 'factors.json')) if os.path.exists(D + 'factors.json') else {}
    with ProcessPoolExecutor(3) as p:
        for r, x, j, f in p.map(row, [(r, H.loc[r], J[int(H.tic[r])]) for r in Q]): O[r + '_tess'] = x; E[r] = j; K[r] = round(f, 3); print(r, x.shape[1], 'points', len(j['events']), 'eclipses used; cube over archive %.2f' % f, flush=True)
    if 'R5807' in Q: x = O['R5807_tess']; O['R5807_tess'] = x[:, (abs(x[0] - 2340.021) > .003) & (abs(x[0] - 2368.313) > .003)]      # two spoilt frames, 14 and 18% low on their own
    np.savez_compressed(T, **O); json.dump(E, open(D + 'events.json', 'w')); json.dump(K, open(D + 'factors.json', 'w'))
