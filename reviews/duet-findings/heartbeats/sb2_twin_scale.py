"""Why the high-eccentricity SB2 heartbeats come out at a tenth of the tidal model: the model's radius and inclination.
heartbeat_yield.py gives the whole Gaia source's light to star 1 (radius from parallax, G and BP-RP) and draws the
inclination at random. Gaia's SB2 orbits of the heartbeat candidates are near-twins (K1/K2 0.86-1.07), so star 1's light
is about half the source's and its radius about 1/sqrt(2) of the model's, and the two velocity amplitudes give each
star's M sin^3 i = 1.0361e-7 (1 - e^2)^1.5 P (K1 + K2)^2 K_other (Msun, km/s, d), so a mass fixes the inclination.
Here each SB2 candidate searched in TESS (heartbeat-candidates-tess.csv, heartbeat-candidates-next-tess.csv; the
known eclipsers R700/R707 and TIC 143428987 left out) gets: masses from the source's luminosity split as L ~ M^4
between two stars whose M sin^3 i are Gaia's (one equation for sin i), and, for evolved stars brighter than the
main-sequence relation, masses 0.8 times those; each star's radius from its share of the light at the source's
temperature; and the same equilibrium tide (Kumar et al. 1995 form, alpha = 1.06, both stars weighted by light) at
that inclination. Flagged when the stars would eclipse at that inclination (cos i below (R1 + R2) over the separation
at either conjunction). Printed beside TESS's peak-to-peak and the yield model's isotropic median.
Run from the repository root: python3 reviews/duet-findings/heartbeats/sb2_twin_scale.py
Needs numpy, pandas, SciPy (through heartbeat_yield.py). Writes sb2-twin-scale-output.txt."""
import importlib.util, os, sys
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
HERE = 'reviews/duet-findings/heartbeats/'
spec = importlib.util.spec_from_file_location('hy', HERE + 'heartbeat_yield.py'); hy = importlib.util.module_from_spec(spec); spec.loader.exec_module(hy)
OUT = []
def say(s=''): print(s); OUT.append(s)
obs = pd.concat([pd.read_csv(HERE + 'heartbeat-candidates-tess.csv'), pd.read_csv(HERE + 'heartbeat-candidates-next-tess.csv')])
obs = obs[(obs.sol == 'SB2') & ~obs.tic.isin([174303697, 431589019, 143428987, 212923254])].copy(); obs['tic'] = obs.tic.astype(str)
m = pd.read_csv(hy.ROWS, dtype={'tic': str, 'source_id': str, 'veb': str}); m = m[m.tic.isin(obs.tic)]
pops = {r.tic: r._asdict() for r in m.itertuples(index=False)}
stars = {r['tic']: r for r in hy.fby.stars(pops, {t: 1.0 for t in pops})}

def model(P, e, w, si, M1, M2, R1, R2, L1, L2):
    nu = hy.nu_grid(e); rr = (1 - e * e) / (1 + e * np.cos(nu))
    a = 215.032 * ((M1 + M2) * (P / 365.25) ** 2) ** (1 / 3)
    S = (L1 * hy.ALPHA * (M2 / M1) * (R1 / a) ** 3 + L2 * hy.ALPHA * (M1 / M2) * (R2 / a) ** 3) / (L1 + L2) / 1.5
    s = S * (1 - 3 * si ** 2 * np.sin(nu + w) ** 2) / rr ** 3
    rc = [a * (1 - e * e) / (1 + e * np.cos(np.radians(c) - w)) for c in (90, 270)]
    ecl = np.sqrt(1 - si ** 2) < (R1 + R2) / min(rc)
    return 1e3 * (s.max() - s.min()), ecl

