"""TIC 13495201 (R3421) and TIC 258340407 (R3351): eclipse period against Gaia DR4's SB1 period (3.7 and 3.3 sigma), and
how many such differences the whole second-look sample should hold.
Per star: template times (ecl.py) in every sector 1-111 that holds it, on the cube 3 x 3 and 5 x 5 apertures, QLP SAP and
TESS-SPOC SAP; linear ephemeris per product; lost-light centroid; Gaia G visits on the TESS line and the chi2 gain of an
eclipse at one period carried from the TESS epoch back to the Gaia years (TESS period against Gaia's), with the fraction
of trial phases that do as well by chance.
Sample: dP_sigma of the 266 stars in second-look-screen/timing/timing.csv: robust width and tail counts.
Writes periods-events.csv and periods-output.txt beside this script.
Run from the repository root: python3 reviews/2026-12-20-next-400-second-look/gaia-disagreements/periods.py"""
import os, re, sys, math
import numpy as np, pandas as pd
from scipy.stats import norm
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ecl
log = []; yr = lambda b: 2000 + (b + 2457000 - 2451545)/365.25


def pr(*a):
    s = ' '.join(str(x) for x in a); s = re.sub(r'np\.(?:float64|int64)\(([^()]+)\)', r'\1', s); print(s, flush=True); log.append(s)


def run(TIC, P0, T0, dur_h, secs, K1):
    pr(f'TIC {TIC}')
    ev, tpl, wins = ecl.time_star(TIC, P0, T0, dur_h/24*1.25, secs, prefer=('cube3', 'qlp', 'tspoc'))
    ev['flags'] = np.where(ev.depth_ppt < 4*ev.depth_err, 'not detected', np.where(ev.flagged_frac > 0.5, 'quality-flagged frames', '')); ev.loc[ev.edge, 'flags'] = 'fit at the edge of its range'
    for r in ev.itertuples():
        d = ecl.diff_centroid(TIC, r.sector, r.t_mid, dur_h/24*1.25) if r.product == 'cube3' else None
        ev.loc[r.Index, 'centroid_offset_arcsec'] = round(math.hypot(d[0], d[1]), 1) if d else np.nan
    ok = ev[(ev.depth_ppt > 4*ev.depth_err) & ~ev.edge & ~((ev.flagged_frac > 0.9) & (ev.rms_ppt > 10))]; fits = {}
    for prod in ('cube3', 'cube5', 'qlp', 'tspoc'):
        e = ok[ok['product'] == prod]
        if e.cycle.nunique() < 3: continue
        r = ecl.linfit(e.cycle, e.t_mid, np.hypot(e.t_err_min, 0.5)/1440); fits[prod] = r
        pr(f'   {prod:6s} n {len(e)}: P {r["P"]:.6f} +- {r["eP"]:.6f}, T0 {r["T0"]:.5f}, chi2 {r["chi2"]:.1f}/{r["dof"]}; O-C (min) {np.round((e.t_mid - r["T0"] - r["P"]*e.cycle).values*1440, 1).tolist()} +- {np.round(e.t_err_min.values, 1).tolist()} at cycles {e.cycle.tolist()}; depth {np.round(e.depth_ppt.values, 1).tolist()}')
    r = fits['cube3']; PT, TT = r['P'], r['T0']; e = ok[ok['product'] == 'cube3']
    pr(f'   lost-light centroid offsets (cube, arcsec): {e.centroid_offset_arcsec.tolist()}; template depth {tpl.depth*1e3:.1f} ppt')
    q, er, C, sol = ecl.orbit(TIC); PG, ePG = q[0], er[0]; d = ecl.draws(q, er, C)
    pr(f'   Gaia {sol}: P {PG:.5f} +- {ePG:.5f}, e {q[1]:.3f} +- {er[1]:.3f}, omega {math.degrees(q[2]):.0f} +- {math.degrees(er[2]):.0f}, K1 {K1:.1f} km/s; TESS - Gaia {PT - PG:+.5f} d = {(PT - PG)/math.hypot(ePG, r["eP"]):+.2f} sigma ({(PT - PG)/PG*1e6:+.0f} ppm)')
    for side in 'AB':
        c0 = ecl.conj(q, side); cd = ecl.conj(d, side); cd = c0 + ((cd - c0 + PG/2) % PG - PG/2); Tn = TT + round((c0 - TT)/PT)*PT
        pr(f'   conjunction {side}: eclipse - conjunction {(Tn - c0)/PT:+.4f} +- {np.std(cd)/PT:.4f} cycles; separation {ecl.sep(q, side):.2f} a')
    t, f, n, g0 = ecl.gaia_visits(TIC); x = ((t - TT + PT/2) % PT) - PT/2; oot = np.abs(x) > 0.75*dur_h/24; base = np.median(f[oot]); sd = 1.4826*np.median(np.abs(f[oot] - base)); dd = (base - f)/sd
    pr(f'   Gaia G: {len(t)} visits {yr(t.min()):.2f}-{yr(t.max()):.2f}, G {g0:.2f}, scatter {sd*1e3:.2f} ppt; within 0.75 durations of a TESS-line centre (BTJD, cycle, hours, deficit ppt, sigma, template ppt, 1-sigma drift of the line there in h): ' +
       ('; '.join(f'{t[i]:.4f} {round((t[i] - TT)/PT)} {x[i]*24:+.2f} {1e3*(base - f[i]):+.1f} {dd[i]:+.1f} {1e3*tpl(np.array([x[i]]))[0]:.1f} {abs(round((t[i] - TT)/PT) - r["npiv"])*r["eP"]*24:.2f}' for i in np.where(np.abs(x) < 0.75*dur_h/24)[0]) or 'none'))
    pr(f'      largest deficits of all visits (sigma, hours from a TESS-line centre): {[(round(dd[i], 1), round(x[i]*24, 1)) for i in np.argsort(-dd)[:4]]}')
    s2 = sd**2; fr = np.clip(f, base - 6*sd, None); cn = np.sum((fr - np.median(fr))**2)/s2; n0 = round((0.5*(t.min() + t.max()) - TT)/PT)
    gain = lambda P, p=0.0: cn - ecl.gaia_chi(t, fr, tpl, TT + n0*P + p*P, P)[0]/s2
    fa = np.array([gain(PT, p) for p in np.arange(0, 1, 0.002)])
    xg = ((t - (TT + n0*PG) + PG/2) % PG) - PG/2
    pr(f'      chi2 gain of an eclipse carried back at one period (deficits clipped at 6 sigma): TESS period {gain(PT):.1f}, Gaia period {gain(PG):.1f} ({int((np.abs(xg) < 0.4*dur_h/24).sum())} visits would be in eclipse); fraction of 500 trial phases at the TESS period with at least the gain at phase 0: {np.mean(fa >= fa[0]):.3f}')
    ev['tic'] = TIC; ev['kind'] = 'P'; g = tpl.g[tpl.v > 0.05*tpl.depth]; ev['T14_h'] = round((g.max() - g.min())*24, 1)
    return ev[['tic', 'sector', 'product', 'kind', 'cycle', 't_mid', 't_err_min', 'depth_ppt', 'depth_err', 'T14_h', 'rms_ppt', 'cadence_min', 'flagged_frac', 'centroid_offset_arcsec', 'flags']]


