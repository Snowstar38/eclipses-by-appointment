"""Hidden pairs whose eclipses grow or fade in TESS, each solved as three stars under gravity with ../short-seasons/seasons.py's model, from their eclipses and Gaia DR4's orbit of the star (../pull/orbits.csv.gz: size, shape, tilt, dates; no velocities).
A is the lone star, B and C the pair.  light.npz (from prepare.py): TESS's light, half-hour points at the eclipses and three-hour ones between.  events.json: the eclipses' times.

    python3 turning.py starts ROW SEC SEED    times first (4 processes; cache, starts-ROW.json)
    python3 turning.py light ROW SEC          the best starts of each sense of turning and of Gaia's two readings put through all the light (solutions.json)
    python3 turning.py calendar               calendar.csv: when each star's eclipses begin and end, their depth in January 2027, the lean and the masses, over every solution within 60 of the best
    python3 turning.py figure                 turning.png
    python3 turning.py ztf                    the solutions against ZTF's points, which no fit has seen (ztf-output.txt)
    python3 turning.py asassn                 the solutions against ASAS-SN's visits, which no fit has seen (asassn-output.txt)
    python3 turning.py sectors                forecasts for the sectors in which TESS looks again, 2027-28 (sectors.csv; sectors' dates to a few days)
    python3 turning.py say                    masses, leans, seasons, crossings and next eclipses (output.txt)
"""
import os, sys, json, time
os.environ['OMP_NUM_THREADS'] = '1'
D = os.path.dirname(os.path.abspath(__file__)) + '/'; W = os.path.expanduser('~/.cache/duet-turning/'); os.makedirs(W, exist_ok=True)
sys.path[:0] = [D + '../short-seasons']
import numpy as np, pandas as pd, seasons as S
from weigh import r1

S.WHERE = W; S.E2MAX = .82; O = pd.concat([pd.read_csv(D + '../pull/' + f) for f in ('orbits.csv.gz', 'orbits-fainter.csv.gz')]).set_index('review_id'); EV = json.load(open(D + 'events.json')); L = np.load(D + 'light.npz')


TOP = dict(R8549=2.6, R8942=.89, R8964=.98, R9054=.73, R9371=1.02, R9416=1.17, R9578=1.0, R9607=.74, R9675=1.49, R9684=1.12, R9690=1.51, R10663=.77)      # the brightest star's likely mass, from Gaia's magnitude, parallax and the TIC's dust (../dark/wobble.py's table, 0.3 mag left to the others)


