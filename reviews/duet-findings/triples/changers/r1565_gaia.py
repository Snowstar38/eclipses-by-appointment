"""R1565 with Gaia DR4's G light of 2014-2019 (r1565-gaia.csv, 81 transits; epochs and light from the house) inside the three-star fit: which way round the pair goes, and what the third star is.
G against z + k*model, both free (k held to 1 +- 0.15: Gaia's band and sharper sight), errors with 3 ppt added; the 2015-05-11 pair of transits, dark in G alone, left out.
python3 r1565_gaia.py [SECONDS [with|against]]     (needs prep.py R1565:0.57; 4 processes) -> r1565-gaia.json, r1565-gaia-output.txt"""
import os,sys,json,time,numpy as np,pandas as pd,fit3 as F,free
from concurrent.futures import ProcessPoolExecutor
D=pd.read_csv(F.H+'r1565-gaia.csv').sort_values('btjd');D=D[(D.transit_acq_flags!=12320)&D.g_rel.notna()];GT=np.ascontiguousarray(D.btjd.values,float);GY=D.g_rel.values;GE=np.hypot(D.g_rel_err.values,.003);EX=np.full(len(GT),5e-4)
class Two(free.Free):
    def __init__(s,use=True): super().__init__('R1565',446.,.03);s.use=use
    def gaia(s,x,full=False):
        o=s.model(x,GT,EX)-1;A=np.c_[np.ones(len(GT)),o]/GE[:,None];A=np.r_[A,[[0,1/.15]]];y=np.r_[(GY)/GE,1/.15];c=np.linalg.lstsq(A,y,rcond=None)[0];r=y-A@c;return (r,c,o) if full else r
    def r2(s,x):
        r=super().r2(x)
        if not s.use: return r
        try: g=s.gaia(x)
        except Exception: g=np.full(len(GT)+1,1e2)
        return np.r_[r,s.clip(np.nan_to_num(g,nan=1e2))]
def turn(x,g):      # the other ways round that leave the wide orbit and this decade's eclipses nearly alone
    y=x.copy();q=g.integers(4)
    if q&1: y[17]=np.pi-y[17]
    if q&2: y[11]=-y[11]
    return y
def go(a):
    seed,sec,use,xs,way=a;s=Two(use);g=np.random.default_rng(seed);lo,hi=s.bounds();t0=time.time();O=[];k=0
    while time.time()-t0<sec:
        x=np.array(xs[(seed+k)%len(xs)])
        if way: x=np.array(xs[int(g.integers(len(xs)))])+(g.normal(size=18)*s.sg*g.choice([.5,1.,2.,4.]) if k else 0)      # one sense only
        elif k>=1: x=turn(x,g)+g.normal(size=18)*s.sg*g.choice([.5,2.])
        x=np.clip(x,lo+1e-6,hi-1e-6);k+=1
        if k>1: c,x=F.lm(s.r1,x,s.sg,lo,hi,10,2.)
        c,x=F.lm(s.r2,x,s.sg,lo,hi,14,1.)
        if not O or c<min(o[0] for o in O)+60: c,x=F.lm(s.r2,x,s.sg,lo,hi,30,.3)
        O.append((c,x.tolist()))
    return O
if __name__=='__main__':
    sec=float(sys.argv[1]) if len(sys.argv)>1 else 80.;xs=[u[1] for u in json.load(open(F.H+'r1565.json'))];fn=F.C+'r1565-gaia-all.json';old=json.load(open(fn)) if os.path.exists(fn) else []
    way=sys.argv[2] if len(sys.argv)>2 else '';sense=lambda x:F.lean(np.array(x))>90;xs+=[o[1] for o in old[:4]]+[o[1] for o in old if sense(o[1])][:4]
    if way: xs=[x for x in xs if sense(x)==(way=='against')]
    n0=len(old)
    with ProcessPoolExecutor(4) as p: R=old+[o for q in p.map(go,[(n0+i,sec,True,xs,way) for i in range(4)]) for o in q]
    R.sort(key=lambda o:o[0]);U=[]
    for c,x in R:
        if len(U)<12 and all(abs(F.lean(np.array(x))-F.lean(np.array(u[1])))>3 or abs(x[12]-u[1][12])>2 for u in U): U.append((c,x))
    json.dump(R[:60],open(fn,'w'));json.dump(U[:6],open(F.H+'r1565-gaia.json','w'));s=Two();O=[];say=lambda *a:(print(*a),O.append(' '.join(map(str,a))));say(len(R),'starts;',len(GT),'Gaia transits')
    for c,x in U[:6]:
        x=np.array(x);r,k,_=s.gaia(x,True);say(f'P3 {x[12]:.2f} Gaia {r@r:.0f} k {k[1]:.2f} ci {x[11]:+.4f} ci3 {x[16]:+.3f} node {np.degrees(x[17]):.0f} |',F.summary(s,c,x))
    open(F.H+'r1565-gaia-output.txt','w').write('\n'.join(O)+'\n')
