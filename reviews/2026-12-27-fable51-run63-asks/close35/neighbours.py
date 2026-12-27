"""Gaia DR3 sources within 25 arcsec of each target that has a catalogue row more than 1.5 arcsec away, to raw_neighbours.json."""
import json
from concurrent.futures import ThreadPoolExecutor
from common import *
r = json.load(open(HERE + "raw_vizier.json")); P = {t["source_id"]: t for t in targets()}
need = {k for c in r.values() for k, v in c.items() if isinstance(v, list) and any(float(x["_r"]) > 1.5 for x in v)}
def one(k):
    try: return k, cone("I/355/gaiadr3", P[k]["ra"], P[k]["dec"], 25)
    except Exception as e: return k, "ERROR " + repr(e)
with ThreadPoolExecutor(8) as ex: o = dict(ex.map(one, sorted(need)))
json.dump(o, open(HERE + "raw_neighbours.json", "w")); print(len(o), sum(isinstance(v, str) for v in o.values()), "errors")
