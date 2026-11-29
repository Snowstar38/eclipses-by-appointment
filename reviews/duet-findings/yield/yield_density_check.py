"""Effect on the fresh-band yield model of the eclipse-speed offset for luminous dwarf-flag hosts.
Scales the orbit's a/R1 by FACTOR for hosts with the dwarf flag and M_G < 3 (the class whose
eclipses run faster than the model's host predicts in host-density-output.txt) and reruns
chances() for every fresh-band science target. usage: python3 yield_density_check.py [repo=.] [factor=1.09]"""
import importlib.util, os, sys
import numpy as np
root = sys.argv[1] if len(sys.argv) > 1 else '.'
F = float(sys.argv[2]) if len(sys.argv) > 2 else 1.09
spec = importlib.util.spec_from_file_location('fby', os.path.join(root, 'reviews/duet-findings/yield/fresh_band_yield.py'))
fby = importlib.util.module_from_spec(spec); spec.loader.exec_module(fby)
os.chdir(root)
pops, cover = fby.load()
rows = fby.stars(pops, cover)
cls = [(not r['giant']) and r['MG'] < 3 for r in rows]
rng = np.random.default_rng(20261126); base = [fby.chances(r, rng)[0] for r in rows]
rng = np.random.default_rng(20261126); mod = [fby.chances(dict(r, a=r['a'] * F) if c else r, rng)[0] for r, c in zip(rows, cls)]
b, m = np.array(base), np.array(mod); c = np.array(cls)
print(f'fresh-band targets {len(rows)}; luminous dwarf-flag hosts {c.sum()} ({c.mean():.0%}); giants {sum(r["giant"] for r in rows)}')
print(f'expected eclipsers: {b.sum():.1f} -> {m.sum():.1f} with a/R1 x {F} on that class ({(m.sum()/b.sum()-1):+.1%}); in the class {b[c].sum():.1f} -> {m[c].sum():.1f}')
