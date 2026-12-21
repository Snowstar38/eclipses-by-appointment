"""TIC 143047115: Gaia DR4 G epoch photometry (94 visits, 2014.6-2020.0) on the TESS eclipse line.
(1) The ellipsoidal wave: constant + harmonics 1, 2, 3 of the orbital phase (the eccentric orbit puts power at 1 and 3).
    Its second-harmonic semi-amplitude sets r1 (geometry.py); its minimum should fall 2 e sin(f_B) / 2 pi = +0.0129 cycles
    after conjunction B for Gaia's e and omega (the wave follows mean longitude, the eclipse true longitude), so its
    measured phase ties the TESS line to 2014-2020 without any eclipse.
(2) Visits within +-12 h of the conjunction-B eclipses and of conjunction A, with their residual from the wave: the
    scatter about the wave is 1 ppt, so a visit inside an eclipse of several ppt would show. None is inside +-4.8 h, but
    the nearest ones bound the eclipse's half-width in 2015-2019.
Run from the repository root: python3 reviews/2026-12-20-next-400-second-look/third-bodies/tic143047115/gaia_visits.py
Writes gaia-visits-near-eclipse.csv and gaia-wave.json."""
import os, csv, json
import numpy as np
from astropy.time import Time
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, '..', '..', '..')
T0, P, eT0, eP = 3021.48738, 13.8773732, 0.0039, 0.000082          # TESS line (geometry.json 'ephemeris')
E0, OM = 0.10275, np.radians(246.84)


def mean_anom(f, e=E0):
    Ea = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(f / 2), np.sqrt(1 + e) * np.cos(f / 2)); return Ea - e * np.sin(Ea)


PH_A = ((mean_anom(np.pi / 2 - OM) - mean_anom(3 * np.pi / 2 - OM)) / (2 * np.pi)) % 1        # phase of conjunction A after B
LAG = (3 * np.pi / 2 - OM - mean_anom(3 * np.pi / 2 - OM)) / (2 * np.pi)                    # wave minimum after eclipse B, cycles

if __name__ == '__main__':
    v = [r for r in csv.DictReader(open(os.path.join(R, '2026-12-20-next-400', 'trial', 'visits.csv'), encoding='utf-8-sig')) if r['tic'] == '143047115']
    t = np.array([float(r['g_obs_time']) for r in v]); mag = np.array([float(r['g_mag']) for r in v]); n = np.array([float(r['g_n_obs'] or 0) for r in v])
    ok = np.isfinite(t + mag) & (n >= 5); t, mag = t[ok], mag[ok]
    bt = Time(t + 2455197.5, format='jd', scale='tcb').tdb.jd - 2457000
    y = (10 ** (-0.4 * (mag - np.median(mag))) - 1) * 1e3                      # flux, ppt about the median
    ph = (bt - T0) / P; cyc = np.round(ph); x = (bt - T0 - cyc * P) * 24; xa = ((ph - PH_A + 0.5) % 1 - 0.5) * P * 24
    far = (np.abs(x) > 6) & (np.abs(xa) > 6)

    def design(p): return np.array([np.ones(len(p))] + [fn(2 * np.pi * k * p) for k in (2, 1, 3) for fn in (np.cos, np.sin)]).T
    A = design(ph); co, *_ = np.linalg.lstsq(A[far], y[far], rcond=None); res = y - A @ co
    s2 = np.sum(res[far] ** 2) / (far.sum() - 7); cov = np.linalg.inv(A[far].T @ A[far]) * s2
    amp = np.hypot(co[1], co[2]); eamp = np.sqrt((cov[1, 1] + cov[2, 2]) / 2); lag = np.arctan2(-co[2], -co[1]) / (4 * np.pi); elag = eamp / amp / (4 * np.pi)
    # error of the expected lag from Gaia's e and omega errors (0.0272, 11.7 deg)
    dl = np.hypot((3 * np.pi / 2 - OM - mean_anom(3 * np.pi / 2 - OM, E0 + 0.0272)) / (2 * np.pi) - LAG,
                  (3 * np.pi / 2 - OM - np.radians(11.7) - mean_anom(3 * np.pi / 2 - OM - np.radians(11.7))) / (2 * np.pi) - LAG)
    mid = float(np.mean(bt)); shift_gaiaP = (2285.987 - mid) / P * (P - 13.873956) / P
    W = dict(visits=int(len(bt)), btjd_first=round(float(bt.min()), 1), btjd_last=round(float(bt.max()), 1), btjd_mean=round(mid, 1), scatter_about_wave_ppt=round(float(np.sqrt(s2)), 2),
             wave_semi_amplitude_ppt=round(float(amp), 2), wave_err=round(float(eamp), 2), harmonic1_ppt=round(float(np.hypot(co[3], co[4])), 2), harmonic3_ppt=round(float(np.hypot(co[5], co[6])), 2),
             minimum_after_eclipse_cycles=round(float(lag), 4), minimum_err=round(float(elag), 4), expected_lag_cycles=round(float(LAG), 4), expected_lag_err_from_e_omega=round(float(dl), 4),
             line_offset_at_gaia_epoch_h=round(float((lag - LAG) * P * 24), 1), line_offset_err_h=round(float(np.hypot(elag, dl) * P * 24), 1),
             extra_lag_if_gaia_period_held_to_sector36_cycles=round(float(shift_gaiaP), 4), phase_of_conjunction_A=round(float(PH_A), 4))
    print(json.dumps(W, indent=1)); json.dump(W, open(os.path.join(HERE, 'gaia-wave.json'), 'w'), indent=1)
    rows = []
    for i in np.argsort(bt):
        for nm, xx in (('B', x[i]), ('A', xa[i])):
            if abs(xx) < 12:
                rows.append(dict(conjunction=nm, btjd=round(bt[i], 4), year=round(2000 + (bt[i] + 2457000 - 2451545) / 365.25, 2), cycle=int(cyc[i]), hours_from_mid=round(xx, 2),
                                 line_err_h=round(np.hypot(eT0, cyc[i] * eP) * 24, 2), flux_ppt=round(y[i], 2), residual_from_wave_ppt=round(res[i], 2)))
    for r in rows: print(r)
    with open(os.path.join(HERE, 'gaia-visits-near-eclipse.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
