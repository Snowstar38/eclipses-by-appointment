"""Period columns of the IJspeert et al. 2024 candidate table for the targets with a row in it, to raw_ijspeert_periods.json."""
import json
from common import *
r = json.load(open(HERE + "raw_vizier.json")); P = {t["source_id"]: t for t in targets()}; o = {}
C = [f"{c}{s}y{y}" for s in ("SPOC", "QLP") for y in "1234" for c in ("Per", "score")]
for k, v in r["ijspeert"].items():
    if any(x["_table"].endswith("obaf-eb1") for x in v):
        q = [("-source", "J/A+A/691/A242/obaf-eb1"), ("-c", "%.6f %+.6f" % (P[k]["ra"], P[k]["dec"])), ("-c.rs", 20), ("-out", ",".join(["_r", "TIC", "GaiaDR3", "score"] + C))]
        t = urllib.request.urlopen(urllib.request.Request(MIRRORS[0] + "/viz-bin/asu-tsv?" + urllib.parse.urlencode(q), headers=UA), timeout=90).read().decode("latin1")
        o[k] = parse(t); print(k, P[k]["P"], [{a: b for a, b in x.items() if b} for x in o[k]])
json.dump(o, open(HERE + "raw_ijspeert_periods.json", "w"))
