"""Collect TAN-SIP astrometry for the selected sectors, with an optional seed cache."""
from acquire import get_targets,info,pick_sectors,Path,json,os,cf
from wcsmeta import meta
import numpy as np

def name(k):
    return "-".join(map(str,k))

def good(w):
    return "CRVAL1" in w and np.isfinite(list(w.values())).all() and abs(w.get("CD1_1",0))>0

if __name__=='__main__':
    keys=set()
    for x in get_targets():
        r,_=info(x['tic'])
        if not r or r.get("status")!="ok":
            continue
        for s in pick_sectors(r):
            m=r['meta'][str(s)]
            keys.add((s,m["cam"],m["ccd"]))
    seed=Path(os.environ.get('WCS_SEED','wcs.json'))
    f=Path('wcs.json')
    have=json.loads(seed.read_bytes()) if seed.exists() else {}
    if f.exists():have.update(json.loads(f.read_bytes()))
    have={name(k):have[name(k)] for k in sorted(keys) if good(have.get(name(k),{}))}
    todo=sorted(k for k in keys if name(k) not in have)
    print("Needed, reused, to fetch",len(keys),len(have),len(todo),flush=True)
    def save():
        f.with_suffix('.part').write_text(json.dumps(have,sort_keys=True,allow_nan=False),encoding="utf8")
        f.with_suffix('.part').replace(f)
    with cf.ThreadPoolExecutor(5) as pool:
        for i,(k,w) in enumerate(pool.map(meta,todo)):
            if good(w):
                have[name(k)]=w
            else:
                print(k,w.get("error","bad WCS"),flush=True)
            if i%30==0:
                print(i,flush=True)
                save()
    save()
    print("Missing WCS",len(keys)-len(have))
