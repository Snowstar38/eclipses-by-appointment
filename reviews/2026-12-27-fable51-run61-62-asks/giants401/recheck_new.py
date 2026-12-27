"""Second asking, at the other mirror and one catalogue each, of every row screened as new: any row within 20 arcsec is printed."""
import csv, common
from concurrent.futures import ThreadPoolExecutor
common.MIRRORS = ["https://vizier.idia.ac.za"] * 2
R = [r for r in csv.DictReader(open(common.HERE + "giants401_screen.csv", encoding="utf-8")) if r["verdict"] == "new"]
def one(a):
    r, s = a
    try: return r["source_id"], s, common.cone(s, float(r["ra"]), float(r["dec"]), 20, tries=3)
    except Exception as e: return r["source_id"], s, repr(e)
with ThreadPoolExecutor(8) as ex: o = list(ex.map(one, [(r, s) for s in ("B/vsx/vsx", "II/366", "J/ApJS/249/18") for r in R]))
print(len(o), "cones;", sum(isinstance(x[2], str) for x in o), "errors;", [x for x in o if x[2]][:10])
