"""TIC 195525295: is the companion's occultation at conjunction B there, and how deep?
If the 0.19 Msun companion is an M dwarf (R2 0.21-0.25 Rsun, about 3,200 K), it is hidden behind the giant at
conjunction B and the light drops by k^2 times the surface-brightness ratio, about 0.5 ppt in the TESS band; a white
dwarf of that mass is too small to make the 2.3 ppt transit, and a brown dwarf is too light. The time and length of the
occultation follow from the transit ephemeris (yield/tic195525295-transit-output.txt) and Gaia's e and omega (errors
drawn): a box of that length is fitted at each predicted occultation with a quadratic baseline (SAP_FLUX, 30-min bins;
yield/tic195525295_events.py), and the stacked depth is set against the same stack at 2,000 random sets of phases at
least 3 d from either conjunction (one per covered occultation), which carries the red noise.
Needs numpy, astropy. Run from the repository root; prints to yield/tic195525295-occultation-output.txt."""
import sys, numpy as np
sys.path.insert(0, 'reviews/duet-findings/yield')
import tic195525295_events as E

T0, P = 1726.0434, 26.01623            # transit ephemeris (conjunction A)
EG, EGE, WG, WGE = 0.35169, 0.02046, 251.439, 4.739
A_RS, R1, K = 43.15, 4.88, 0.0471      # a (M1 = 1.4 Msun), giant radius and k from the transit fit


def mean_anom(nu, e):
    Ea = 2 * np.arctan(np.sqrt((1 - e) / (1 + e)) * np.tan(nu / 2))
    return Ea - e * np.sin(Ea)


def b_minus_a(e, w):
    """time from conjunction A to the following conjunction B, in units of P, and the occultation duration at b ~ 0.4"""
    dM = (mean_anom(1.5 * np.pi - w, e) - mean_anom(0.5 * np.pi - w, e)) % (2 * np.pi)
    dur = P / np.pi * (R1 * (1 + K)) / A_RS * np.sqrt(1 - e * e) / (1 - e * np.sin(w)) * np.sqrt(1 - (0.4 * 0.5) ** 2)
    return dM / (2 * np.pi), dur


def stack(lcs, times, D):
    num = den = 0.0; per = []
    for L in lcs:
        t, y = L['t'], L['SAP_FLUX']
        for tc in times:
            if not (t.min() + 1.5 < tc < t.max() - 1.5): continue
            sel = np.abs(t - tc) < 3.0
            if np.sum(np.abs(t[sel] - tc) < D / 2) < 0.7 * D / (1 / 48) or np.sum(t[sel] - tc < -D / 2) < 20 or np.sum(t[sel] - tc > D / 2) < 20: continue
            d, e, *_ = E.boxfit(t[sel], y[sel], tc, D)
            num += d / e ** 2; den += 1 / e ** 2; per.append((L['s'], tc, d * 1e3, e * 1e3))
    return (num / den if den else np.nan), (den ** -0.5 if den else np.nan), per


def main():
    lcs = [E.load(s) for s in E.SECT if s != 82]
    f, D = b_minus_a(EG, np.radians(WG))
    rng = np.random.default_rng(5)
    fs = [b_minus_a(np.clip(rng.normal(EG, EGE), 0, .9), np.radians(rng.normal(WG, WGE)))[0] for _ in range(2000)]
    print('conjunction B follows A by %.4f P = %.2f d (Gaia e, omega errors: +- %.2f d); occultation length %.1f h' % (f, f * P, np.std(fs) * P, D * 24))
    tB = [T0 + (n + f) * P for n in range(-2, 80)]
    m, s, per = stack(lcs, tB, D)
    for r in per: print('  sector %d  t %.3f  depth %.2f +- %.2f ppt' % r)
    print('stacked depth at the predicted occultations: %.3f +- %.3f ppt (white-noise error)' % (m * 1e3, s * 1e3))
    # the same with the occultation time shifted over its +-1 sigma range
    for df in (-np.std(fs), np.std(fs)):
        print('  with B shifted by %+.2f d: %.3f ppt' % (df * P, stack(lcs, [x + df * P for x in tB], D)[0] * 1e3))
    nulls = []
    for _ in range(2000):
        ph = rng.uniform(0, 1)
        dA = ((ph + 0.5) % 1 - 0.5) * P; dB = ((ph - f + 0.5) % 1 - 0.5) * P
        if abs(dA) < 3 or abs(dB) < 3: continue
        nulls.append(stack(lcs, [T0 + (n + ph) * P for n in range(-2, 80)], D)[0] * 1e3)
    nulls = np.array(nulls)
    print('null (%d random phases): stacked depth median %.3f, 16-84%% %.3f to %.3f, 2.5-97.5%% %.3f to %.3f ppt; share >= observed %.3f' % (
        len(nulls), np.median(nulls), *np.percentile(nulls, [16, 84]), *np.percentile(nulls, [2.5, 97.5]), np.mean(nulls >= m * 1e3)))
    for T2 in (2800, 3000, 3200, 3400, 3600):
        x = 17990.0                                     # hc / (lambda k) in K at 800 nm
        sb = (np.exp(x / 4352) - 1) / (np.exp(x / T2) - 1)
        print('  expected for a %d K companion with R2 = %.2f Rsun: %.2f ppt' % (T2, K * R1, 1e3 * K * K * sb))


if __name__ == '__main__':
    main()
