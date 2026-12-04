"""Does the fresh-band yield model overcount grazing eclipses?

chances() in fresh_band_yield.py counts an eclipse as detectable when the central depth
(R2/R1)^2 clears the floor, at any impact parameter b < 1. A grazing eclipse removes only the
overlap of the two discs. This reruns the model with the depth at each drawn b (uniform discs,
overlap area / pi R1^2, capped at the central value; limb darkening, not modelled, deepens
near-central eclipses by about 8% and makes grazing ones shallower), for the 2 and 5 ppt floors, and prints expected against found by
group. usage: python3 grazing_depth.py [repo-root=.]   (numpy, pandas, SciPy)"""
import csv, glob, importlib.util, os, sys
import numpy as np, pandas as pd
root = sys.argv[1] if len(sys.argv) > 1 else '.'
spec = importlib.util.spec_from_file_location('fby', os.path.join(root, 'reviews/duet-findings/yield/fresh_band_yield.py'))
fby = importlib.util.module_from_spec(spec); spec.loader.exec_module(fby)
os.chdir(root)

def overlap(d, r1, r2):
    """area of two discs of radii r1, r2 at centre distance d"""
    d = np.asarray(d, float); out = np.zeros_like(d)
    full = d <= abs(r1 - r2); out[full] = np.pi*min(r1, r2)**2
    part = (d > abs(r1 - r2)) & (d < r1 + r2); x = d[part]
    a1 = r1*r1*np.arccos(np.clip((x*x + r1*r1 - r2*r2)/(2*x*r1), -1, 1))
    a2 = r2*r2*np.arccos(np.clip((x*x + r2*r2 - r1*r1)/(2*x*r2), -1, 1))
    a3 = 0.5*np.sqrt(np.clip((-x + r1 + r2)*(x + r1 - r2)*(x - r1 + r2)*(x + r1 + r2), 0, None))
    out[part] = a1 + a2 - a3
    return out

def chances(r, rng, n=4000, dmin=2.0, grazing=True):
    P, e, w, a, R1, R2 = r['P'], r['e'], np.radians(r['omega']), r['a'], r['R1'], r['R2']
    cosi = rng.uniform(0, 1, n); S = R1 + R2; cov = r['coverage']
    miss = np.ones(n)
    for s in (+1, -1):
        rc = a*(1 - e*e)/(1 + s*e*np.sin(w)); bsep = rc*cosi; m = bsep < S
        if grazing:
            depth = 1e3*np.minimum(overlap(bsep, R1, R2)/(np.pi*R1*R1), min(R2/R1, 1.0)**2)
        else:
            depth = np.full(n, 1e3*min(R2/R1, 1.0)**2)
        ok = m & (depth >= dmin)
        miss *= np.where(ok, 1 - cov, 1.0)
    return 1 - miss.mean()

pops, cover = fby.load()
acc = {r['tic']: r['tier'] for r in csv.DictReader(open('accepted-systems.csv'))}
offp = set()
for f in glob.glob('reviews/2026-11-05-final-night/**/RESULTS.csv', recursive=True):
    for r in csv.DictReader(open(f)):
        try: per = float(r['period_days'])
        except (KeyError, ValueError): continue
        g = pops.get(r['tic'])
        if g and abs(per/float(g['period']) - 1) > 0.02: offp.add(r['tic'])
rows = fby.stars(pops, cover)
rng0 = np.random.default_rng(20261126); dur = [fby.chances(r, rng0)[2] for r in rows]
d = pd.DataFrame(rows); d['dur_h'] = dur
d['depth_ppt'] = 1e3*np.minimum(d.R2/d.R1, 1.0)**2
d['found'] = d.tic.map(lambda t: t in acc and t not in offp)
d['group'] = np.where(d.dur_h > 30, 'long (>30 h)', np.where(d.depth_ppt < 60, 'shallow (<60 ppt)', 'deep (>=60 ppt)'))
for dmin in (2.0, 5.0):
    for gz in (False, True):
        rng = np.random.default_rng(20261126)
        d['p'] = [chances(r, rng, dmin=dmin, grazing=gz) for r in rows]
        g = d.groupby('group').agg(expected=('p', 'sum'), found=('found', 'sum')); g['found/expected'] = g.found/g.expected
        print(f'\nfloor {dmin:.0f} ppt, depth {"at the drawn b" if gz else "central"}: expected {d.p.sum():.1f}, found {int(d.found.sum())}')
        print(g.round(2).to_string())
