"""R3091 (TIC 287148486, 8.17 d): its eclipse-time swing with TESS's 2026 cube sectors added, against Gaia DR4's outer
orbit (house census dr4-outer-ltte.csv: P 2,057 d, e 0.33, photocentre light travel 2.8 min half-amplitude) and against
free light-travel orbits.
Input: timing/r3091-cube-vs-lc.csv (timing/cube_vs_lc_sectors.py R3091 1,13,27,67,94,95,102,103): per-sector primary
O-C from the light curves (TESS-SPOC to sector 67, QLP 94-95) and from the cube (sectors 1, 27, 67, 94, 95, 102, 103), all
against one ephemeris. The cube-minus-light-curve offset is steady across five sectors and both products, so the 2026
cube sectors are put on the light curves' scale with that offset (its error added). Two sets are fitted:
  lc+cube : light-curve means, plus sectors 102-103 from the cube moved by the offset;
  cube    : cube means only (no offset needed; sector 13 has no cube primary).
Models: a line; a line + DR4's light-travel curve at k = 1 and at k free (k scales the photocentre orbit: k > 1 a pair
moving further than the light centre, k < 0 a luminous third star); a line + DR4's curve with its periastron time free;
a line + circular light travel on a grid of outer periods 600-6,000 d; and that circular term together with DR4's curve
(k = 1 held, and k free), for a fourth body beside DR4's: does DR4's orbit belong to the eclipsing pair? Errors get a 0.5-min floor.
Run from the repository root:  python3 reviews/duet-findings/triples/r3091_ltt.py > reviews/duet-findings/triples/r3091-ltt-output.txt"""
import os, sys, math
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from dr4_outer_ltt import delay, wls
D = pd.read_csv(os.path.join(HERE, '..', 'timing', 'r3091-cube-vs-lc.csv'))
cen = pd.read_csv(os.path.join(HERE, 'dr4-outer-ltte.csv')).set_index('row_id').loc['R3091'].to_dict()
P = cen['P_ecl']
pri = D[D.kind == 'pri'].sort_values('sector')
ov = pri[pri['diff'].notna()]
w = 1/ov.diff_err**2; OFF = float(np.sum(w*ov['diff'])/w.sum()); OFFE = float(1/np.sqrt(w.sum()))
c2 = float(np.sum(w*(ov['diff'] - OFF)**2)); sc = math.sqrt(max(1, c2/(len(ov) - 1))); OFFE *= sc
print(f'R3091: cube - light curve offset (primaries, {len(ov)} sectors) {OFF:+.2f} +- {OFFE:.2f} min (chi2 {c2:.1f} for {len(ov) - 1})')

sets = {}
lc = pri[pri.lc_oc.notna()]
cubeonly = pri[pri.lc_oc.isna() & pri.cube_oc.notna()]
t = np.r_[lc.lc_btjd.values, cubeonly.btjd.values]
y = np.r_[lc.lc_oc.values, cubeonly.cube_oc.values - OFF]
e = np.r_[lc.lc_err.values, np.hypot(cubeonly.cube_err.values, OFFE)]
sets['lc+cube'] = (t, y, np.hypot(e, 0.5), np.r_[lc.sector.values, cubeonly.sector.values])
cb = pri[pri.cube_oc.notna()]
sets['cube'] = (cb.btjd.values, cb.cube_oc.values, np.hypot(cb.cube_err.values, 0.5), cb.sector.values)


def circ(t, P3, ph):
    return np.sin(2*np.pi*(t - ph*P3)/P3)


