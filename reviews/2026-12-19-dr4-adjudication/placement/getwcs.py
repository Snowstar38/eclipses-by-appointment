import json, sys
from fetch import REV, targets

sys.path.insert(0, str(REV / "scripts"))
import wcsmeta
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def diff(t):
    p = REV / "stars" / t / "diff.json"
    return json.loads(p.read_bytes()).get("sectors", []) if p.exists() else []


if __name__ == "__main__":
    keys = sorted(
        set(
            (int(s["sector"]), int(s["cam"]), int(s["ccd"]))
            for x in targets
            for s in diff(x["tic"])
            if s.get("wcs_xy")
        )
    )
    f = Path("wcs.json")
    have = json.loads(f.read_bytes()) if f.exists() else {}

    def name(k):
        return "-".join(map(str, k))

    todo = [k for k in keys if "CRVAL1" not in have.get(name(k), {})]
    print(len(keys), len(todo), flush=True)
    with ThreadPoolExecutor(10) as pool:
        for i, (k, w) in enumerate(pool.map(wcsmeta.meta, todo)):
            have[name(k)] = w
            if i % 25 == 0:
                print(i, k, w.get("error", "OK"), flush=True)
                f.write_text(json.dumps(have))
    f.write_text(json.dumps(have))
