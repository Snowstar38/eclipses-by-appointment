"""Companion radii for the December 19 additions: the primary eclipses at Gaia's conjunction A (the companion transits the Gaia star)
of SB1 and AstroSpectroSB1 rows with a minimum companion mass below 0.8 Msun, fitted in QLP SAP flux windows (2.5 durations each side,
a line per eclipse) with the same limb-darkened model and Kepler/mass-function chain as fit_companions.py; DR4 e and w set the chord speed,
the fold review's K1, mass function and host mass come from its row.json. No TIC radius is used. Writes additions-companion-fits.csv.
Usage: python3 fit_additions_companions.py   (NumPy, SciPy; QLP from the public bucket through ../ffi-pixels/qlp_lc.py; NPROC workers)"""
import sys, os, json, csv
import numpy as np
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'ffi-pixels'))
import transit, qlp_lc as q
R = os.path.join(HERE, '..', '..')
G = 2.959122083e-4; AU_RSUN = 215.032
host = {r['tic']: r for r in csv.DictReader(open(os.path.join(R, '2026-12-19-dr4-adjudication', 'host-stars.csv'), encoding='utf-8-sig'))}
phy = {r['tic']: r for r in csv.DictReader(open(os.path.join(R, '2026-12-19-dr4-adjudication', 'orbits', 'physical.csv'), encoding='utf-8-sig'))}
orb = {r['tic']: r for r in csv.DictReader(open(os.path.join(R, '2026-12-19-dr4-adjudication', 'orbits', 'orbit-inputs.csv'), encoding='utf-8-sig'))}
def m2_from_fm(fm, m1, sini):
    m2 = 0.3
    for _ in range(60): m2 = (fm * (m1 + m2)**2)**(1/3) / sini
    return m2
def teff_ms(m):   # rough main-sequence Teff for the limb darkening only
    return float(np.interp(m, [0.6, 0.8, 1.0, 1.2, 1.4, 1.7], [3900, 4800, 5750, 6200, 6600, 7200]))
def targets():
    out = []
    for t, h in host.items():
        p = os.path.join(R, '2026-12-19-dr4-fold-review', 'stars', t, 'row.json')
        if not os.path.exists(p) or t not in phy or t not in orb: continue
        r = json.load(open(p))
        if r.get('m2min') is None or r['m2min'] >= 0.8 or r.get('M1_assumed') or r.get('sol') not in ('SB1', 'AstroSpectroSB1'): continue
        if phy[t]['conjunction'] != 'A' or abs(float(h['period_days']) / float(orb[t]['period']) - 1) > 0.01: continue
        out.append(t)
    return out