def make(row):
    e = EV[row]; P1 = e['P']; o = O.loc[row] if row in O.index else None
    if o is None: P3, e2, se, a0, sa, ca, cb, ci, si, sP, sT, big = e['P3'], max(e['e3'], .02), .08, 0., 1e9, None, None, .05, .15, max(1., .005 * e['P3']), 1e9, False
    else:
        P3 = o.period; e2 = max(o.eccentricity, .02); se = max(o.eccentricity_error, .03); a0 = o.semi_major_axis / o.parallax; sa = a0 * max(o.semi_major_axis_error / o.semi_major_axis, .04)
        ca, cb = o.conj_a_btjd, o.conj_b_btjd; ci = abs(np.cos(np.radians(o.inclination))); si = np.hypot(np.radians(o.inclination_error), .01); sT = np.hypot(.5 / o.significance * P3, 2.); sP = max(o.period_error, .3); big = o.parallax < .6
    t = L[row + '_tess'][0]; TE_ = float(np.round(np.median([x[0] for x in e['events']]))); ks = np.arange(int(np.ceil((-130 - (ca or 0)) / P3)), int(np.floor((1870 - (ca or 0)) / P3)) + 1); ks = ks if len(ks) > 1 else np.r_[ks, ks[-1] + 1]; early_ = max(-130., ca + P3 * ks[0] - 60) if ca is not None else 1e9

    class T:
        early = early_; TE = TE_; h = min(.09, P1 / 180); sf = .06; sf_new = .15; near = .3
        sc = np.array([.05, .03, .03, .05, .03, .03, .01, .03, .02, max(.05, sP / 5), .004 * P3, .03, .03, .01, .0001 * P1, .001, .01, .01, .003, .03])
        LO = np.array([.1, .3, .25, .1, .3, .25, .003, .005, .5, P3 * .95 - 1, TE_ - .52 * P3, -.8, -.8, -.5, P1 * .994, -.8, -.6, -.6, -.35, -7.]); HI = np.array([6., 5., 5., 6., 5., 4., .999, 1.4, 1.05, P3 * 1.05 + 1, TE_ + .52 * P3, .8, .8, .5, P1 * 1.006, .8, .6, .6, .35, 7.])

        def prior(s, q, W_, geo=False):
            m = q[:3].sum(); lA = 1 - q[6] * (1 + q[7])
            z = [(q[9] - P3) / sP] if ca is None else min((np.array([d[0] / sT, d[1] / sP, d[2] / sT, d[3] / sP]) for d in (S.gaia(q, W_, s.h, a, b, P3, ks) for a, b in ((ca, cb), (cb - P3 * (cb > ca), ca)))), key=lambda x: (x * x).sum())
            r = np.r_[z, (np.hypot(q[11], q[12]) - e2) / se, (abs(q[13]) - ci) / si, np.log(max(q[0], q[1]) / TOP.get(row, 2. if big else 1.3)) / (.13 if row in TOP else .5 if big else .3), (abs(q[0] / m - lA) * 4.2083 * (m * q[9] ** 2) ** (1 / 3) / 215.03 - a0) / sa]
            if ca is None: r = r[[0, 1, 3]]      # no dates, tilt or size from Gaia for this row: only its period and eccentricity
            if geo: return r
            return np.r_[r, min(0, lA) / .01, np.log(q[4] / r1(q[1])) / .15, np.log(q[5] / r1(q[2])) / .1, np.log(q[3] / r1(q[0])) / .2, np.log(q[7] / (q[2] / q[1]) ** 4.5) / .4, np.log(max(lA, 1e-3) / q[6] / (q[0] / q[1]) ** 4.5) / .7, (q[8] - .95) / .07]

        def first(s, g, P):
            b = np.zeros(20); u = np.exp(g.normal() * .2) * TOP[row] if row in TOP else np.exp(g.normal() * .3) * (2. if big else 1.); x, y, z = u * g.uniform(.6, 1.6), u, u * g.uniform(.5, 1.); l = np.array([x, y, z]) ** 4.; l /= l.sum()
            b[:9] = x, y, z, r1(x), r1(y), r1(z), l[1], min(1.3, l[2] / l[1]), .95; w = g.random() * 6.3; b[9:13] = P3 + g.normal() * sP, TE_ + g.uniform(-.5, .5) * P3, e2 * np.cos(w), e2 * np.sin(w); b[13] = g.choice([1, -1]) * ci + g.normal() * si
            k = g.integers(2); T1 = e['near'][k]; b[14] = P; b[15] = (T1 - TE_) / P; b[16] = np.pi / 2 * (e['phase'] - .5) * (1 if k == 0 else -1); b[17] = g.normal() * .1; b[18] = g.choice([1, -1]) * e['b'] * r1(y) * 1.5 / (4.2083 * ((y + z) * P * P) ** (1 / 3)); b[19] = g.uniform(-np.pi, np.pi)
            return b
    return T


for r_ in EV:
    e = EV[r_]; S.CLASSES[r_] = make(r_); S.SPOTTED[r_] = (e['near'][0], e['near'][1], e['P']); S.LOOSE += (r_,); S.Z[r_ + '_tess'] = L[r_ + '_tess']; S.Z[r_ + '_ground'] = np.zeros((3, 0)); S.EV[r_] = [(x[0], max(.002, x[1]), x[4], 2) for x in e['events']]


def family(p): return ('with' if np.cos(p[19]) > 0 else 'against') + (', near +' if p[12] > 0 else ', near -')


