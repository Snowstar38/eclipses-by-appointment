"""How a trapezoid's T14, measured the way precession_budget.run measures it, responds to a change of impact parameter,
against the contact-to-contact chord that the duration models use.

For each radius ratio k (occulter over occulted), scaled impact x = b/(1+k) and cadence, a noise-free limb-darkened
eclipse (quadratic 0.4, 0.25; exposure-averaged) is cut into the budget's window (|dt| < 1.6 T14, line baseline from
|dt| > 0.65 T14, T14 the chord at x), the ingress fraction is picked from the 0.05-0.50 grid as run() does, and with it held
the trapezoid T14 is measured at x - dx and x + dx. Outputs per (k, x, cadence):
  ratio = T_trap / T_chord
  g     = d ln T_trap / dx  over  d ln T_chord / dx
  R     = d ln T_trap/dt over the budget's geometric factor (P1/(pi T_trap)) x/sqrt(1-x^2) di/dt  =  g * ratio
R is the factor by which the budget's predicted drift should be multiplied for a measured trapezoid.

  python trapezoid_response.py           grid -> trapezoid-response.csv, trapezoid-response-output.txt
"""
import os, sys, csv, math
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import precession_budget as PB

U = (0.4, 0.25)
RG = (np.arange(600) + 0.5) / 600
IR = 1 - U[0] * (1 - np.sqrt(1 - RG ** 2)) - U[1] * (1 - np.sqrt(1 - RG ** 2)) ** 2
WR = IR * RG; WR /= WR.sum()


def blocked(p, z):
    """fraction of a limb-darkened unit disc's light hidden by a disc of radius p at separation z"""
    z = np.atleast_1d(np.asarray(z, float)); out = np.zeros(len(z)); m = z < 1 + p
    if m.any():
        zz = np.maximum(z[m], 1e-9)[:, None]; c = (RG[None, :] ** 2 + zz ** 2 - p ** 2) / (2 * RG[None, :] * zz)
        out[m] = (WR[None, :] * np.arccos(np.clip(c, -1, 1)) / math.pi).sum(1)
    return out


KS = (0.2, 0.3, 0.45, 0.6, 0.8, 1.0)
XS = tuple(round(v, 2) for v in np.arange(0.05, 0.951, 0.05))
P1, AR = 10.0, 15.0   # days, a/R of the occulted star: chord T14 = P1/(pi AR) (1+k) sqrt(1-x^2) (about 5 h at k 0.5, x 0)


def chord(k, x):
    return P1 / (math.pi * AR) * (1 + k) * math.sqrt(1 - x * x)


def lc(k, x, texp, Tw):
    b = x * (1 + k)
    t = np.arange(-1.6 * Tw, 1.6 * Tw, min(texp, 2 / 1440))
    tt = t[:, None] + np.linspace(-0.5, 0.5, 9)[None, :] * texp
    z = np.sqrt(b * b + (AR * np.sin(2 * np.pi * tt / P1)) ** 2)
    fl = 1 - blocked(k, z.ravel()).reshape(z.shape).mean(1)
    out = np.abs(t) > 0.65 * Tw
    c = np.polyfit(t[out], fl[out], 1)
    return t, fl / np.polyval(c, t)


def measure(k, x, texp, Tw, f):
    t, y = lc(k, x, texp, Tw)
    r = PB.fitsec((t, y, np.full(len(t), 1e-4), 1), Tw, max(1 - y.min(), 1e-5), f, texp)
    return r[0][2]


def pick_f(k, x, texp, Tw):
    t, y = lc(k, x, texp, Tw); e = np.full(len(t), 1e-4)
    bf, bc = 0.25, 1e99
    for f in np.arange(0.05, 0.51, 0.05):
        r = PB.fitsec((t, y, e, 1), Tw, max(1 - y.min(), 1e-5), f, texp)
        if r is None: continue
        c2 = (((y - PB.trap(t, r[0][0], r[0][1], r[0][2], f, texp)) / e) ** 2).sum()
        if c2 < bc: bc, bf = c2, f
    return bf


def ratio_table(f, ks, xs, texp=200 / 86400):
    """T_trap/T_chord on a (k, x) grid with the ingress fraction held at f (a row's survey value)"""
    return np.array([[measure(k, x, texp, chord(k, x), f) / chord(k, x) for x in xs] for k in ks])


def main():
    rows = []
    dx = 0.02
    for texp, lab in ((200 / 86400, '200s'), (10 / 1440, '10min'), (30 / 1440, '30min')):
        for k in KS:
            for x in XS:
                Tw = chord(k, x)
                f = pick_f(k, x, texp, Tw)
                T0 = measure(k, x, texp, Tw, f)
                Tm, Tp = measure(k, max(x - dx, 0.0), texp, Tw, f), measure(k, min(x + dx, 0.99), texp, Tw, f)
                dlt = math.log(Tp) - math.log(Tm)
                dlc = math.log(chord(k, min(x + dx, 0.99))) - math.log(chord(k, max(x - dx, 0.0)))
                g = dlt / dlc; ratio = T0 / Tw
                rows.append(dict(cadence=lab, k=k, x=x, f_ing=round(f, 2), T_chord_h=round(Tw * 24, 3), T_trap_h=round(T0 * 24, 3),
                                 ratio=round(ratio, 4), g=round(g, 3), R=round(g * ratio, 3)))
                pass
    with open(os.path.join(H, 'trapezoid-response.csv'), 'w', newline='') as fo:
        w = csv.DictWriter(fo, rows[0].keys()); w.writeheader(); w.writerows(rows)
    L = ['Trapezoid T14 (precession_budget.run: window 1.6 T14, line baseline, ingress fraction from the 0.05-0.50 grid, held)',
         'against the contact-to-contact chord; quadratic limb darkening 0.4, 0.25; P1 10 d, a/R1 15.',
         'R = d ln T_trap/dt over the budget\'s factor (P1/(pi T_trap)) x/sqrt(1-x^2) di/dt; mean of R over x uniform 0-0.95 per k:']
    for lab in ('200s', '10min', '30min'):
        for k in KS:
            sel = [r for r in rows if r['cadence'] == lab and r['k'] == k]
            xs = np.array([r['x'] for r in sel]); Rs = np.array([r['R'] for r in sel]); rs = np.array([r['ratio'] for r in sel])
            xx = np.linspace(0.0, 0.95, 400)
            # the budget's drift scales as x/sqrt(1-x^2): weight R by it, since large x carries the drift
            wgt = xx / np.sqrt(1 - xx * xx)
            Ri = np.interp(xx, xs, Rs); ri = np.interp(xx, xs, rs)
            L.append(f'  {lab:5s} k {k:.1f}: ratio {rs.min():.3f}-{rs.max():.3f}; R at x 0.3/0.5/0.7/0.85/0.95 = '
                     + '/'.join(f'{np.interp(v, xs, Rs):.2f}' for v in (0.3, 0.5, 0.7, 0.85, 0.95))
                     + f'; drift-weighted mean R {float((Ri * wgt).sum() / wgt.sum()):.2f}')
    open(os.path.join(H, 'trapezoid-response-output.txt'), 'w').write('\n'.join(L) + '\n')
    print('\n'.join(L))


if __name__ == '__main__':
    main()
