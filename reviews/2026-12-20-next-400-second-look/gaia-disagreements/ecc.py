"""Eccentricity check for six stars whose secondary sits near phase 0.5 while Gaia DR4 gives e = 0.1-0.4.
From the staged QLP curves only (reviews/2026-12-20-next-400/curves) on the house's clock (second-look-screen/timing/
timing.csv): each eclipse event is divided by a quadratic through the light just outside it, the events are stacked in
phase, and each of the two eclipses is fitted with a super-Gaussian dip (centre, depth, width, exponent, linear baseline) and take
  e cos w = (pi/2)(phase_sec - phase_pri - 0.5)          (first order; sign for the star eclipsed at the primary)
  e sin w = (W_sec - W_pri)/(W_sec + W_pri)              (W = full width at half depth; equal impact parameters assumed)
The width ratio also carries a shape term: a flat occultation is a few percent wider at half depth than a limb-darkened
transit of the same contacts, so e sin w from widths is good to about +-0.03 where the two eclipses differ in kind.
Errors: bootstrap over points (120). Gaia: e cos w, e sin w and their errors from 20000 correlated draws, expressed for the
conjunction (A or B) that the primary eclipse sits on.  Writes ecc.csv and ecc-output.txt beside this script.
Run from the repository root: python3 reviews/2026-12-20-next-400-second-look/gaia-disagreements/ecc.py"""
import os, re, sys, math, glob
import numpy as np, pandas as pd
from scipy.optimize import least_squares
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ecl
TICS = [242908800, 249765926, 91775881, 453043633, 418590444, 250297978]
log = []


def pr(*a):
    s = ' '.join(str(x) for x in a); s = re.sub(r'np\.(?:float64|int64)\(([^()]+)\)', r'\1', s); print(s, flush=True); log.append(s)


def curve(tic):
    for p in sorted(glob.glob(os.path.join(ecl.STAGE, 'curves', '*.npz'))):
        z = np.load(p, allow_pickle=True)
        if f'{tic}_t' in z.files: return z[f'{tic}_t'], z[f'{tic}_f'], z[f'{tic}_s']
    return None


def dip(p, x):
    c, d, s, g, a, b = p
    return a + b*(x - c) - d*np.exp(-0.5*np.abs((x - c)/s)**g)


def fitdip(ph, f, c0, half):
    x = ((ph - c0 + 0.5) % 1) - 0.5; m = np.abs(x) < half; x, y = x[m], f[m]
    if m.sum() < 30: return None
    d0 = max(np.median(y[np.abs(x) > 0.6*half]) - np.percentile(y[np.abs(x) < 0.15*half], 20), 1e-4)
    best = None
    for s0 in (half/8, half/4, half/2.5):
        for g0 in (2.0, 4.0):
            r = least_squares(lambda p: dip(p, x) - y, [0.0, d0, s0, g0, np.median(y), 0.0], loss='soft_l1', f_scale=3*np.std(np.diff(y))/1.4 + 1e-6,
                              bounds=([-half/2, 0, half/40, 1.2, 0.5, -5], [half/2, 1, half, 10, 1.5, 5]))
            if best is None or r.cost < best.cost: best = r
    c, d, s, g, a, b = best.x
    return c0 + c, d, 2*s*(2*math.log(2))**(1/g), g, x, y


