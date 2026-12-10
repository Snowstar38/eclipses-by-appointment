"""What closer body could tilt R1602's eclipsing pair (and R1066's), and what it would show in timing and radial velocity.

For a fourth body on a circular orbit of period P4 about the pair (pair mass M12 = 2.0 Msun), the secular (quadrupole)
node rate is W = (3 pi/2)(m4/Mt)(M12/Mt) P1/P4^2 (1-e4^2)^-1.5 cos(imut); the pair's inclination moves at
W sin(imut) cos(phi), at most W/2, and d ln T14/dt = (P1/(pi T14)) x/sqrt(1-x^2) d i1/dt with x = b/(1+k)
(precession_budget.py's model). This gives the least m4 that drives the measured drift, at each P4, for x = 0.5 and 0.9.
That body's light-travel semi-amplitude (sin i4 = 1), the order of its physical delay ((1/2 pi)(m4/Mt) P1^2/P4), and the
pair's radial-velocity semi-amplitude about the four-body centre are set against:
  - hierarchical stability (Mardling & Aarseth 2001, prograde, e4 = 0) inside the pair and inside DR4's tertiary orbit;
  - a sinusoid search of R1602's eclipse times (one time per eclipse, SPOC > TESS-SPOC > QLP; QLP sectors 14-15 and
    100 on left out for their clock, as in r1602_times.py) after a line and light travel on DR4's orbit: at each trial
    period the amplitude and its 95% upper limit (|A| + 1.96 sigma, sigma scaled by sqrt(reduced chi2) where above 1).
  The strongest peak gets a false-alarm rate from the residuals shuffled among the eclipses.
Writes fourth-body-events.csv (the eclipse times) and prints the tables.
Run from this folder: python3 fourth_body.py > fourth-body-output.txt"""
import sys, os, csv, math
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
for p in ('', '../ffi-pixels', '../novelty', '../timing'): sys.path.insert(0, os.path.join(H, p))
import precession_budget as PB, precession_cube as PC, ruwe_all_sectors as RA
from scipy.optimize import least_squares

M12 = 2.0
AU_MIN = 1.496e8 / 299792.458 / 60          # light minutes per au
EV = os.path.join(H, 'fourth-body-events.csv')


def events(k):
    """One time per eclipse of row k, fitted as in r1602_times.py."""
    J = {j[0]: j for j in PC.targets()}
    _, tic, _, P, T0, T14, f, _, _ = J[k]
    out = {}
    rank = {'spoc': 0, 'tess-spoc': 1, 'qlp': 2}
    for key in RA.keys(tic):
        pr, s = RA.product(key), RA.sector(key)
        if pr == 'qlp' and (s in (14, 15) or s >= 100): continue
        r = RA.load(key, raw=(pr == 'qlp'))
        if r is None: continue
        t, fl = r[0], r[1]
        c = 120 / 86400 if pr == 'spoc' else PC.cad(s)
        ev = PB.events(dict(TIME=t, SAP_FLUX=fl, QUALITY=np.zeros(len(t))), P, T0, T14, s)
        if ev is None: continue
        fr = PB.fitsec(ev, T14, 0.025, f, c)
        if fr is None: continue
        tcs, dep, TT = fr[0]
        for n in range(math.ceil((t.min() - T0) / P - 0.1), math.floor((t.max() - T0) / P + 0.1) + 1):
            tc = T0 + n * P; w = np.abs(t - tc) < 1.6 * T14; o = w & (np.abs(t - tc) > 0.65 * T14)
            if w.sum() < 8 or o.sum() < 4 or (np.abs(t - tc) < 0.4 * T14).sum() < 3: continue
            cc = np.polyfit(t[o] - tc, fl[o], 1); y = fl[w] / np.polyval(cc, t[w] - tc); x = t[w] - tc
            e = np.std(fl[o] / np.polyval(cc, t[o] - tc)) + 1e-6
            rr = least_squares(lambda p: (y - PB.trap(x, p[0], dep, TT, f, c)) / e, [tcs], bounds=([-0.05], [0.05]))
            ch = (rr.fun ** 2).sum() / max(len(y) - 1, 1)
            err = math.sqrt(1 / (rr.jac.T @ rr.jac)[0, 0] * max(1, ch))
            if n not in out or rank[pr] < rank[out[n][0]]: out[n] = (pr, s, n, tc + rr.x[0], err)
    return sorted(out.values(), key=lambda z: z[3])


def kep(M, e):
    E = M.copy()
    for _ in range(50): E = E - (E - e * np.sin(E) - M) / (1 - e * np.cos(E))
    return E


