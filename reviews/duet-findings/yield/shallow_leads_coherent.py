"""Orbit-coherent test of the long-box sweep's shallow leads: do the dips at Gaia's conjunctions share one time
offset, as an eclipse would (an error in Gaia's periastron time moves every conjunction alike), more than the same
statistic does at random phases of the same light curve?

Light and tide model as shallow_leads_tide.py (QLP SAP, whole-sector harmonics of Gaia's period, one shape, per-sector
scale and quadratic). For a phase offset phi (phi = 0: Gaia's conjunctions A and B), every conjunction time is moved
by phi P, the tide is refitted with those windows masked (D/2 + 0.5 d + search half-width), and for each common shift
delta in -hw..+hw (step 0.05 d; hw = 0.75 D + 2 n sigma_P, at least 1.5 d) a box of the central duration D is fitted at
every covered event (linear baseline over +-(D/2 + 1.5 d); covered means 60% of the box and 15 points on each side).
S(delta) is the inverse-variance mean depth over the events (variance from each event's off-box rms with 2-h blocks,
floored at the median); the statistic is max over delta of S(delta)/its error. Phases within 1.5 D/P of either
conjunction are excluded from the random draws (200 per star, or n=<draws>). The FAP is the share of random phases whose statistic
reaches phi = 0's.

Run from the repository root: python3 reviews/duet-findings/yield/shallow_leads_coherent.py [TIC ...] [gaia] [n=<draws>]
With 'gaia' the search half-width is Gaia's own 2-sigma timing error, 2 hypot(n sigma_P, sigma_Tp), at least 0.5 d
(output -gaiahw). This suits eccentric orbits, whose periastron time is well defined; for near-circular ones
Gaia's sigma_Tp is set by the poorly defined periastron and gives a meaningless width.
Needs numpy, pandas, astropy, tess-point. Writes shallow-leads-coherent-output.txt (or -<ids> with TIC ids)."""
import importlib.util, sys
import numpy as np, pandas as pd

HERE = 'reviews/duet-findings/yield/'
spec = importlib.util.spec_from_file_location('slt', HERE + 'shallow_leads_tide.py')
slt = importlib.util.module_from_spec(spec); sys_argv = sys.argv; sys.argv = sys.argv[:1]; spec.loader.exec_module(slt); sys.argv = sys_argv
NDRAW = int(next((a[2:] for a in sys.argv if a.startswith('n=')), 200)); sys.argv = [a for a in sys.argv if not a.startswith('n=')]
GAIAHW = 'gaia' in sys.argv; sys.argv = [a for a in sys.argv if a != 'gaia']
STARS = [int(a) for a in sys.argv[1:]] or [429609973, 144394868, 38463534, 422151460, 405869365, 443394909]
TAG = ('' if not sys.argv[1:] else '-' + '-'.join(sys.argv[1:])) + ('-gaiahw' if GAIAHW else '')
OUT = []
def P_(s): print(s, flush=True); OUT.append(s)
rng = np.random.default_rng(11)


def event_depth(t, y, tc, D):
    sel = np.abs(t - tc) < D/2 + 1.5; tt, yy = t[sel], y[sel]; inb = np.abs(tt - tc) < D/2
    if inb.sum() < 0.6*D*48 or (tt < tc - D/2).sum() < 15 or (tt > tc + D/2).sum() < 15: return None
    A = np.vstack([np.ones_like(tt), tt - tc, -inb.astype(float)]).T
    q, *_ = np.linalg.lstsq(A, yy, rcond=None); res = yy - A @ q
    return q[2], np.std(res[~inb])/np.sqrt(inb.sum()/4)


def statistic(T, F, S, cen, P, D, hw, mhw, phi, N, keep=False):
    ts = {k: cen[k] + phi*P for k in ('A', 'B')}
    R, _, _ = slt.tide_fit(T, F, S, ts['A'], P, [(ts['A'], mhw + hw), (ts['B'], mhw + hw)], N)
    ev = []
    for k, c0 in ts.items():
        for n in np.arange(np.round((T.min() - c0)/P) - 1, np.round((T.max() - c0)/P) + 2):
            c = c0 + n*P
            if ((T > c - D/2 - hw) & (T < c + D/2 + hw)).sum() > 40: ev.append((k, c))
    best = (-np.inf, 0, [])
    for dl in np.arange(-hw, hw + 1e-9, 0.05):
        dd = []
        for k, c in ev:
            s = S[np.argmin(np.abs(T - c - dl))]; ks = S == s
            r = event_depth(T[ks], R[ks], c + dl, D)
            if r is not None: dd.append((k, s, r[0], r[1]))
        if len(dd) < 2: continue
        d = np.array([x[2] for x in dd]); e = np.array([x[3] for x in dd]); e = np.maximum(e, np.median(e))
        w = 1/e**2; m = np.sum(w*d)/np.sum(w); z = m*np.sqrt(np.sum(w))
        if z > best[0]: best = (z, dl, dd)
    return best


def main():
    g = pd.read_csv(slt.ROWS).set_index('tic'); ge = pd.read_csv(slt.GE).set_index('tic')
    for tic in STARS:
        r = g.loc[tic]; e = ge.loc[tic]; P = r.period
        R2 = max(e.M2, 0.08)**0.8; D = P/np.pi*np.arcsin(min(1, (e.R1 + R2)/e.a_Rsun))
        cen = slt.centres(r)
        T, F, S = [], [], []
        for s in slt.sectors(r):
            z = slt.glb.load(tic, s)
            if z is None: continue
            T.append(z[0]); F.append(z[1]); S.append(np.full(len(z[0]), s))
        T, F, S = np.concatenate(T), np.concatenate(F), np.concatenate(S)
        n = abs(round((np.median(T) - cen['A'])/P)); hw = max(1.5, 0.75*D + 2*n*r.period_error); mhw = D/2 + 0.5
        if GAIAHW: hw = max(0.5, 2*np.hypot(n*r.period_error, r.t_periastron_error))
        P_(f'TIC {tic}: P {P:.4f} d, e {r.eccentricity:.3f}, D {24*D:.1f} h, search half-width {hw:.2f} d, sectors {sorted(set(S.tolist()))}')
        for N in (2, 4):
            z0, dl0, dd0 = statistic(T, F, S, cen, P, D, hw, mhw, 0.0, N)
            # random phases away from both conjunctions
            phA = 0.0; phB = ((cen['B'] - cen['A'])/P) % 1; zs = []
            while len(zs) < NDRAW:
                phi = rng.uniform(0, 1)
                if min(abs((phi - p + 0.5) % 1 - 0.5) for p in (phA, phB)) < 1.5*D/P + hw/P: continue
                zs.append(statistic(T, F, S, cen, P, D, hw, mhw, phi, N)[0])
            zs = np.array(zs)
            P_(f'  N={N}: at Gaia\'s conjunctions z = {z0:.2f} at shift {dl0:+.2f} d ('
               + ', '.join(f'{k} s{s} {1e3*d:+.1f}+-{1e3*er:.1f}' for k, s, d, er in dd0)
               + f'); random phases z 50/90/99th {np.percentile(zs, 50):.2f}/{np.percentile(zs, 90):.2f}/{np.percentile(zs, 99):.2f}; FAP {np.mean(zs >= z0):.3f}')
    open(HERE + f'shallow-leads-coherent{TAG}-output.txt', 'w').write('\n'.join(OUT) + '\n')


if __name__ == '__main__':
    main()