rows = []
for o in obs.itertuples():
    r = stars[o.tic]; p = pops[o.tic]; K1, K2 = float(p['semi_amplitude_primary']), float(p['semi_amplitude_secondary'])
    e, P, w = min(r['e'], 0.95), r['P'], np.radians(r['omega'])
    k = 1.0361e-7 * (1 - e * e) ** 1.5 * P * (K1 + K2) ** 2; ms1, ms2 = k * K2, k * K1
    T4 = (r['teff'] / 5772.) ** 4; Ltot = r['R1'] ** 2 * T4
    s = np.linspace(0.02, 1, 4901); Ls = (ms1 / s ** 3) ** 4 + (ms2 / s ** 3) ** 4
    si_ms = s[np.argmin(np.abs(np.log(Ls / Ltot)))]
    res = {}
    for lab, fac in (('MS', 1.0), ('0.8M', 0.8)):
        M1, M2 = fac * ms1 / si_ms ** 3, fac * ms2 / si_ms ** 3; si = min(1.0, (ms1 / M1) ** (1 / 3))
        M1, M2 = ms1 / si ** 3, ms2 / si ** 3
        L1, L2 = M1 ** 4, M2 ** 4; f = Ltot / (L1 + L2); L1, L2 = L1 * f, L2 * f
        R1, R2 = np.sqrt(L1 / T4), np.sqrt(L2 / T4)
        A, ecl = model(P, e, w, si, M1, M2, R1, R2, L1, L2); res[lab] = (A, ecl, si ** 2, M1, R1)
    clean = o.false_alarm <= 0.07 and o.ptp_ppt > 0
    rows.append(dict(tic=o.tic, P=round(P, 2), e=round(e, 3), K1_K2=round(K1 / K2, 3), R_one_star=round(r['R1'], 2), Teff=round(r['teff']),
                     obs_ptp=round(o.ptp_ppt, 2), false_alarm=o.false_alarm, clean=clean, yield_median=round(o.model_amp_med_ppt, 2),
                     sin2i_MS=round(res['MS'][2], 2), M1_MS=round(res['MS'][3], 2), R1_MS=round(res['MS'][4], 2), model_MS=round(res['MS'][0], 2), ecl_MS=res['MS'][1],
                     sin2i_08=round(res['0.8M'][2], 2), M1_08=round(res['0.8M'][3], 2), R1_08=round(res['0.8M'][4], 2), model_08=round(res['0.8M'][0], 2), ecl_08=res['0.8M'][1]))
d = pd.DataFrame(rows).sort_values('yield_median', ascending=False)
say(d.to_string(index=False))
c = d[d.clean]
say(f'\nclean heartbeats ({len(c)}: ' + ', '.join(c.tic) + '):')
say(f'  observed / yield-model median: {", ".join(f"{x:.2f}" for x in c.obs_ptp / c.yield_median)} (median {np.median(c.obs_ptp / c.yield_median):.2f})')
for lab, col in (('main-sequence masses', 'model_MS'), ('0.8 of them', 'model_08')):
    ok = c[~c['ecl_MS' if col == 'model_MS' else 'ecl_08']]
    say(f'  observed / twin model, {lab}: {", ".join(f"{x:.2f}" for x in c.obs_ptp / c[col])} (median {np.median(c.obs_ptp / c[col]):.2f}); '
        f'eclipsing at that inclination: {", ".join(c.tic[c["ecl_MS" if col == "model_MS" else "ecl_08"]]) or "none"}')
nd = d[~d.clean & (d.obs_ptp <= 0.5)]
say(f'no heartbeat seen ({len(nd)}): twin model, main-sequence masses ' + ', '.join(f'{a} {b:.2f} ppt (yield {y:.2f})' for a, b, y in zip(nd.tic, nd.model_MS, nd.yield_median)))
# at the eccentricity the pulse shapes prefer (heartbeat-eccentricity-scan-output.txt: best brightening fit)
for tic, eS in (('406945944', 0.70), ('402220892', 0.75)):
    r = stars[tic]; p = pops[tic]; K1, K2 = float(p['semi_amplitude_primary']), float(p['semi_amplitude_secondary']); P, w = r['P'], np.radians(r['omega'])
    k = 1.0361e-7 * (1 - eS * eS) ** 1.5 * P * (K1 + K2) ** 2; ms1, ms2 = k * K2, k * K1; T4 = (r['teff'] / 5772.) ** 4; Ltot = r['R1'] ** 2 * T4
    sg = np.linspace(0.02, 1, 4901); si = sg[np.argmin(np.abs(np.log(((ms1 / sg ** 3) ** 4 + (ms2 / sg ** 3) ** 4) / Ltot)))]
    M1, M2 = ms1 / si ** 3, ms2 / si ** 3; L1, L2 = M1 ** 4, M2 ** 4; f = Ltot / (L1 + L2); L1, L2 = L1 * f, L2 * f
    A, ecl = model(P, eS, w, si, M1, M2, np.sqrt(L1 / T4), np.sqrt(L2 / T4), L1, L2)
    o = d[d.tic == tic].iloc[0]
    say(f'{tic} at the shape' + "'" + f's e {eS}: sin^2 i {si ** 2:.2f}, twin model {A:.2f} ppt; observed / model {o.obs_ptp / A:.2f}')
open(HERE + 'sb2-twin-scale-output.txt', 'w').write('\n'.join(OUT) + '\n')