def ltt_shape(t, P3, e3, tp, om):
    E = kep(np.mod(2 * np.pi * (t - tp) / P3, 2 * np.pi), e3)
    nu = 2 * np.arctan2(np.sqrt(1 + e3) * np.sin(E / 2), np.sqrt(1 - e3) * np.cos(E / 2))
    return (1 - e3 ** 2) / (1 + e3 * np.cos(nu)) * np.sin(nu + om)


def wls(A, y, w):
    C = np.linalg.inv(A.T @ (A * w[:, None])); b = C @ (A.T @ (w * y))
    return b, C, float(((y - A @ b) ** 2 * w).sum())


def timing_limits(ev, P3, e3):
    t = np.array([z[3] for z in ev]); n = np.array([z[2] for z in ev], float); e = np.array([z[4] for z in ev]); w = 1 / e ** 2
    base = [np.ones_like(n), n]
    b, C, c0 = wls(np.vstack(base).T, t, w)
    best = None
    for tp in np.linspace(0, P3, 120, endpoint=False):
        for om in np.radians(np.arange(0, 360, 5)):
            g = ltt_shape(t, P3, e3, tp, om)
            bb, CC, c2 = wls(np.vstack(base + [g]).T, t, w)
            if best is None or c2 < best[0]: best = (c2, tp, om, bb[2] * 1440, math.sqrt(CC[2, 2]) * 1440, g)
    c2, tp, om, amp, eamp, g = best
    dof = len(t) - 5
    print(f'Eclipse times: {len(t)} eclipses ({sum(z[0]=="spoc" for z in ev)} SPOC, {sum(z[0]=="tess-spoc" for z in ev)} TESS-SPOC, '
          f'{sum(z[0]=="qlp" for z in ev)} QLP), {t.min():.0f}-{t.max():.0f} BTJD; median error {np.median(e)*1440:.2f} min')
    print(f'  chi2 about a line {c0:.1f}; with light travel on DR4 P3 {P3:.0f} d, e3 {e3:.2f}: chi2 {c2:.1f} (dof {dof}), '
          f'semi-amplitude {abs(amp):.2f} +- {eamp:.2f} min, tp {tp:.0f}, omega {math.degrees(om) % 360:.0f} (sign with the amplitude)')
    s = max(1.0, math.sqrt(c2 / dof))
    rows = []
    span = t.max() - t.min()
    for P4 in np.exp(np.linspace(math.log(3.0), math.log(span / 2), 4000)):
        ph = 2 * np.pi * t / P4
        bb, CC, c4 = wls(np.vstack(base + [g, np.sin(ph), np.cos(ph)]).T, t, w)
        a = math.hypot(bb[3], bb[4]) * 1440; sa = math.sqrt((CC[3, 3] + CC[4, 4]) / 2) * 1440 * s
        rows.append((P4, a, sa, a + 1.96 * sa, c2 - c4))
    rows = np.array(rows)
    k = rows[:, 4].argmax()
    print(f'  strongest sinusoid: P {rows[k,0]:.3f} d, amplitude {rows[k,1]:.2f} min, chi2 drop {rows[k,4]:.1f} '
          f'(two parameters; {len(rows)} trial periods)')
    # false-alarm rate of the strongest peak. Residuals about the DR4 fit carry sector-level offsets, so two nulls:
    # (a) residuals shuffled among the eclipses; (b) each sector's block of residuals kept whole and its sign flipped
    # at random, which keeps the offsets' size and the within-sector structure. 200 draws each, every 4th trial period.
    A0 = np.vstack(base + [g]).T; b0, _, _ = wls(A0, t, w); r0 = t - A0 @ b0
    sec = np.array([z[1] * 10 + (z[0] == 'qlp') for z in ev]); us = np.unique(sec)
    rng = np.random.default_rng(2); Ps = rows[::4, 0]
    def peak(y):
        _, _, cy = wls(A0, y, w)
        return max(cy - wls(np.vstack(base + [g, np.sin(2 * np.pi * t / P4), np.cos(2 * np.pi * t / P4)]).T, y, w)[2] for P4 in Ps)
    for name, draw in (('shuffled among eclipses', lambda: rng.permutation(r0 / e) * e),
                       ('sector blocks sign-flipped', lambda: r0 * np.array([1, -1])[rng.integers(0, 2, len(us))][np.searchsorted(us, sec)])):
        pk = np.array([peak(A0 @ b0 + draw()) for _ in range(200)])
        print(f'  null ({name}): strongest chi2 drop median {np.median(pk):.1f}, 95th percentile {np.percentile(pk, 95):.1f}; '
              f'reaches {rows[k, 4]:.1f} in {(pk >= rows[k, 4]).sum()} of 200')
    for lo, hi in ((3, 10), (10, 30), (30, 81), (81, 300), (300, span / 2)):
        m = (rows[:, 0] >= lo) & (rows[:, 0] < hi)
        if m.any():
            print(f'  P {lo:5.0f}-{hi:5.0f} d: 95% limit median {np.median(rows[m,3]):.2f} min, worst {rows[m,3].max():.2f} min, '
                  f'largest chi2 drop {rows[m,4].max():.1f}')
    return rows