def main():
    V = pd.read_csv(os.path.join(ecl.lcs.REV, '2026-12-20-next-400-second-look', 'verdicts.csv'), dtype={'tic': str}).set_index('tic')
    Hs = pd.read_csv(os.path.join(ecl.SCREEN, 'timing', 'timing.csv'), dtype={'tic': str}).set_index('tic')
    rows = []
    for tic in TICS:
        v = V.loc[str(tic)]; h = Hs.loc[str(tic)]
        P, T, dur = float(h.period_days), float(h.epoch_btjd), float(h.duration_h)/24
        t, f, s = curve(tic); ok = np.isfinite(t) & np.isfinite(f); t, f = t[ok], f[ok]/np.nanmedian(f[ok])
        half = max(1.3*dur/P, 0.02)
        # secondary phase: the house's value, else the deepest minimum of a coarse fold away from the primary
        if np.isfinite(h.secondary_phase): p2 = float(h.secondary_phase)
        else:
            ph = ((t - T)/P) % 1; nb = 400; b = (ph*nb).astype(int); med = np.array([np.median(f[b == i]) if (b == i).sum() > 3 else np.nan for i in range(nb)])
            far = np.abs(((np.arange(nb) + nb/2) % nb) - nb/2) > max(0.12*nb, 2.2*half*nb); p2 = (int(np.nanargmin(np.where(far, med, np.nan))) + 0.5)/nb
        # per-event local baseline (quadratic through the light outside +-0.75 durations) for both eclipses, then stack
        PH, F = [], []
        for phc in (0.0, p2):
            for n in range(int((t.min() - T)/P) - 1, int((t.max() - T)/P) + 2):
                tc = T + (n + phc)*P; w = ecl.window(t, f, tc, dur, span=half*P/dur, deg=2)
                if w is None or (np.abs(w[0]) < 0.4*dur).sum() < 3: continue
                PH.append((phc + w[0]/P) % 1); F.append(w[1])
        ph = np.concatenate(PH); f = np.concatenate(F)
        i1, i2, nb = 0, p2, 1
        A = fitdip(ph, f, 0.0, half); B = fitdip(ph, f, p2, half)
        if A is None or B is None: pr(f'TIC {tic}: fit failed'); continue
        rng = np.random.default_rng(3); bs = []
        for _ in range(120):
            k = rng.integers(0, len(ph), len(ph)); a = fitdip(ph[k], f[k], A[0], half); c = fitdip(ph[k], f[k], B[0], half)
            if a and c: bs.append((((c[0] - a[0]) % 1), a[2], c[2], a[1], c[1]))
        bs = np.array(bs); dphi = (B[0] - A[0]) % 1; e_dphi = np.std(bs[:, 0]); eW1, eW2 = np.std(bs[:, 1]), np.std(bs[:, 2])
        ecw = math.pi/2*(dphi - 0.5); e_ecw = math.pi/2*e_dphi
        esw = (B[2] - A[2])/(B[2] + A[2]); e_esw = np.std((bs[:, 2] - bs[:, 1])/(bs[:, 2] + bs[:, 1]))
        # Gaia
        q, er, C, sol = ecl.orbit(tic); d = ecl.draws(q, er, C)
        Tn = {}
        for side in 'AB':
            c0 = ecl.conj(q, side); tp = T + P*A[0]; n = round((c0 - tp)/P); Tn[side] = (tp + n*P - c0)/P
        side = v.conjunction if isinstance(v.conjunction, str) and v.conjunction in 'AB' else min(Tn, key=lambda k: abs(Tn[k]))
        sg = 1 if side == 'A' else -1
        g_ecw, g_esw = sg*q[1]*math.cos(q[2]), sg*q[1]*math.sin(q[2]); dg_ecw, dg_esw = np.std(d[1]*np.cos(d[2])), np.std(d[1]*np.sin(d[2]))
        e_phot = math.hypot(ecw, esw); w_phot = math.degrees(math.atan2(sg*esw, sg*ecw)) % 360
        z_c = (ecw - g_ecw)/math.hypot(e_ecw, dg_ecw); z_s = (esw - g_esw)/math.hypot(e_esw, dg_esw)
        # omega needed for Gaia's e to give the observed e cos w
        need = math.degrees(math.acos(max(-1, min(1, sg*ecw/q[1])))) if q[1] > abs(ecw) else float('nan')
        dw = min(abs((math.degrees(q[2]) - need + 180) % 360 - 180), abs((math.degrees(q[2]) + need + 180) % 360 - 180)) if np.isfinite(need) else float('nan')
        rows.append(dict(tic=tic, period=round(P, 6), primary_depth_ppt=round(A[1]*1e3, 1), secondary_depth_ppt=round(B[1]*1e3, 1), secondary_phase=round(dphi, 4), phase_err=round(e_dphi, 4),
                         W_pri_h=round(A[2]*P*24, 2), W_pri_err=round(eW1*P*24, 2), W_sec_h=round(B[2]*P*24, 2), W_sec_err=round(eW2*P*24, 2),
                         ecosw_phot=round(ecw, 4), ecosw_err=round(e_ecw, 4), esinw_phot=round(esw, 3), esinw_err=round(e_esw, 3), e_phot=round(e_phot, 3),
                         conj=side, conj_offset_cycles=round(Tn[side], 4), gaia_e=round(q[1], 3), gaia_e_err=round(er[1], 3), gaia_omega=round(math.degrees(q[2]), 1), gaia_omega_err=round(math.degrees(er[2]), 1),
                         gaia_ecosw=round(g_ecw, 3), gaia_ecosw_err=round(dg_ecw, 3), gaia_esinw=round(g_esw, 3), gaia_esinw_err=round(dg_esw, 3), z_ecosw=round(z_c, 1), z_esinw=round(z_s, 1),
                         omega_needed_for_gaia_e=f'{need:.0f} or {360 - need:.0f}' if np.isfinite(need) else '', omega_off_sigma=round(dw/math.degrees(er[2]), 1) if np.isfinite(dw) else float('nan')))
        r = rows[-1]
        pr(f"TIC {tic}: P {P:.6f}; primary {r['primary_depth_ppt']} ppt, W {r['W_pri_h']} +- {r['W_pri_err']} h; secondary {r['secondary_depth_ppt']} ppt at phase {dphi:.4f} +- {e_dphi:.4f}, W {r['W_sec_h']} +- {r['W_sec_err']} h")
        pr(f"   photometric e cos w {ecw:+.4f} +- {e_ecw:.4f}, e sin w {esw:+.3f} +- {e_esw:.3f} -> e >= {abs(ecw):.3f}, e ~ {e_phot:.3f}; primary on conjunction {side} ({Tn[side]:+.4f} cycles)")
        pr(f"   Gaia e {q[1]:.3f} +- {er[1]:.3f}, omega {math.degrees(q[2]):.0f} +- {math.degrees(er[2]):.0f}: e cos w {g_ecw:+.3f} +- {dg_ecw:.3f} ({z_c:+.1f} sigma from the eclipses), e sin w {g_esw:+.3f} +- {dg_esw:.3f} ({z_s:+.1f} sigma); "
           f"Gaia's e needs omega = {r['omega_needed_for_gaia_e']} deg, {r['omega_off_sigma']} sigma from Gaia's omega")
    pd.DataFrame(rows).to_csv(os.path.join(HERE, 'ecc.csv'), index=False)
    open(os.path.join(HERE, 'ecc-output.txt'), 'w').write('\n'.join(log) + '\n')


if __name__ == '__main__':
    main()
