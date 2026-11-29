"""Eclipse eccentricities against Gaia's, from secondary-shape.csv.

e cos w comes from the secondary's phase (exact Sterne relation, solved with the
photometric e sin w), e sin w from the joint fit of the two eclipses. Gaia's e sin w and
e cos w carry their published errors (e and omega, no correlation) times 1.37, the
eccentricity-error scale found on circular short-period orbits (gaia-errors); the
photometric e sin w error is the fit's own. The pulls are also printed with Gaia's errors
as published. Only fits with reduced chi^2 < 3 on both eclipses are compared.

usage: python3 secondary_compare.py [repo-root=.]   (numpy, pandas, SciPy)
"""
import glob, json, math, os, sys
import numpy as np, pandas as pd
from scipy.optimize import brentq

root = sys.argv[1] if len(sys.argv) > 1 else '.'
here = os.path.dirname(os.path.abspath(__file__))
SCALE_G, SCALE_P = 1.37, 1.0

def phase_offset(ecw, esw):
    """secondary minus primary phase - 0.5 for e cos w, e sin w (Sterne 1939)"""
    e2 = ecw ** 2 + esw ** 2
    if e2 >= 1:
        return np.nan
    s = math.sqrt(1 - e2)
    return (math.atan2(ecw, s) + ecw * s / (1 - esw ** 2)) / math.pi

def ecw_from_phase(dphi, esw):
    f = lambda x: phase_offset(x, esw) - dphi
    lim = math.sqrt(max(1 - esw ** 2, 1e-9)) * 0.999
    try:
        return brentq(f, -lim, lim)
    except ValueError:
        return np.nan

def gaia_errs(src):
    for f in glob.glob(os.path.join(root, src, '**', 'gaia.json'), recursive=True):
        n = [x for x in json.load(open(f)).get('nss', []) if x.get('eccentricity')]
        if n:
            n = n[0]
            return float(n['eccentricity']), float(n['eccentricity_error'] or 0), float(n['arg_periastron']), float(n['arg_periastron_error'] or 0)
    return None

def main():
    d = pd.read_csv(os.path.join(here, 'secondary-shape.csv'))
    src = pd.read_csv(os.path.join(here, 'eclipse-shape.csv')).set_index('review_id').source
    rows = []
    for r in d.itertuples():
        g = gaia_errs(src[r.review_id])
        if g is None:
            continue
        e, se, w, sw = g; wr = math.radians(w); swr = math.radians(sw)
        esw_g, ecw_g = e * math.sin(wr), e * math.cos(wr)
        s_esw_g = SCALE_G * math.hypot(se * math.sin(wr), e * math.cos(wr) * swr)
        s_ecw_g = SCALE_G * math.hypot(se * math.cos(wr), e * math.sin(wr) * swr)
        ecw_p = ecw_from_phase(r.secondary_phase - 0.5, r.esinw_phot)
        rows.append(dict(review_id=r.review_id, tier=r.tier, P=r.P, clean=(r.red_chi2_prim < 3) and (r.red_chi2_sec < 3),
                         e_gaia=round(e, 3), e_gaia_err=round(se, 3), esinw_gaia=round(esw_g, 4), esinw_gaia_err=round(s_esw_g, 4),
                         ecosw_gaia=round(ecw_g, 4), ecosw_gaia_err=round(s_ecw_g, 4),
                         esinw_ecl=r.esinw_phot, esinw_ecl_err=round(SCALE_P * r.esinw_phot_err, 4), ecosw_ecl=round(ecw_p, 4),
                         e_ecl=round(math.hypot(ecw_p, r.esinw_phot), 4)))
    t = pd.DataFrame(rows)
    t['pull_esinw'] = ((t.esinw_ecl - t.esinw_gaia) / np.hypot(t.esinw_ecl_err, t.esinw_gaia_err)).round(2)
    t['pull_ecosw'] = ((t.ecosw_ecl - t.ecosw_gaia) / t.ecosw_gaia_err).round(2)  # secondary phase: e cos w to ~1e-3
    t.to_csv(os.path.join(here, 'secondary-compare.csv'), index=False)
    c = t[t.clean]
    pd.set_option('display.width', 220)
    print(f'secure secondaries fitted: {len(t)}; clean on both eclipses: {len(c)}')
    print(c[['review_id', 'tier', 'P', 'e_gaia', 'e_gaia_err', 'esinw_gaia', 'esinw_ecl', 'esinw_ecl_err', 'pull_esinw', 'ecosw_gaia', 'ecosw_ecl', 'pull_ecosw', 'e_ecl']].to_string(index=False))
    raw = (c.esinw_ecl - c.esinw_gaia) / np.hypot(c.esinw_ecl_err, c.esinw_gaia_err / SCALE_G)
    print(f'\npull_esinw with Gaia errors as published: rms {np.sqrt((raw ** 2).mean()):.2f}, largest {raw.abs().max():.2f} ({c.review_id[raw.abs().idxmax()]})')
    de = (c.e_ecl - c.e_gaia) / (SCALE_G * c.e_gaia_err)
    print(f'e, eclipses minus Gaia over 1.37 x Gaia error: beyond 2: ' + ', '.join(f'{a} {b:+.1f}' for a, b in zip(c.review_id[de.abs() > 2], de[de.abs() > 2])))
    for col in ('pull_esinw', 'pull_ecosw'):
        x = c[col].dropna()
        print(f'{col}: n={len(x)}, rms {np.sqrt((x ** 2).mean()):.2f}, |pull| > 3: {", ".join(c.loc[x.abs() > 3, "review_id"]) or "none"}')
    print('\neclipse e against Gaia e (clean):')
    for r in c.itertuples():
        print(f'  {r.review_id}: eclipses {r.e_ecl:.3f} (e cos w {r.ecosw_ecl:+.3f}, e sin w {r.esinw_ecl:+.3f} +- {r.esinw_ecl_err:.3f}), Gaia {r.e_gaia:.3f} +- {r.e_gaia_err:.3f}')

if __name__ == '__main__':
    main()
