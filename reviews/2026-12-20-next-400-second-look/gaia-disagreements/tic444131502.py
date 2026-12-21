"""TIC 444131502 (R3498, probable; Gaia DR4 SB1, P = 16.6737 +- 0.0032 d): is 16.6877 d the true period, did it hold in
Gaia's years, and is the eclipser the target or the G = 15.2 star 2.15 arcsec away?
1. Times of the six eclipses in sectors 27, 67, 92, 94 (the only sectors 1-111 that hold the star; QLP and cubes only),
   template method of ecl.py on the cube 3 x 3 and 5 x 5 apertures and QLP SAP; period by epoch; fixed-aperture depths;
   lost-light centroid.
2. Gaia DR4 G epoch photometry of the target and of the two neighbours staged by the house (followup/neighbour-visits.csv)
   at the same visits; the period that carries the TESS epoch back to the Gaia eclipse; false-alarm check over phase.
3. Half period and a second eclipse: box scan of the fold at every phase, and the best candidate cycle by cycle.
4. Gaia's SB1 conjunctions against the eclipse.
5. Eclipse dates for 2027.
Writes tic444131502-events.csv, -gaia-visits.csv, -output.txt beside this script.
Run from the repository root: python3 reviews/2026-12-20-next-400-second-look/gaia-disagreements/tic444131502.py"""
import os, re, sys, math
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ecl
TIC = 444131502; P0, T0 = 16.687660622, 3796.7661875; W = 5.0/24; SECT = [27, 67, 92, 94]
NB = {'6750715113501093632': 'rival at 2.15 arcsec', '6750715113503547136': 'second neighbour'}
log = []
yr = lambda b: 2000 + (b + 2457000 - 2451545)/365.25


def pr(*a):
    s = ' '.join(str(x) for x in a); s = re.sub(r'np\.(?:float64|int64)\(([^()]+)\)', r'\1', s); print(s, flush=True); log.append(s)


