"""Dips of any period between 0.38 and 9 d in the light of the two-orbit stars, whatever Gaia's own periods: faint-giants/pairs/bls.py's box search, sector by sector -> blind.parquet in $EDGE (4 min)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,time,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../faint-giants/pairs',H+'../../edge-on']
import bls,search as S
from concurrent.futures import ProcessPoolExecutor
def mask(L,c):
    """leave out the dips already known: c is a list of (P, T0, half width)"""
    O=[]
    for s,t,X in L:
        f=X[1].astype(float).copy();g=np.isfinite(X[1])&np.isfinite(X[0])&(X[0]>0)
        for P,T,h in c: g&=abs((t-T)/P-np.round((t-T)/P))*P>h
        O.append((s,t[g],f[g]))
    return O
def one(a):
    i,L,c=a
    try: r=bls.star((i,mask(sorted(L,key=lambda x:x[0]),c)))
    except Exception as e: return None
    return r
if __name__=='__main__':
    t0=time.time();D=S.load();K={}
    if len(sys.argv)>1:
        e=pd.read_csv(sys.argv[1]);K={int(t):[tuple(x) for x in g[['P','T0','h']].values] for t,g in e.groupby('tic')};D={k:v for k,v in D.items() if k in K}
    with ProcessPoolExecutor(4) as p: R=[x for x in p.map(one,[(k,v[:16],K.get(k,[])) for k,v in D.items()],chunksize=8) if x]
    d=pd.DataFrame(R).rename(columns=dict(source_id='tic'));d.to_parquet(S.W+('blind2.parquet' if K else 'blind.parquet'));print(len(d),time.time()-t0)
