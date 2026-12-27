"""SIMBAD objects within 20 arcsec of each target, chunks of OR-ed cones, to raw_simbad.json (target -> rows with sep, or ERROR)."""
import json, math, os, sys
from concurrent.futures import ThreadPoolExecutor
from common import *
N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
fn = HERE + "raw_simbad.json"; raw = json.load(open(fn)) if os.path.exists(fn) else {}
T = [t for t in targets() if not isinstance(raw.get(t["source_id"]), list)]
def sep(t, r):
    a, d = float(r["ra"]), float(r["dec"]); return 3600 * math.hypot((a - t["ra"]) * math.cos(math.radians(d)), d - t["dec"])
def chunk(c):
    w = " OR ".join("1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',%.6f,%.6f,%.6f))" % (t["ra"], t["dec"], 20 / 3600) for t in c)
    try: rows = tap(SIMBAD, "SELECT main_id, otype, sp_type, ra, dec FROM basic WHERE " + w, tries=6, wait=10, timeout=150)
    except Exception as e: return {t["source_id"]: "ERROR " + repr(e)[-300:] for t in c}
    return {t["source_id"]: sorted((dict(r, sep=round(sep(t, r), 2)) for r in rows if sep(t, r) <= 20), key=lambda r: r["sep"]) for t in c}
with ThreadPoolExecutor(4) as ex:
    for d in ex.map(chunk, [T[i:i + N] for i in range(0, len(T), N)]):
        raw.update(d); json.dump(raw, open(fn, "w")); print(len(d), sum(isinstance(v, str) for v in d.values()), "errors", next((v for v in d.values() if isinstance(v, str)), ""), flush=True)
