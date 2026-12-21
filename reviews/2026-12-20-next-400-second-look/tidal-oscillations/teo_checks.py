"""Two closer looks.
(a) TIC 455246424: amplitude spectrum 1.6-2.8 c/d of each sector with the eclipses masked, the polynomials and orbital
    harmonics 1-9 removed (harmonics 10-20 left in): which peaks are there, and is one at 12 f_orb?
(b) Every star: phase of harmonic N in the two halves of each sector that has two orbits (a frequency off the harmonic
    by df turns the phase by 360 df dt between the halves).
Run from the repository root after teo_fit.py:
  python3 reviews/2026-12-20-next-400-second-look/tidal-oscillations/teo_checks.py  -> checks-output.txt, halves.csv"""
import os, sys, math
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import teo_data as D, teo_fit as F
res = pd.read_csv(os.path.join(HERE, 'results.csv')).set_index('tic'); pro = pd.read_csv(os.path.join(HERE, 'products.csv'))
out = []; rows = []


def used(tic):
    cur = D.curves(tic); lc = {}
    for r in pro[(pro.tic == tic) & pro.used].itertuples():
        t, f, meta = cur[(r.sector, r.product)]
        if r.product == 'spoc': t, f = D.binned(t, f, 600/86400.)
        lc[r.sector] = F.clean(t, f, tic)
    return lc


tic = 455246424; P = F.ECL[tic]['P']; lc = used(tic)
out.append(f'(a) TIC {tic}: peaks of the amplitude spectrum 1.6-2.8 c/d (orbital harmonics 1-9 and polynomials removed); 12/P = {12/P:.5f}, 11/P = {11/P:.5f}, 13/P = {13/P:.5f} c/d')
for s, (t, f) in sorted(lc.items()):
    M = np.hstack([F.polycols(t), F.harmcols(t, P, t.mean(), np.arange(1, 10))]); c, r = F.lsq(M, f)
    fs = np.arange(1.6, 2.8, 0.002); A = np.abs(np.exp(-2j*np.pi*np.outer(fs, t - t.mean())) @ r)*2/len(t)*1e3
    pk = [j for j in range(1, len(fs) - 1) if A[j] > A[j - 1] and A[j] >= A[j + 1]]; pk = sorted(pk, key=lambda j: -A[j])[:7]
    out.append(f'   s{s} ({len(t)} points, resolution {1/(t[-1] - t[0]):.3f} c/d, median level {np.median(A):.2f} ppt): ' + '; '.join(f'{fs[j]:.3f} c/d = {fs[j]*P:.2f} f_orb, {A[j]:.2f} ppt' for j in pk))
out.append('(b) phase of harmonic N in the first and second half of each sector (deg; expected change for a frequency exactly N/P: 0)')
for tic in D.STARS:
    N = D.NCLAIM[tic]; P = float(res.loc[tic, 'P_adopted']); T0 = float(res.loc[tic, 'T0_btjd']); lc = used(tic); K = max(N + 8, 20); ks = np.arange(1, K + 1); d = []
    for s, (t, f) in sorted(lc.items()):
        pc = F.pieces(t, 0.8)
        if len(pc) < 2: continue
        h = [np.concatenate(pc[:len(pc)//2]), np.concatenate(pc[len(pc)//2:])]; ph = []; ok = True
        for g in h:
            tt, ff = t[g], f[g]
            if len(tt) < 150 or tt[-1] - tt[0] < 1.5*P: ok = False; break
            kk = ks[ks/P < 0.4/np.median(np.diff(tt))]; kk = kk[:max(int(np.where(kk == N)[0][0]) + 3, 8)] if N in kk else kk
            M = np.hstack([F.polycols(tt), F.harmcols(tt, P, T0, kk)]); npol = M.shape[1] - 2*len(kk); c, r = F.lsq(M, ff); i = int(np.where(kk == N)[0][0])
            a, b = c[npol + i], c[npol + len(kk) + i]; sA = F.noise_amp(tt, r, N/P)
            ph.append((math.degrees(math.atan2(b, a)), math.degrees(sA/math.hypot(a, b)), tt.mean()))
        if not ok: continue
        dd = (ph[1][0] - ph[0][0] + 180) % 360 - 180; ee = math.hypot(ph[0][1], ph[1][1]); dt = ph[1][2] - ph[0][2]
        rows.append(dict(tic=tic, sector=s, dphase_deg=dd, err_deg=ee, dt_d=dt, df_cd=-dd/360/dt, df_err_cd=ee/360/dt)); d.append((dd, ee))
    if d:
        d = np.array(d); w = 1/d[:, 1]**2; m = np.sum(w*d[:, 0])/w.sum()
        out.append(f"   TIC {tic}: " + ', '.join(f"s{r['sector']} {r['dphase_deg']:+.1f} +- {r['err_deg']:.1f}" for r in rows if r['tic'] == tic) + f"; weighted mean {m:+.1f} +- {1/math.sqrt(w.sum()):.1f}, chi2 about zero {np.sum(w*d[:, 0]**2):.1f}/{len(d)}")
pd.DataFrame(rows).to_csv(os.path.join(HERE, 'halves.csv'), index=False, float_format='%.5g')
open(os.path.join(HERE, 'checks-output.txt'), 'w').write('\n'.join(out) + '\n'); print('\n'.join(out))
