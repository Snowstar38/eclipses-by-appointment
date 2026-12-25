"""Step 3. Dips of every star brighter than T 13.5.  Run: python3 step3_dips.py  (8 min, 46,000 light curves, network)"""
import os;H=os.path.dirname(os.path.abspath(__file__));K=os.path.expanduser('~/.cache/duet-clusters');os.makedirs(K,exist_ok=True)
import sys,pickle,pandas as pd,numpy as np,time,light as bls
from multiprocessing import Pool
from tess_stars2px import tess_stars2px_function_entry as X
def secs(a):
    r=X(0,a[1],a[2]);return a[0],sorted({int(s) for s in r[3] if 1<=s<=98 and s not in()})
if __name__=='__main__':
    m=pd.read_csv(K+'/sel-tic.csv');m=m[m.Tmag<13.5].drop_duplicates('tic');t0=time.time()
    with Pool(4) as p: S=p.map(secs,m[['tic','RA_ICRS','DE_ICRS']].itertuples(index=False,name=None),chunksize=20)
    S=[x for x in S if x[1]];print(len(m),'stars',sum(len(x[1]) for x in S),'star-sectors',round(time.time()-t0),flush=True);out=open(K+'/ev_0.pkl','wb')
    with Pool(12) as p:
        for i,r in enumerate(p.imap_unordered(bls.star,S,chunksize=2)):
            pickle.dump(r,out)
            if i%200==0: print(i,round(time.time()-t0),flush=True)