def sample():
    t = pd.read_csv(os.path.join(ecl.SCREEN, 'timing', 'timing.csv')); z = t.dP_sigma[np.isfinite(t.dP_sigma)].values; n = len(z)
    k = np.median(np.abs(z))/0.6745
    pr(f'Sample: {n} stars with a period difference; median |z| {np.median(np.abs(z)):.3f} (0.674 if Gaia\'s errors were right) -> Gaia\'s period errors are low by a factor {k:.2f}; rms {z.std():.2f}; positive {int((z > 0).sum())}, negative {int((z < 0).sum())}')
    for thr in (2.0, 2.5, 3.0, 3.25, 3.5, 4.0):
        pr(f'   |z| > {thr}: observed {int((np.abs(z) > thr).sum())}; expected {n*2*norm.sf(thr):.1f} with Gaia\'s errors as given, {n*2*norm.sf(thr/k):.1f} with errors scaled by {k:.2f}')
    big = t[np.abs(t.dP_sigma) > 3.2][['tic', 'tier', 'period_days', 'gaia_P', 'gaia_eP', 'dP_sigma']].sort_values('dP_sigma')
    pr('   beyond 3.2 sigma: ' + '; '.join(f'TIC {r.tic} P {r.period_days:.4f} ({r.dP_sigma:+.2f}; scaled {r.dP_sigma/k:+.2f})' for r in big.itertuples()))
    lo = t[np.isfinite(t.dP_sigma)]; rel = (lo.gaia_eP/lo.gaia_P)
    for a, b in ((0, 1e-4), (1e-4, 1)):
        m = (rel >= a) & (rel < b); zz = lo.dP_sigma[m].values
        pr(f'   Gaia relative period error {a:g} to {b:g}: {m.sum()} stars, median |z| {np.median(np.abs(zz)):.2f}, beyond 3: {int((np.abs(zz) > 3).sum())}')


if __name__ == '__main__':
    a = run(13495201, 18.399443094, 3527.6136261, 1.6, [54, 81, 92], 54.99)
    b = run(258340407, 11.739868587, 3150.9383218, 5.94, [26, 40, 52, 53, 79, 80], 14.18)
    pd.concat([a, b]).to_csv(os.path.join(HERE, 'periods-events.csv'), index=False, float_format='%.6f')
    sample()
    open(os.path.join(HERE, 'periods-output.txt'), 'w').write('\n'.join(log) + '\n')