def main():
    ev, tpl, wins = ecl.time_star(TIC, P0, T0, W, SECT, prefer=('cube3', 'qlp'))
    g = tpl.g[tpl.v > 0.05*tpl.depth]; t14 = (g.max() - g.min())*24
    pr(f'1. Eclipse times. Template (cube 3 x 3): depth {tpl.depth*1e3:.1f} ppt, first to last contact (5 percent of depth) {t14:.1f} h')
    ev['kind'] = 'P'; ev['T14_h'] = round(t14, 1); ev['flags'] = ''; ev['tic'] = TIC
    for r in ev.itertuples():
        d = ecl.diff_centroid(TIC, r.sector, r.t_mid, W) if r.product == 'cube3' else None
        ev.loc[r.Index, 'centroid_offset_arcsec'] = round(math.hypot(d[0], d[1]), 1) if d else np.nan
    fits = {}
    for prod in ('cube3', 'cube5', 'qlp'):
        e = ev[ev['product'] == prod]; r = ecl.linfit(e.cycle, e.t_mid, np.hypot(e.t_err_min, 0.5)/1440); fits[prod] = r
        a = e[e.sector <= 67]; b = e[e.sector >= 67]; ra = ecl.linfit(a.cycle, a.t_mid, np.hypot(a.t_err_min, 0.5)/1440); rb = ecl.linfit(b.cycle, b.t_mid, np.hypot(b.t_err_min, 0.5)/1440)
        pr(f'   {prod:6s}: P {r["P"]:.6f} +- {r["eP"]:.6f}, T0 {r["T0"]:.5f}, chi2 {r["chi2"]:.1f}/{r["dof"]}; O-C (min) {np.round((e.t_mid - r["T0"] - r["P"]*e.cycle).values*1440, 1).tolist()} +- {np.round(e.t_err_min.values, 1).tolist()} at cycles {e.cycle.tolist()}')
        pr(f'           depth (ppt) {np.round(e.depth_ppt.values, 1).tolist()} +- {np.round(e.depth_err.values, 1).tolist()}; P 2020.6-2023.7 {ra["P"]:.6f} +- {ra["eP"]:.6f}, P 2023.6-2025.6 {rb["P"]:.6f} +- {rb["eP"]:.6f}')
    e = ev[ev['product'] == 'cube3']
    for a, b in ((-40, -39), (4, 5)):
        x, y = e[e.cycle == a].iloc[0], e[e.cycle == b].iloc[0]; pr(f'   adjacent pair, cycles {a} and {b}: {y.t_mid - x.t_mid:.4f} +- {math.hypot(x.t_err_min, y.t_err_min)/1440:.4f} d (fixes the cycle count across the gaps: 65 +- 1 cycles from sector 27 to 67 would need 16.44 or 16.95 d)')
    pr(f'   lost-light centroid minus aperture-light centroid (cube, arcsec): {e.centroid_offset_arcsec.tolist()} (cannot separate a star 2 arcsec away)')
    PT, TT = fits['cube3']['P'], fits['cube3']['T0']
    ev[['tic', 'sector', 'product', 'kind', 'cycle', 't_mid', 't_err_min', 'depth_ppt', 'depth_err', 'T14_h', 'rms_ppt', 'cadence_min', 'flagged_frac', 'centroid_offset_arcsec', 'flags']].to_csv(
        os.path.join(HERE, 'tic444131502-events.csv'), index=False, float_format='%.6f')

    # 2. Gaia G
    q, er, C, sol = ecl.orbit(TIC); PG, ePG = q[0], er[0]
    t, f, n, g0 = ecl.gaia_visits(TIC)
    pr(f'2. Gaia DR4 G. Gaia {sol} period {PG:.5f} +- {ePG:.5f}; TESS - Gaia {PT - PG:+.5f} d = {(PT - PG)/ePG:+.2f} sigma')

    def show(t_, f_, nm):
        x = ((t_ - TT + PT/2) % PT) - PT/2; oot = np.abs(x) > 0.15; base = np.median(f_[oot]); sd = 1.4826*np.median(np.abs(f_[oot] - base)); dd = (base - f_)/sd
        pr(f'   {nm}: {len(t_)} visits {yr(t_.min()):.2f}-{yr(t_.max()):.2f}, scatter {sd*1e3:.2f} ppt; within 3.2 h of a TESS-line centre (BTJD, year, cycle, hours, deficit ppt, sigma, template ppt): ' +
           '; '.join(f'{t_[i]:.4f} {yr(t_[i]):.2f} {round((t_[i] - TT)/PT)} {x[i]*24:+.2f} {1e3*(base - f_[i]):+.1f} {dd[i]:+.1f} {1e3*tpl(np.array([x[i]]))[0]:.1f}' for i in np.where(np.abs(x) < 3.2/24)[0]))
        pr(f'      three largest deficits of all visits (sigma, hours from a TESS-line centre): {[(round(dd[i], 1), round(x[i]*24, 1)) for i in np.argsort(-dd)[:3]]}')
        return sd
    sd = show(t, f, f'target, median G {g0:.2f}')
    for sid, nm in NB.items():
        tn, fn, nn, gn = ecl.gaia_visits(source_id=sid, neighbours=True); fr = 10**(-0.4*(gn - g0))
        show(tn, fn, f'{nm} ({sid}), median G {gn:.2f}, {fr:.3f} of the target, would need a {tpl.depth*(1 + 0.093 + 0.054)/fr*1e3:.0f} ppt eclipse')
    s2 = sd**2; cn = np.sum((f - np.median(f))**2)/s2; tm = 0.5*(t.min() + t.max()); n0 = round((tm - TT)/PT)
    gain = lambda P: cn - ecl.gaia_chi(t, f, tpl, TT + n0*P, P)[0]/s2
    Pg = np.arange(16.60, 16.76, 0.0001); gg = np.array([gain(P) for P in Pg])
    loc = [(round(Pg[a], 4), round(gg[a])) for a in range(1, len(Pg) - 1) if gg[a] > gg[a - 1] and gg[a] >= gg[a + 1] and gg[a] > 100]
    pr(f'   one period from the Gaia visits to the TESS epoch (epoch fixed by TESS), chi2 gain over no eclipse in units of the scatter: TESS period {gain(PT):.0f}, Gaia period {gain(PG):.0f}; all periods 16.60-16.76 with gain > 100: {loc}')
    xv = t[np.argmax((np.median(f) - f))]; ncyc = round((xv - TT)/PT); flat = 0.75/24
    pr(f'   the 18 ppt visit is at full depth (target alone: {tpl.depth*1e3*(1 + 0.093 + 0.054):.1f} ppt after undoing the two neighbours\' light in the TESS aperture), so mid-eclipse was within about 0.75 h of it:')
    pr(f'      mean period over cycles {ncyc} to {fits["cube3"]["npiv"]:.0f} (2015.83 to 2023.3): {(fits["cube3"]["Tpiv"] - xv)/(fits["cube3"]["npiv"] - ncyc):.5f} +- {flat/(fits["cube3"]["npiv"] - ncyc):.5f} d; Gaia SB1 {PG:.5f} +- {ePG:.5f} ({((fits["cube3"]["Tpiv"] - xv)/(fits["cube3"]["npiv"] - ncyc) - PG)/ePG:+.1f} sigma); on Gaia\'s period the eclipse would miss that visit by {abs(ncyc - fits["cube3"]["npiv"])*(PT - PG):.1f} d')
    ph = np.arange(0, 1, 0.002); fa = np.array([cn - ecl.gaia_chi(t, f, tpl, TT + n0*PT + p*PT, PT)[0]/s2 for p in ph])
    pr(f'   same gain at 500 trial phases of the TESS period: {fa[0]:.0f} at phase 0, at most {fa[(ph > 0.02) & (ph < 0.98)].max():.0f} elsewhere; chance that the one deep visit falls within 2.5 h of a predicted centre: {5/24/PT:.3f}')
    x = ((t - TT + PT/2) % PT) - PT/2
    pd.DataFrame(dict(btjd=t, flux=f, n_ccd=n, hours_from_tess_line=x*24, cycle=np.round((t - TT)/PT).astype(int))).to_csv(os.path.join(HERE, 'tic444131502-gaia-visits.csv'), index=False, float_format='%.6f')

    # 3. half period, second eclipse
    pr('3. Half period and a second eclipse (cube 3 x 3, unflagged frames, 30-min bins, 1.5 d running median, primaries masked)')
    allp, allr = [], []
    for s in SECT:
        ts, fs, cl = ecl.source(TIC, s, 'cube3'); ts, fs = ts[cl], fs[cl]; m = np.abs(((ts - TT)/PT + 0.5) % 1 - 0.5)*PT > 0.75*W; ts, fs = ts[m], fs[m]
        b = np.floor(ts*48); u, idx = np.unique(b, return_inverse=True); tb = np.bincount(idx, ts)/np.bincount(idx); fb = np.bincount(idx, fs)/np.bincount(idx)
        tr = np.array([np.median(fb[np.abs(tb - a) < 0.75]) for a in tb]); rr = fb/tr - 1; k = np.abs(rr) < 6*1.4826*np.median(np.abs(rr)); allp.append(((tb[k] - TT)/PT) % 1); allr.append(rr[k])
    p = np.concatenate(allp); rr = np.concatenate(allr); sdd = 1.4826*np.median(np.abs(rr)); dp = W/PT; res = []
    for c in np.arange(0.5*dp, 1, dp/4):
        dd = np.abs((p - c + 0.5) % 1 - 0.5); w = dd < dp/2; o = (dd > 0.6*dp) & (dd < 2.5*dp)
        if w.sum() >= 4 and o.sum() >= 8: res.append((c, 1e3*(np.median(rr[o]) - np.mean(rr[w])), 1e3*sdd*math.sqrt(1/w.sum() + 1/o.sum())))
    res = np.array(res); top = res[np.argsort(-res[:, 1]/res[:, 2])[:3]]; mid = res[np.argmin(np.abs(res[:, 0] - 0.5))]
    pr(f'   5 h boxes over the fold: median error {np.median(res[:, 2]):.2f} ppt (white-noise); at phase 0.5 {mid[1]:+.2f} +- {mid[2]:.2f} ppt (no eclipse at half the period); deepest (phase, ppt): {[(round(a[0], 3), round(a[1], 2)) for a in top]}')

    def cycles(kind, phc, Wb=5/24):
        out = {}
        for s in SECT:
            ts, fs, cl = ecl.source(TIC, s, kind); ts, fs = ts[cl], fs[cl]; cad = np.median(np.diff(ts))
            for nn in range(int((ts.min() - TT)/PT) - 2, int((ts.max() - TT)/PT) + 2):
                w = ecl.window(ts, fs, TT + (nn + phc)*PT, Wb)
                if w is None: continue
                xx, yy, _ = w; i = np.abs(xx) < 0.35*Wb; o = np.abs(xx) > 0.75*Wb
                if i.sum() < 0.35*Wb/cad: continue
                nb = max(int(0.7*Wb/cad), 1); mm = o.sum()//nb
                if mm < 3: continue
                out[(s, nn)] = (round((1 - yy[i].mean())*1e3, 2), round(np.std(yy[o][:mm*nb].reshape(mm, nb).mean(1))*1e3, 2))
        return out
    for kind in ('cube3', 'cube5', 'qlp'):
        o = cycles(kind, 0.690); d = np.array([v[0] for v in o.values()]); e_ = np.array([v[1] for v in o.values()]); wm = np.sum(d/e_**2)/np.sum(1/e_**2)
        pr(f'   candidate at phase 0.690, {kind}, per cycle (sector, cycle): (ppt, error from same-length boxes nearby) {o}; weighted mean {wm:.2f} +- {1/math.sqrt(np.sum(1/e_**2)):.2f}, chi2 about it {np.sum(((d - wm)/e_)**2):.0f} for {len(d)}; plain mean {d.mean():.2f} +- {d.std()/math.sqrt(len(d)):.2f}')
    ctrl = [np.mean([v[0] for v in cycles('cube3', c).values()]) for c in np.arange(0.06, 0.95, 0.04) if abs(c - 0.69) > 0.03]
    pr(f'   the same per-cycle mean at {len(ctrl)} control phases: rms {np.std(ctrl):.2f} ppt, extremes {min(ctrl):+.2f} and {max(ctrl):+.2f}')

    # 4. conjunctions
    d = ecl.draws(q, er, C)
    pr(f'4. Gaia orbit: e {q[1]:.3f} +- {er[1]:.3f}, omega {math.degrees(q[2]):.1f} +- {math.degrees(er[2]):.1f} deg; f(m) {1.0361e-7*21.37**3*PG*(1 - q[1]**2)**1.5:.4f} Msun (K1 21.4 km/s)')
    for side in 'AB':
        c0 = ecl.conj(q, side); cd = ecl.conj(d, side); cd = c0 + ((cd - c0 + PG/2) % PG - PG/2); Tn = TT + round((c0 - TT)/PT)*PT
        pr(f'   conjunction {side}: eclipse - conjunction {(Tn - c0)/PT:+.4f} +- {np.std(cd)/PT:.4f} cycles (TESS period used to reach J2017.5), separation {ecl.sep(q, side):.2f} a')
    dph = ((ecl.conj(d, 'B') - ecl.conj(d, 'A'))/d[0]) % 1
    pr(f'   Gaia puts the other conjunction {np.median(dph):.3f} +- {np.std(dph):.3f} cycles after the eclipse; the 0.690 candidate would mean e cos w = {math.pi/2*0.19:+.2f} (first order), Gaia {q[1]*math.cos(q[2]):+.2f} +- {np.std(d[1]*np.cos(d[2])):.2f}')

    # 5. dates
    from astropy.time import Time
    n1 = int(np.ceil((Time('2027-04-01').jd - 2457000 - TT)/PT)); out = []
    for nn in range(n1, n1 + 13):
        tb = TT + nn*PT; out.append(f'{Time(tb + 2457000, format="jd", scale="tdb").utc.iso[:16]} ({tb:.3f})')
    pr(f'5. Mid-eclipse April to October 2027, barycentric UTC (BTJD), +- {math.hypot(fits["cube3"]["eP"]*(n1 + 6 - fits["cube3"]["npiv"]), fits["cube3"]["eTpiv"])*1440:.0f} min; 18 ppt on the target alone, {t14:.1f} h: ' + '; '.join(out))
    open(os.path.join(HERE, 'tic444131502-output.txt'), 'w').write('\n'.join(log) + '\n')


if __name__ == '__main__':
    main()
