"""Gaia DR4's new outer orbits (house census, dr4-outer-ltte.csv: photocentre Orbital/AstroSpectroSB1 solutions of
significance >= 5 on catalogue rows not covered before) tested against the TESS eclipse clocks.

Each solution fixes the pair's light-travel curve up to one factor: the pair's orbit about the triple's centre is
k x a0/plx, k = 1 when the third body is dark, k > 1 when it gives light (k < 0 when it outshines the pair's share).
Model for each row's TESS sector means (primaries and secondaries, each kind its own offset):
    O-C = c0 [+ c0s for secondaries] + c1 n + k L(t),  L from DR4's P, e, omega, T_peri, i, a0/plx
reported as: chi2 of a line, chi2 with k free (k +- error), chi2 at k = 1, and the share of 1,000 random outer phases
(T_peri shifted) that fit as well as DR4's own phase. Rows whose dynamical term (dyn_over_ltt in the census file, the
third body's pull on the pair's period over the light-travel amplitude) exceeds 0.5 are listed but not fitted: for them
a light-travel curve alone is the wrong model (three-body fits under Triples).
Eclipse times: timing/ruwe_all_sectors.run on every SPOC, TESS-SPOC and QLP light curve to sector 110 (QLP's sectors
14-15, 80, 85 and 100 on left out for their clocks), sector means by ruwe_all_sectors.sector_means.
DYNMAX=1.5 fits those up to 1.5x as well (indicative only; outputs tagged -dyn). Run from the repository root:  python3 reviews/duet-findings/triples/dr4_outer_ltt.py   (network: stpubdata)
Writes triples/dr4-outer-ltt-sectors.csv, dr4-outer-ltt.csv, dr4-outer-ltt-output.txt."""
import os, sys, csv, math
import numpy as np, pandas as pd
D = 'reviews/duet-findings/'
sys.path.insert(0, D + 'timing')
import ruwe_all_sectors as R

def delay(t, r):
    P, e, tp, om, inc, a = r['P_out'], r['e'], r['t_peri_btjd'], r['omega'], r['i'], r['a0_mas']/r['plx']
    M = 2*np.pi*(np.asarray(t, float) - tp)/P; E = M.copy()
    for _ in range(80): E = E - (E - e*np.sin(E) - M)/(1 - e*np.cos(E))
    nu = 2*np.arctan2(np.sqrt(1 + e)*np.sin(E/2), np.sqrt(1 - e)*np.cos(E/2))
    return a*(1 - e*np.cos(E))*np.sin(nu + math.radians(om))*math.sin(math.radians(inc))*8.3167

def wls(X, y, s):
    A = X/s[:, None]; c, *_ = np.linalg.lstsq(A, y/s, rcond=None); res = (y - X @ c)/s
    cov = np.linalg.pinv(A.T @ A); return c, float(res @ res), np.sqrt(np.diag(cov))

def test(sm, r, P):
    t = sm.btjd.values; y = sm.oc_min.values; s = np.hypot(sm.err_min.values, 0.5)
    n = np.round((t - t[0])/P); sec = (sm.kind.values == 'sec').astype(float)
    base = [np.ones_like(t), n] + ([sec] if sec.any() and (1 - sec).any() else [])
    X0 = np.column_stack(base); L = delay(t, r)
    _, c_line, _ = wls(X0, y, s)
    c, c_k, se = wls(np.column_stack(base + [L]), y, s)
    _, c_1, _ = wls(X0, y - L, s)
    null = np.array([wls(np.column_stack(base + [delay(t, dict(r, t_peri_btjd=r['t_peri_btjd'] + f*r['P_out']))]), y, s)[1]
                     for f in (np.arange(1000) + 0.5)/1000])
    return dict(n_pts=len(t), dof_k=len(t) - X0.shape[1] - 1, chi2_line=c_line, chi2_k=c_k, k=c[-1], k_err=se[-1], chi2_k1=c_1,
                null_frac=float((null <= c_k).mean()), L_range_tess=float(np.ptp(L)), span_yr=float(np.ptp(t)/365.25))

DYNMAX = float(os.environ.get('DYNMAX', 0.5))   # DYNMAX=1.5 also fits rows whose dynamical term is up to 1.5x (indicative)
if __name__ == '__main__':
    cen = pd.read_csv(D + 'triples/dr4-outer-ltte.csv')
    out, secs, lines = [], [], []
    say = lambda s: (print(s, flush=True), lines.append(s))
    say(f'{len(cen)} DR4 outer orbits (census); light-travel test on TESS sector means')
    for _, r in cen.iterrows():
        r = r.to_dict(); rid, tic = r['row_id'], int(r['tic'])
        if r['dyn_over_ltt'] > DYNMAX:
            say(f"{rid:6s} TIC {tic}: dynamical term {r['dyn_over_ltt']:.2f} x light travel, not fitted"); continue
        try:
            ev, eph = R.run(rid, tic, float(r['P_ecl']))
        except Exception as ex:
            say(f'{rid:6s} TIC {tic}: timing failed ({ex})'); continue
        if ev is None:
            say(f'{rid:6s} TIC {tic}: no light curves'); continue
        ev = ev[~((ev['product'] == 'qlp') & ev.sector.isin([80, 85]))]
        sm = R.sector_means(ev); sm = sm[sm.err_min < 10]
        sm.insert(0, 'row_id', rid); secs.append(sm)
        if sm.sector.nunique() < 3:
            say(f"{rid:6s} TIC {tic}: {sm.sector.nunique()} sectors timed, not tested"); continue
        d = test(sm, r, eph['P'])
        d.update(row_id=rid, tic=tic, P_ecl=eph['P'], P_out=r['P_out'], e_out=r['e'], ltt_pp_dr4=r['ltte_pp_min'],
                 n_sectors=sm.sector.nunique(), sec_snr=eph['sec_snr'])
        out.append(d)
        say(f"{rid:6s} TIC {tic}: {d['n_sectors']:2d} sectors {d['span_yr']:4.1f} yr (P_out {r['P_out']/365.25:4.1f} yr); "
            f"DR4 light travel spans {d['L_range_tess']:5.1f} min over TESS's epochs | line chi2 {d['chi2_line']:8.1f}; "
            f"k {d['k']:+6.2f} +- {d['k_err']:4.2f} chi2 {d['chi2_k']:7.1f} ({d['dof_k']} dof); k=1 chi2 {d['chi2_k1']:8.1f}; "
            f"random outer phase as good {d['null_frac']*100:4.1f}%")
    tg = '-dyn' if DYNMAX > 0.5 else ''
    pd.concat(secs).to_csv(D + f'triples/dr4-outer-ltt{tg}-sectors.csv', index=False)
    pd.DataFrame(out).to_csv(D + f'triples/dr4-outer-ltt{tg}.csv', index=False)
    open(D + f'triples/dr4-outer-ltt{tg}-output.txt', 'w').write('\n'.join(lines) + '\n')