def fit_one(t):
    h = host[t]; r = json.load(open(os.path.join(R, '2026-12-19-dr4-fold-review', 'stars', t, 'row.json')))
    ph = json.load(open(os.path.join(R, '2026-12-19-dr4-fold-review', 'stars', t, 'phot.json')))
    P = float(h['period_days']); T0 = float(h['epoch_btjd']); dur = float(h['duration_h']) / 24
    e = float(orb[t]['eccentricity']); om = np.radians(float(orb[t]['arg_periastron']))
    secs = sorted({int(s) for s in h['sectors'].split('|') if s and int(s) <= 98})
    tt, ff, cc, te = [], [], [], []
    for s in secs:
        f = q.fetch(s, int(t))
        if not f: continue
        d = q.read(f, cols=('TIME', 'SAP_FLUX', 'QUALITY'))
        if 'SAP_FLUX' not in d: continue
        ok = np.isfinite(d['TIME']) & np.isfinite(d['SAP_FLUX']) & (d['QUALITY'] == 0)
        x, y = d['TIME'][ok], d['SAP_FLUX'][ok]
        if len(x) < 50: continue
        cad = np.median(np.diff(x))
        for n in np.unique(np.round((x - T0) / P)):
            tc = T0 + n * P; m = np.abs(x - tc) < 2.5 * dur
            if m.sum() < 30 or (np.abs(x[m] - tc) < 0.5 * dur).sum() < 0.6 * dur / cad: continue
            if (x[m] - tc).min() > -1.2 * dur or (x[m] - tc).max() < 1.2 * dur: continue
            tt.append(x[m] - tc); ff.append(y[m] / np.median(y[m])); cc.append(np.full(m.sum(), len(te))); te.append(cad)
    if len(te) < 2: return None
    tt = np.concatenate(tt); ff = np.concatenate(ff); ci = np.concatenate(cc); tex = np.array(te)[ci]
    u1, u2 = float(np.clip(0.38 - (teff_ms(r['M1']) - 5500) * 1.0e-4, 0.05, 0.65)), 0.22
    depth = float(h['depth_ppt']) / 1e3
    def model(p):
        dt, k, b, lw = p; m = transit.lightcurve(tt, dt, k, b, np.exp(lw), u1, u2, tex)
        res = np.empty_like(ff)
        for j in np.unique(ci):
            s_ = ci == j; A = np.vstack([m[s_], m[s_] * tt[s_]]).T
            c, *_ = np.linalg.lstsq(A, ff[s_], rcond=None); res[s_] = ff[s_] - A @ c
        return res
    best = None
    for b0 in (0.1, 0.5, 0.8):
        k0 = np.sqrt(max(depth, 1e-4)); w0 = 2 * np.sqrt(max((1 + k0)**2 - b0**2, 0.05)) / max(dur, 0.02)
        try: sol = least_squares(model, [0.0, k0, b0, np.log(w0)], bounds=([-0.05, 0.005, 0, -3], [0.05, 0.8, 1.5, 6]), x_scale=[0.005, 0.02, 0.1, 0.1])
        except Exception: continue
        if best is None or sol.cost < best.cost: best = sol
    if best is None: return None
    dt, k, b, lw = best.x; w = np.exp(lw); J = best.jac; s2 = (best.fun**2).sum() / max(len(best.fun) - 4 - 2 * len(te), 1)
    try: perr = np.sqrt(np.diag(np.linalg.inv(J.T @ J) * s2))
    except Exception: perr = np.full(4, np.nan)
    gfac = (1 + e * np.sin(om)) / np.sqrt(1 - e**2); aR = w * P / (2 * np.pi * gfac)
    rsep = aR * (1 - e**2) / (1 + e * np.sin(om)); cosi = min(b / rsep, 1); sini = np.sqrt(1 - cosi**2)
    m1 = float(r['M1']); m2 = m2_from_fm(float(r['fm']), m1, sini)
    a_rsun = (G * (m1 + m2) * P**2 / (4 * np.pi**2))**(1/3) * AU_RSUN; R1 = a_rsun / aR
    return dict(review_id=h['review_id'], tic=t, tier=h['tier'], P=P, e=e, omega_deg=np.degrees(om), K1=r['K1'], fm=r['fm'], m1=m1,
                contratio=r.get('contratio'), n_eclipses=len(te), k=k, k_err=perr[1], b=b, b_err=perr[2], aR=aR, inc_deg=np.degrees(np.arccos(cosi)),
                rms_ppt=1e3 * np.sqrt(s2), m2=m2, R1_dyn=R1, R2=k * R1, R2_over_M2=k * R1 / m2)
def safe(t):
    try: return fit_one(t)
    except Exception as ex: print(t, 'skipped', ex, file=sys.stderr); return None
if __name__ == '__main__':
    from multiprocessing import Pool
    T = targets(); print(len(T), 'targets', file=sys.stderr)
    with Pool(int(os.environ.get('NPROC', 4))) as pool: rows = [x for x in pool.imap_unordered(safe, T) if x]
    rows.sort(key=lambda x: x['review_id'])
    w = csv.DictWriter(open(os.path.join(HERE, 'additions-companion-fits.csv'), 'w', newline=''), fieldnames=list(rows[0]), lineterminator='\n'); w.writeheader()
    for x in rows: w.writerow({k: (f'{v:.6g}' if isinstance(v, float) else v) for k, v in x.items()})
    print('fitted', len(rows), file=sys.stderr)