def polish(a): return S.polish(a)


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    do = sys.argv[1]
    if do == 'starts':
        k, TL, sd = sys.argv[2], float(sys.argv[3]), int(sys.argv[4]); P = EV[k]['P']; F = W + f'starts-{k}.json'
        with ProcessPoolExecutor(4) as e: R = [x for r in e.map(S.starts, [(k, TL, sd + i, P * .9993, P * 1.0007) for i in range(4)]) for x in r]
        R = sorted({round(x[0], 2): x for x in (json.load(open(F)) if os.path.exists(F) else []) + R}.values(), key=lambda x: x[0])[:200]; json.dump([[round(c, 2), np.round(p, 6).tolist()] for c, p in R], open(F, 'w')); print(k, len(R), 'starts;', len(EV[k]['events']), 'eclipses')
        for c, p in R[:8]: print('  %7.1f %-16s' % (c, family(p)), ' '.join('%s=%.3f' % (S.NAMES[i], p[i]) for i in (0, 1, 2, 9, 11, 12, 13, 14, 16, 17, 18, 19)), 'lean %.0f' % S.lean(p))
    if do == 'light':
        k, TL = sys.argv[2], float(sys.argv[3]); R = json.load(open(W + f'starts-{k}.json')); F = D + 'solutions.json'; J = json.load(open(F)) if os.path.exists(F) else {}; fam = {}; old = J.get(k, {})
        for c, p in R:
            f = family(p)
            if len(fam.get(f, [])) < 3 and c < R[0][0] + 60: fam.setdefault(f, []).append(p)
        for f in old: fam.setdefault(f, []).insert(0, old[f][1])
        fam = dict(sorted(fam.items(), key=lambda z: old.get(z[0], [1e9])[0])[:4]); jobs = [(k, v, i + int(time.time()) % 997, TL) for i, v in enumerate(fam.values())]; names = list(fam); n = len(jobs); i = 0
        while len(jobs) < 4: jobs.append((k, fam[names[i % n]][-1:] , 50 + i + int(time.time()) % 997, TL)); names.append(names[i % n]); i += 1
        with ProcessPoolExecutor(4) as e: Q = list(e.map(polish, jobs))
        for q in Q:
            for c, p in q:
                f = family(p)
                if f not in old or c < old[f][0]: old[f] = [round(c, 1), np.round(p, 7).tolist()]
        J = json.load(open(F)) if os.path.exists(F) else {}; J[k] = dict(sorted(old.items(), key=lambda z: z[1][0])); json.dump(J, open(F, 'w'), indent=0); X = S.Star(k); print(k, len(X.T), 'points; no eclipse chi2 %.0f' % X.flat())
        for f in J[k]: print(' ', f, J[k][f][0], 'lean %.1f' % S.lean(J[k][f][1]), ' '.join('%s=%.3f' % z for z in zip(S.NAMES, J[k][f][1])))
    if do == 'ztf':
        out = []; d = pd.read_csv(D + 'ztf.csv.gz'); J = json.load(open(D + 'solutions.json'))
        def say(x): out.append(x); print(x)
        for k in sorted(set(d.row) & set(J)):
            g = d[d.row == k].sort_values('t'); t, f, e = g.t.values, np.ones(len(g)), np.ones(len(g))
            for o in g.obj.unique(): i = (g.obj == o).values; f[i] = 10 ** (-.4 * (g.mag.values[i] - np.median(g.mag.values[i]))); e[i] = max(.008, 1.48 * np.median(abs(f[i] - 1)))
            say('%s: %d points of ZTF, BTJD %.0f to %.0f; chi2 with no eclipse (25 at most a point) %.0f' % (k, len(t), t.min(), t.max(), (((f - 1) / e).clip(-5, 5) ** 2).sum()))
            for fam, (c, q) in J[k].items():
                X = S.Star(k); X.T = t; X.n = len(t); X.span = min(t.min(), X.TE) - 5, max(t.max(), X.TE) + 5; m = X.light(np.array(q))[0]; w = 1 / e ** 2; b, y = 1 - m, 1 - f; u = (b > 0) & (abs(y - b) < 5 * e); a = (w * y * b)[u].sum() / (w * b * b)[u].sum()
                s = 'fit %.0f, %s: chi2 %.0f; %d points in a foretold eclipse of over 1%%; depth seen over foretold %.2f +- %.2f' % (c, fam, (((f - m) / e).clip(-5, 5) ** 2).sum(), (b > .01).sum(), a, 1 / np.sqrt((w * b * b)[u].sum())); z = []
                for lo in range(1200, 3700, 365):
                    i = u & (t >= lo) & (t < lo + 365)
                    if (w * b * b)[i].sum() > 0 and (b[i] > .01).sum() > 3: z.append('%d: %.1f+-%.1f%% for %.1f' % (round(2014.94 + (lo + 180) / 365.25), 100 * (w * y * b)[i].sum() / (w * b)[i].sum(), 100 / np.sqrt((w * b * b)[i].sum()) * (w * b * b)[i].sum() / (w * b)[i].sum(), 100 * (w * b * b)[i].sum() / (w * b)[i].sum()))
                say('  ' + s + '\n      by year, seen for foretold: ' + ', '.join(z))
        open(D + 'ztf-output.txt', 'w').write('\n'.join(out) + '\n')
    if do == 'asassn':      # the house's ASAS-SN visits (asassn.csv.gz), which no fit has seen: what each year shows of the eclipses foretold
        out = []; d = pd.read_csv(D + 'asassn.csv.gz'); J = json.load(open(D + 'solutions.json'))
        for k in sorted(set(d.row) & set(J)):
            g = d[d.row == k].sort_values('btjd'); t = g.btjd.values; y = 1 - 10 ** (-.4 * g.depth_mmag.values / 1e3); e = np.maximum(g.err_mmag.values / 1086, .012)
            for fam, (c, q) in J[k].items():
                X = S.Star(k); X.T = t; X.n = len(t); X.span = min(t.min(), X.TE) - 5, max(t.max(), X.TE) + 5; b = 1 - X.light(np.array(q))[0]; w = 1 / e ** 2; u = (b > .003) & (abs(y - b) < 6 * e + .3 * b); z = []
                for yr0 in range(2014, 2027):
                    i = u & (2014.94 + t / 365.25 >= yr0) & (2014.94 + t / 365.25 < yr0 + 1)
                    if i.sum(): z.append('%d: %.1f+-%.1f%% for %.1f (%d)' % (yr0, 100 * (w * y)[i].sum() / w[i].sum(), 100 / np.sqrt(w[i].sum()), 100 * (w * b)[i].sum() / w[i].sum(), i.sum()))
                x = '%s fit %.0f, %s: chi2 %.0f (no eclipse %.0f); seen over foretold %.2f +- %.2f; by year, seen for foretold (visits): %s' % (k, c, fam, (((y - b) / e).clip(-5, 5) ** 2).sum(), ((y / e).clip(-5, 5) ** 2).sum(), (w * y * b)[u].sum() / (w * b * b)[u].sum(), 1 / np.sqrt((w * b * b)[u].sum()), ', '.join(z)); out.append(x); print(x)
        open(D + 'asassn-output.txt', 'w').write('\n'.join(out) + '\n')
    if do == 'say':
        out = []; J = json.load(open(D + 'solutions.json')); yr = lambda t: 2014.94 + t / 365.25; from weigh import day
        def say(x): out.append(x); print(x, flush=True)
        for k in (sys.argv[2:] or J):
            X = S.Star(k); say('\n==== %s (TIC %d, %.4f d in %.1f d): %d points, chi2 with no eclipse %.0f' % (k, EV[k]['tic'], EV[k]['P'], O.period[k] if k in O.index else EV[k]['P3'], len(X.T), X.flat())); best = next(iter(J[k].values()))[0]
            for fam, (c, q) in J[k].items():
                if c > best + 40: say('%s: chi2 %.0f' % (fam, c)); continue
                q = np.array(q); e = S.errors(X, q); r, m = X.res(q, parts=True); lA = 1 - q[6] * (1 + q[7]); say('%s: chi2 %.0f (priors %.1f), lean %.1f deg; light of A %.2f, B %.2f, C %.2f; e1 %.3f, e2 %.3f' % (fam, c, (r[-1] ** 2).sum(), S.lean(q), lA, q[6], q[6] * q[7], np.hypot(q[16], q[17]), np.hypot(q[11], q[12])))
                say('  ' + ' '.join('%s=%.4g(%.1g)' % z for z in zip(S.NAMES, q, e)))
                E = S.eclipses(X, q, -900., 15000.); hrs = np.median([x[2] for x in E if x[1] > .003]); y = lambda E, d: '; '.join('%.1f to %.1f (to %.0f%%)' % (yr(g[0][0]), yr(g[-1][0]), 100 * q[8] * max(x[1] for x in g)) for g in S.groups([x for x in E if x[1] * q[8] > d and x[2] < 2.2 * hrs], 500) if len(g) > 2)
                say('  seasons over 1%: ' + y(E, .01)); cr = []; Y = S.Star(k); W_ = S.path(q, Y.TE, min(1000., Y.TE) - 5, 6200., Y.h); m2 = q[1] + q[2]
                for n in range(int((1320 - q[10]) // q[9]), int((5100 - q[10]) // q[9]) + 1):      # the lone star and the pair in line
                    for fr in (True, False):
                        try: tc = S.M.conj(q, *W_, Y.h, q[10] + n * q[9] + (0 if fr else .5 * q[9]), fr)
                        except Exception: continue
                        g = np.arange(tc - 2.5, tc + 2.5, .02); g = g[(g > 1310) & (g < 5190)]
                        if not len(g): continue
                        w = min((np.hypot(*(a[j, :2] - a[0, :2])) - q[3] - q[3 + j], t, 'BC'[j - 1]) for t in g for a in (S.M.at(*W_, Y.h, t),) for j in (1, 2)); cr.append((tc, 'in front' if fr else 'behind', w))
                say('  lone star and pair in line, gap between discs (Rsun; below 0 they cross): ' + ', '.join('%.0f %s %.1f' % (a, b, w[0]) for a, b, w in cr))
                say('  next: ' + ', '.join('%s %.1f%%' % (day(x[0])[:16], 100 * q[8] * x[1]) for x in E if 4382 < x[0] < 4470 and x[1] * q[8] > .005))
        if len(sys.argv) < 3: open(D + 'output.txt', 'w').write('\n'.join(out) + '\n')
    if do == 'figure':
        import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; J = json.load(open(D + 'solutions.json')); K = [k for k in sys.argv[2:] or J]; n = (len(K) + 3) // 4; yr = lambda t: 2014.94 + np.asarray(t) / 365.25
        fig, ax = plt.subplots(n, 4, figsize=(17, 3.1 * n), facecolor='#fcfcfb', squeeze=False)
        for a, k in zip(ax.flat, K):
            X = S.Star(k); fam = next(iter(J[k])); q = np.array(J[k][fam][1]); e = EV[k]; E = S.eclipses(X, q, 1000., 6500.); near = np.median([x[2] for x in E]) if E else 1
            P = q[14]; T1 = X.TE + q[15] * P      # the eclipses at phase1 and the others
            G = sorted((x for x in E if x[2] < 2.5 * near), key=lambda x: x[0]); i0 = min(range(len(G)), key=lambda i: abs(G[i][0] - T1)); W2 = {i0: 0}      # which of the two each eclipse is, carried from one to the next
            for o_ in (range(i0 + 1, len(G)), range(i0 - 1, -1, -1)):
                last = {0: T1}
                for i in o_:
                    d_ = {w: abs((abs(G[i][0] - last[w]) / P + .5) % 1 - .5) for w in last}; w = min(d_, key=d_.get); w = w if d_[w] < .12 else 1 - w; W2[i] = w; last[w] = G[i][0]
            for w, col, lab in ((0, '#2a78d6', 'one eclipse'), (1, '#eb6834', 'the other')):
                z = [x for i, x in enumerate(G) if W2[i] == w]; zt = np.array([x[0] for x in z] or [0.]); zd = np.array([100 * q[8] * x[1] for x in z] or [np.nan]); zd = np.array([np.median(zd[max(0, i - 2):i + 3]) for i in range(len(zd))]); g_ = np.flatnonzero(np.diff(zt) > 4 * P) + 1; a.plot(yr(np.insert(zt, g_, zt[g_ - 1] + 1)), np.insert(zd, g_, np.nan), '-', color=col, lw=1.8)
                o = [v for v in e['events'] if (abs(((v[0] - T1) / P + .5) % 1 - .5) < .2) == (w == 0)]; a.plot(yr([v[0] for v in o]), [v[3] for v in o], 'o', color=col, ms=5, mec='#fcfcfb', mew=.8, label=lab)
            a.set_xlim(2018, 2032); a.set_ylim(bottom=0); a.set_title('%s: %.1f d in %.0f d' % (k, e['P'], q[9]), loc='left', fontsize=10.5, color='#0b0b0b'); a.set_facecolor('#fcfcfb'); a.grid(color='#e1e0d9', lw=.6); a.tick_params(colors='#52514e', labelsize=8.5); [a.spines[z].set_visible(False) for z in ('top', 'right')]
        for a in list(ax.flat)[len(K):]: a.set_visible(False)
        for r in ax: r[0].set_ylabel('light lost (%)', color='#52514e', fontsize=9)
        ax[0, 0].legend(frameon=False, fontsize=8.5, loc='upper left'); fig.suptitle('How much light each star loses at its eclipses.  Dots: TESS.  Lines: three stars under gravity.  Blue and orange: the two eclipses of each turn.', x=.01, ha='left', fontsize=11, color='#52514e'); plt.tight_layout(rect=(0, 0, 1, .985)); plt.savefig(D + 'turning.png', dpi=80)
    if do == 'calendar':
        J = json.load(open(D + 'solutions.json')); R = []; yr = lambda t: 2014.94 + t / 365.25; far = 99999.
        def one(a):
            k, fam = a; c, q = J[k][fam]; q = np.array(q); X = S.Star(k); X.res(q); t0, t1 = X.T.min(), X.T.max(); E = [x for x in S.eclipses(X, q, -5000., 16000.)]; P = q[14]; b = (E[0][0] if E else 0); near = np.median([x[2] for x in E]); E = [x for x in E if x[2] < 2.5 * near]; big = [x for x in E if x[1] * q[8] > .01]
            t = np.array([x[0] for x in big]); g = np.split(np.arange(len(t)), np.flatnonzero(np.diff(t) > 12 * P) + 1); inside = [i for i in g if len(i) and t[i[-1]] > t0 and t[i[0]] < t1]; last = inside[-1]; nxt = [i for i in g if len(i) > 2 and t[i[0]] > max(t[last[-1]], 4400.)]
            now = [x[1] * q[8] for x in E if 4384 < x[0] < 4384 + 2.2 * P]; m = max(big[i][1] for i in last) * q[8]; o = S.lean(q)
            W_ = S.path(q, X.TE, 1300. - .8 * max(0, q[9] - 800.), 4300. + .8 * max(0, q[9] - 800.), X.h); cj = {}
            for fr in (True, False):      # when the pair lines up in front of the lone star and behind it, near 2021
                z = [S.M.conj(q, *W_, X.h, q[10] + n * q[9] + (0 if fr else .5 * q[9]), fr) for n in range(-9, 10) if 1500 < q[10] + n * q[9] < 3900]; z = [x for x in z if 1330 < x < 4270]; cj[fr] = round(min(z, key=lambda x: abs(x - 2700)), 0) if z else np.nan
            wob = round(abs(q[0] / q[:3].sum() - (1 - q[6] * (1 + q[7]))) * 4.2083 * (q[:3].sum() * q[9] ** 2) ** (1 / 3) / 215.03, 2)
            return dict(row=k, fit=fam, chi2=c, points=len(X.T), P1=round(P, 3), P3=round(q[9], 1), begins=round(yr(t[last[0]]), 1) if t[last[0]] > -4900 else np.nan, ends=round(yr(t[last[-1]]), 1) if t[last[-1]] < 15900 else np.nan, again=round(yr(t[nxt[0][0]]), 1) if nxt else np.nan, deepest_pct=round(100 * m, 1), january_2027_pct=round(100 * max(now or [0.]), 1), lean=round(o, 1), e3=round(np.hypot(q[11], q[12]), 2), tilt3=round(np.degrees(np.arcsin(abs(q[13]))), 1), mA=round(q[0], 2), mB=round(q[1], 2), mC=round(q[2], 2), light_A=round(1 - q[6] * (1 + q[7]), 2), gaia_orbit_used=k in O.index, pair_in_front_btjd=cj[True], pair_behind_btjd=cj[False], wobble_au=wob)
        for k in J:
            b = next(iter(J[k].values()))[0]; R += [one((k, f)) for f in J[k] if J[k][f][0] < b + 60]
        d = pd.DataFrame(R); d.to_csv(D + 'calendar.csv', index=False); pd.set_option('display.width', 250, 'display.max_columns', 30); print(d.to_string(index=False))
    if do == 'sectors':
        J = json.load(open(D + 'solutions.json')); out = []
        for k, secs in dict(R5441=(120, 121, 127, 128), R5653=(119, 120, 126, 127), R5658=(121, 122, 128), R7566=(122, 128, 129), R9578=(118, 121, 124, 127, 130)).items():
            b = next(iter(J[k].values()))[0]
            for f in J[k]:
                if J[k][f][0] > b + 60: continue
                q = np.array(J[k][f][1]); X = S.Star(k); X.res(q); E = [x for x in S.eclipses(X, q, 4300., 5000.)]; P = q[14]; T1 = X.TE + q[15] * P; near = np.median([x[2] for x in E])
                for s in secs:
                    t0 = 4600 + 27.1 * (s - 120); z = [x for x in E if t0 - 2 < x[0] < t0 + 28 and x[2] < 2.5 * near]
                    d = [max([100 * q[8] * x[1] for x in z if (abs(((x[0] - T1) / P + .5) % 1 - .5) < .2) == w] or [0.]) for w in (True, False)]; out.append(dict(row=k, fit=f, sector=s, deeper_pct=round(max(d), 1), shallower_pct=round(min(d), 1), first_btjd=round(z[0][0], 2) if z else np.nan))
        d = pd.DataFrame(out); d.to_csv(D + 'sectors.csv', index=False); print(d.to_string(index=False))
