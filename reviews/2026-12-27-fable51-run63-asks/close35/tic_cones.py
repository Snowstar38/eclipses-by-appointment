"""TIC v8.2 rows within 5 arcsec of each noTIC target, to raw_tic.json."""
import json
from concurrent.futures import ThreadPoolExecutor
from common import *
T = [t for t in targets() if t["label"] == "noTIC" or not t["tic"]]
def one(t):
    try: return t["source_id"], cone("IV/39/tic82", t["ra"], t["dec"], 5)
    except Exception as e: return t["source_id"], "ERROR " + repr(e)
with ThreadPoolExecutor(5) as ex: raw = dict(ex.map(one, T))
json.dump(raw, open(HERE + "raw_tic.json", "w"))
for t in T:
    v = raw[t["source_id"]]; print(t["label"], t["source_id"], t["g"], v if isinstance(v, str) else [(r["_r"], r["TIC"], r["GAIA"], r.get("Tmag"), r.get("Gmag")) for r in v])