def need(P1, T14, drift, P4, x, e4=0.0):
    """Least m4 (Msun) whose node rate tilts the pair fast enough for the drift (fraction per year), best geometry."""
    geo = (P1 / (math.pi * T14)) * x / math.sqrt(1 - x * x)
    di = abs(drift) / geo                                  # rad / yr
    W = 2 * di                                             # cos(imut) sin(imut) cos(phi) <= 1/2
    k = 1.5 * math.pi * P1 / P4 ** 2 * (1 - e4 ** 2) ** -1.5 * 365.25
    m = 0.0
    for _ in range(200): m = W * (M12 + m) ** 2 / (k * M12)   # W = k (m4/Mt)(M12/Mt)
    return m


def mardling(qout, e=0.0):
    return 2.8 * (1 + qout) ** 0.4 * (1 + e) ** 0.4 * (1 - e) ** -1.2


def table(k, P1, T14, drift, edrift, P3, e3, m3, lim=None):
    print(f'\n{k}: P1 {P1:.4f} d, T14 {T14*24:.2f} h, drift {drift*100:+.2f} +- {edrift*100:.2f} %/yr; DR4 tertiary P3 {P3:.0f} d, e3 {e3:.2f}, m3 ~{m3} Msun')
    pin = P1 * mardling(0.02) ** 1.5
    a3 = ((M12 + m3) * (P3 / 365.25) ** 2) ** (1 / 3)
    a4max = a3 / mardling(m3 / M12, e3)
    p4max = 365.25 * math.sqrt(a4max ** 3 / M12)
    print(f'  stable window for a fourth body (circular, prograde): P4 {pin:.1f}-{p4max:.0f} d')
    print('   P4 d   m4(x=0.5)       m4(x=0.9)       LTT min   phys min   K_pair km/s   timing 95% min')
    for P4 in (5, 10, 15, 20, 30, 45, 60, 80, 120, 200):
        mm = [need(P1, T14, drift, P4, x) for x in (0.5, 0.9)]
        m = mm[0]; Mt = M12 + m
        a4 = (Mt * (P4 / 365.25) ** 2) ** (1 / 3)
        abin = a4 * m / Mt
        ltt = abin * AU_MIN
        phys = P1 ** 2 / P4 * m / Mt / (2 * math.pi) * 1440
        K = 2 * math.pi * abin * 1.496e8 / (P4 * 86400)
        tl = ''
        if lim is not None:
            j = np.argmin(abs(lim[:, 0] - P4)); jj = np.argmin(abs(lim[:, 0] - P4 / 2))
            tl = f'{lim[j,3]:.2f} (P4), {lim[jj,3]:.2f} (P4/2)'
        mj = lambda v: f'{v:.4f} ({v*1047.6:5.1f} MJ)'
        flag = '' if pin <= P4 <= p4max else '  unstable'
        print(f'  {P4:5d}   {mj(mm[0])}   {mj(mm[1])}   {ltt:7.3f}   {phys:7.3f}   {K:9.2f}     {tl}{flag}')


def main():
    if os.path.exists(EV) and '--refit' not in sys.argv:
        ev = [(r['product'], int(r['sector']), int(r['cycle']), float(r['tmid_btjd']), float(r['err_d'])) for r in csv.DictReader(open(EV))]
    else:
        ev = events('R1602')
        with open(EV, 'w', newline='') as fh:
            wr = csv.writer(fh); wr.writerow(['row_id', 'product', 'sector', 'cycle', 'tmid_btjd', 'err_d'])
            for z in ev: wr.writerow(['R1602', z[0], z[1], z[2], f'{z[3]:.6f}', f'{z[4]:.6f}'])
    S = {x['row_id']: x for x in csv.DictReader(open(os.path.join(H, 'precession-budget.csv')))}
    print('Pair mass M12 = 2.0 Msun throughout; m4 is the least mass for the measured drift at the best geometry '
          '(imut 45 deg, node phase 0); smaller or larger mutual inclinations need more. LTT and K for the x = 0.5 mass, sin i4 = 1.\n')
    lim = timing_limits(ev, float(S['R1602']['P3']), float(S['R1602']['e3']))
    for k, m3, L in (('R1602', 0.15, lim), ('R1066', 0.3, None)):
        x = S[k]
        table(k, float(x['P1']), float(x['T14_h']) / 24, float(x['drift_pct_yr']) / 100, float(x['drift_pct_err']) / 100,
              float(x['P3']), float(x['e3']), m3, L)


if __name__ == '__main__':
    main()
