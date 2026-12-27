"""20-arcsec cones of each variability catalogue round each target, one catalogue at a time, to raw_vizier.json.
A control position that each catalogue is known to hold is asked first; without rows there the catalogue counts as not asked."""
import json, os
from concurrent.futures import ThreadPoolExecutor
from common import *
CATS = {"vsx": "B/vsx/vsx", "asassn": "II/366", "ztf": "J/ApJS/249/18", "ijspeert": "J/A+A/691/A242", "prsa": "J/ApJS/258/16", "kostov": "J/ApJS/279/50",
        "gaia3eb": "I/358/veb", "gaia3cl": "I/358/vclassre"}
CTRL = {"prsa": (175.1082988, -6.1025302), "ijspeert": (175.1082988, -6.1025302)}
T = targets(); print(len(T))
fn = HERE + "raw_vizier.json"; raw = json.load(open(fn)) if os.path.exists(fn) else {}
for name, src in CATS.items():
    try: c = cone(src, *CTRL.get(name, (297.08791, 21.18352)), 600)
    except Exception as e: c = []; print(name, "control error", e)
    print(name, "control rows", len(c), {r["_table"] for r in c}, c[0] if c else "", flush=True)
    def one(t):
        k = t["source_id"]
        if isinstance(raw.get(name, {}).get(k), list): return k, raw[name][k]
        try: return k, cone(src, t["ra"], t["dec"], 20)
        except Exception as e: return k, "ERROR " + repr(e)
    with ThreadPoolExecutor(8) as ex: raw[name] = dict(ex.map(one, T))
    json.dump(raw, open(fn, "w"))
    v = raw[name].values(); print(name, "hits", sum(1 for x in v if isinstance(x, list) and x), "errors", sum(isinstance(x, str) for x in v), flush=True)