for name, (t, y, s, secs) in sets.items():
    yr = 2014.0 + (t + 2457000 - 2456658.5)/365.25
    print(f'\n{name}: {len(t)} sectors ' + ', '.join(f's{int(q)} {a:.2f} {b:+.1f}+-{c:.1f}' for q, a, b, c in zip(secs, yr, y, s)))
    n = np.round((t - t[0])/P); X0 = np.column_stack([np.ones_like(t), n])
    _, cl, _ = wls(X0, y, s)
    L = delay(t, cen)
    _, c1, _ = wls(X0, y - L, s)
    c, ck, se = wls(np.column_stack([X0, L]), y, s)
    print(f'  line chi2 {cl:.1f} ({len(t) - 2} dof); DR4 k = 1 {c1:.1f}; k free {ck:.1f} at k {c[-1]:+.2f} +- {se[-1]:.2f}')
    best = (np.inf, 0, 0)
    for f in np.arange(0, 1, 0.005):
        Lf = delay(t, dict(cen, t_peri_btjd=cen['t_peri_btjd'] + f*cen['P_out']))
        cc, chi, ss = wls(np.column_stack([X0, Lf]), y, s)
        if chi < best[0]: best = (chi, f, cc[-1])
    print(f'  DR4 shape and period, periastron time free: best chi2 {best[0]:.1f} ({len(t) - 4} dof) at a shift of '
          f'{best[1]*cen["P_out"]:.0f} d (of {cen["P_out"]:.0f}) with k {best[2]:+.2f}')
    grid = np.r_[np.arange(600, 2000, 25), np.arange(2000, 6001, 100)]
    prof = []
    for P3 in grid:
        bb = (np.inf, 0)
        for ph in np.arange(0, 1, 0.01):
            cc, chi, _ = wls(np.column_stack([X0, np.sin(2*np.pi*(t/P3 - ph)), ]), y, s)
            if chi < bb[0]: bb = (chi, abs(cc[-1]))
        prof.append((P3, bb[0], bb[1]))
    prof = np.array(prof); i = int(np.argmin(prof[:, 1])); cm = prof[i, 1]
    ok = prof[prof[:, 1] < cm + 4]
    print(f'  circular light travel (line + sinusoid, {len(t) - 4} dof): best P3 {prof[i, 0]:.0f} d chi2 {cm:.1f}, half-amplitude '
          f'{prof[i, 2]:.1f} min; within chi2 +4: {ok[:, 0].min():.0f}-{ok[:, 0].max():.0f} d (half-amplitude {ok[:, 2].min():.1f}-{ok[:, 2].max():.1f} min); '
          f'at DR4\'s {cen["P_out"]:.0f} d: chi2 {np.interp(cen["P_out"], prof[:, 0], prof[:, 1]):.1f}')
    for lab, kfix in (('k = 1 held', 1.0), ('k free', None)):
        bb = (np.inf, 0, 0, 0)
        for P3 in grid:
            for ph in np.arange(0, 1, 0.01):
                sn = np.sin(2*np.pi*(t/P3 - ph))
                if kfix is None:
                    cc, chi, _ = wls(np.column_stack([X0, sn, L]), y, s); kk = cc[-1]
                else:
                    cc, chi, _ = wls(np.column_stack([X0, sn]), y - kfix*L, s); kk = kfix
                if chi < bb[0]: bb = (chi, P3, kk, ph)
        print(f'  circular term plus DR4 curve, {lab}: best chi2 {bb[0]:.1f} at P3 {bb[1]:.0f} d, k {bb[2]:+.2f} '
              f'(without DR4 curve {cm:.1f})')
    seg = [(a, b) for a, b in ((600, 1500), (1500, 2500), (2500, 4000), (4000, 6000))]
    print('  by outer-period range, best chi2: ' + '; '.join(f'{a}-{b} d {prof[(prof[:, 0] >= a) & (prof[:, 0] <= b), 1].min():.1f}' for a, b in seg))
    # what the half-amplitude means for the pair's orbit about the triple's centre
    A = prof[i, 2]; a12 = A/8.3167
    print(f'  {A:.1f} min is {a12:.2f} au x sin i of the pair about the centre of mass (DR4 photocentre {cen["a0_mas"]/cen["plx"]:.2f} au)')
