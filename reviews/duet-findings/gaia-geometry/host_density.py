"""Eclipse speed against the host's predicted speed, for the TIC hosts and the yield model's hosts.

Reads eclipse-shape.csv (from eclipse_shape.py). v_over_host is the fitted transverse speed
(in primary radii per day) over the speed the TIC radius, the house's m1 (TIC mass) and Gaia's
minimum m2 predict; v_free_over_host is the same with no prior on the speed. Since the speed
scales as (M1 + M2)^(1/3) / R1 at fixed period, (v / v_host)^3 is the ratio of the star's
mean density (with the companion's mass) to the host's.

The same ratio is formed against the hosts that yield/fresh_band_yield.py and
yield/main_search_yield.py build from each Gaia row (radius from parallax, G and BP-RP with
no extinction; M1 = 1.4 for giants, L^(1/4) for dwarfs; M2 from the mass function), using
the review's own gaia.json. Only fits with reduced chi^2 < 3 are used. Medians with
bootstrap 95% ranges, by TIC log g and by the yield model's giant flag and M_G.
Last, for TIC log g >= 4, the free-speed fits test Gaia's e sin(omega): the observed speed over
the circular-orbit host speed should scale as (1 + e sin w) / sqrt(1 - e^2) with slope 1.

usage: python3 host_density.py [repo-root=.]   (numpy, pandas)
"""
import glob, importlib.util, json, os, sys
import numpy as np, pandas as pd

root = sys.argv[1] if len(sys.argv) > 1 else '.'
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('fby', os.path.join(root, 'reviews/duet-findings/yield/fresh_band_yield.py'))
fby = importlib.util.module_from_spec(spec); spec.loader.exec_module(fby)
G = 6.674e-11; MSUN = 1.989e30; DAY = 86400.

def yield_host(src_dir):
    for x in glob.glob(os.path.join(root, src_dir, '**', 'gaia.json'), recursive=True):
        j = json.load(open(x))
        s = j.get('src', []); n = [r for r in j.get('nss', []) if r.get('semi_amplitude_primary')]
        if not (s and s[0].get('parallax') and s[0].get('bp_rp') and n):
            continue
        s, n = s[0], n[0]
        plx = float(s['parallax']); Gm = float(s['phot_g_mean_mag']); c = float(s['bp_rp'])
        P = float(n['period']); e = float(n['eccentricity'] or 0); K = float(n['semi_amplitude_primary'])
        MG = Gm + 5 * np.log10(plx / 100.)
        giant = MG < 3.0 and c > 0.85
        T = fby.teff(c, giant); L = 10 ** (-0.4 * (MG + fby.bc_g(T) - 4.74)); R1 = np.sqrt(L) / (T / 5772.) ** 2
        M1 = 1.4 if giant else float(np.clip(L ** 0.25 if L > 1 else L ** 0.4 if L > 0.1 else 0.4, 0.3, 3.0))
        f = P * DAY * (K * 1e3) ** 3 * (1 - e * e) ** 1.5 / (2 * np.pi * G) / MSUN
        M2 = 0.1
        for _ in range(80):
            M2 = (f * (M1 + M2) ** 2) ** (1 / 3)
        return dict(MG=MG, bp_rp=c, giant=giant, R1y=R1, M1y=M1, M2y=M2)
    return None

def med(x, rng):
    x = np.log(np.asarray(x, float))
    bs = [np.median(rng.choice(x, x.size)) for _ in range(2000)]
    lo, hi = np.exp(np.percentile(bs, [2.5, 97.5]))
    return f'{np.exp(np.median(x)):.3f} ({lo:.3f}-{hi:.3f})'

def main():
    rng = np.random.default_rng(20261128)
    d = pd.read_csv(os.path.join(here, 'eclipse-shape.csv'))
    d = d[d.red_chi2 < 3].copy()
    d['logg'] = np.log10(d.m1 / d.r1 ** 2) + 4.44
    ys = [yield_host(s) for s in d.source]
    d = d[[y is not None for y in ys]].copy()
    y = pd.DataFrame([v for v in ys if v is not None], index=d.index)
    d = d.join(y)
    conv = ((d.M1y + d.M2y) / (d.m1 + d.m2)) ** (1 / 3) * d.r1 / d.R1y  # v_TIC-host / v_yield-host
    d['v_yield'] = d.v_over_host * conv
    d['v_yield_free'] = d.v_free_over_host * conv
    print(f'clean fits (reduced chi2 < 3) with a Gaia row: {len(d)}')
    print('\nfitted speed / TIC-host speed, by TIC log g   [median (95%)]; density ratio = cube')
    for lo, hi in ((0, 3.5), (3.5, 4.0), (4.0, 4.3), (4.3, 5.5)):
        s = d[(d.logg >= lo) & (d.logg < hi)]
        print(f'  log g {lo}-{hi}: n={len(s):3d}  prior {med(s.v_over_host, rng)}  free {med(s.v_free_over_host, rng)}')
    print('\nfitted speed / yield-model-host speed')
    for lab, s in (('giant flag (M_G < 3, BP-RP > 0.85)', d[d.giant]), ('dwarf flag, M_G < 3', d[~d.giant & (d.MG < 3)]),
                   ('dwarf flag, M_G 3-4', d[~d.giant & (d.MG >= 3) & (d.MG < 4)]), ('dwarf flag, M_G >= 4', d[~d.giant & (d.MG >= 4)])):
        if len(s) >= 3:
            print(f'  {lab}: n={len(s):3d}  prior {med(s.v_yield, rng)}  free {med(s.v_yield_free, rng)}')
    print('\nyield-model radius / TIC radius, median: giants', round(float((d.R1y / d.r1)[d.giant].median()), 3),
          'dwarfs', round(float((d.R1y / d.r1)[~d.giant].median()), 3))
    print('yield-model M1 / TIC m1, median: giants', round(float((d.M1y / d.m1)[d.giant].median()), 3),
          'dwarfs', round(float((d.M1y / d.m1)[~d.giant].median()), 3))
    c = d[d.logg >= 4.0]
    fac = (1 + c.esinw) / np.sqrt(1 - c.e ** 2)
    x = np.log(fac.values); y = np.log((c.v_free_over_host * fac).values)
    A = np.vstack([x, np.ones_like(x)]).T
    sl = np.linalg.lstsq(A, y, rcond=None)[0][0]
    bs = []
    for _ in range(2000):
        i = rng.integers(0, len(x), len(x)); bs.append(np.linalg.lstsq(A[i], y[i], rcond=None)[0][0])
    lo, hi = np.percentile(bs, [2.5, 97.5])
    print(f'\nGaia e sin w against the eclipse speed (TIC log g >= 4, free speed, n={len(c)}; {int((c.esinw.abs() > 0.1).sum())} with |e sin w| > 0.1):'
          f' slope {sl:.2f} (95%: {lo:.2f}-{hi:.2f}); 1 means Gaia is right, 0 that the orbit is circular')
    d[['review_id', 'tier', 'logg', 'MG', 'bp_rp', 'giant', 'r1', 'R1y', 'm1', 'M1y', 'v_over_host', 'v_free_over_host', 'v_yield', 'v_yield_free']].round(4).to_csv(
        os.path.join(here, 'host-density.csv'), index=False)

if __name__ == '__main__':
    main()
