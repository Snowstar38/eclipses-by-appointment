"""Acquire three TESS sectors per timed target. Safe to rerun after a new timing fit."""
from pixels import *
import hashlib,traceback
from collections import Counter

out=cache/"stacks"
out.mkdir(exist_ok=True)

def info(t):
    f=prev/"timing"/"stars"/(t+".json")
    if not f.exists():
        return None,None
    raw=f.read_bytes()
    r=json.loads(raw)
    sig=[r.get(k) for k in ("P","T0","T14_h","depth_ppt","fin","events","meta")]
    if r['status']=='ok' and any(s in FAULTY or s>=100 for s in pick_sectors(r)):
        sig.append("corrected")
    if t=="198181362":sig.append("extra")
    digest=hashlib.sha256(json.dumps(sig,sort_keys=True).encode()).hexdigest()
    return r,digest

def load(t):
    path=out/(t+".json")
    return json.loads(path.read_bytes()) if path.exists() else {}

def acquire(t):
    r,digest=info(t)
    if r is None:return (t,"pending")
    old=load(t)
    if old.get("clock")==digest and not any("error" in s for s in old["sectors"]):
        return (t,"cached")
    a=dict(tic=t,clock=digest,depth_ppt=r.get("depth_ppt"),sectors=[])
    if r['status']=='ok':
        for s in pick_sectors(r):
            try:
                z=do_sector(t,r,s)
            except Exception as e:
                print("error",t,s,repr(e),flush=True)
                z=dict(sector=int(s),error=repr(e))
            a["sectors"].append(z)
    path=out/(t+".json")
    path.with_suffix(".part").write_text(json.dumps(a,allow_nan=False),encoding="utf8")
    path.with_suffix(".part").replace(path)
    return (t,"run",len(a['sectors']))

if __name__=='__main__':
    todo=sys.argv[1:] or [r['tic'] for r in get_targets()]
    stats=Counter()
    start=time.monotonic()
    with cf.ThreadPoolExecutor(4) as pool:
        for i,job in enumerate(cf.as_completed([pool.submit(acquire,t) for t in todo]),1):
            t,st,*v=job.result()
            stats[st]+=1
            if v:stats["sectors"]+=v[0]
            if i%10==0 or i==len(todo):print(i,t,stats,round(time.monotonic()-start,1),flush=True)
