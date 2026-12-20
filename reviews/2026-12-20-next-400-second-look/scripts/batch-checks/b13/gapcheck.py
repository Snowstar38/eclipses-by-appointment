import sys, csv, json, glob, os
import numpy as np
ROOT='/home/user/eclipses-by-appointment/reviews/2026-12-20-next-400'
sec=int(sys.argv[1]); ta=float(sys.argv[2]); tb=float(sys.argv[3]); w=float(sys.argv[4])
Q=list(csv.DictReader(open(ROOT+'/queue.csv',encoding='utf-8-sig')))
cache={}
n=0
for q in Q:
    b=q['batch']
    if b not in cache:
        cache[b]=np.load(f'{ROOT}/curves/{b}.npz',allow_pickle=False)
    z=cache[b]; tic=q['tic']
    s=z[tic+'_s']
    if sec not in set(s.tolist()): continue
    t=z[tic+'_t'].astype(float); f=z[tic+'_f'].astype(float)
    m=(s==sec)&np.isfinite(f)
    t=t[m]; f=f[m]
    pre=(t>ta-w)&(t<ta); post=(t>tb)&(t<tb+w); ref=(t>tb+0.2)&(t<tb+0.6)
    ingap=((t>ta+0.01)&(t<tb-0.01)).sum()
    if pre.sum()<3 or ref.sum()<3: continue
    fp=os.path.join('/home/user/work/fits',tic+'.json')
    cam='?'
    try:
        a=json.load(open(fp)); cam=f"{a['meta'][str(sec)]['cam']}/{a['meta'][str(sec)]['ccd']}"
    except Exception: pass
    r=np.median(f[ref])
    first=t[t>ta+0.01][:1]
    post_vals=' '.join(f'{(v/r-1)*1e3:.1f}' for v in f[post][:8])
    print(f"{tic} b{b} cam {cam} Tmag {q['tmag'][:5]} n_in_gap {ingap} first after {first[0] if len(first) else float('nan'):.4f} pre {(np.median(f[pre])/r-1)*1e3:.1f} post: {post_vals}")
    n+=1
print(n,'stars')
