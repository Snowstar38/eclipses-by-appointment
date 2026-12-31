"""A second, plainer reading of the same cutouts: the deepest point near each due eclipse against the light on both sides, only where the middle is well covered -> raw.csv (sector:ppt).   python3 raw.py   (3 min)
history.py lets gaps beside slow eclipses pass for change; census.py asks both."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd,history as Y
from depth import q,H
from multiprocessing import Pool
def one(r):
    P,T0,T=q.Puse[r],q['T0'][r],q['T14'][r];T=T if T==T else 2.4*P**.33;h=T/48;O=[]
    L=Y.sect(r);F=np.median([np.median(f) for _,t,f,_ in L])
    for s,t,f,_ in L:
        n0=np.ceil((t[0]-T0)/P);v=[]
        for k in np.arange(n0,n0+30):
            d=t-T0-k*P
            if T0+k*P>t[-1]: break
            near=abs(d)<max(1.6*h,.15)+.12;o=(abs(d)>1.5*h+.12)&(abs(d)<4*h+.5)
            if (abs(d)<.6*h).sum()<.8*1.2*h*144*(1 if np.median(np.diff(t))<.012 else .333) or o.sum()<8: continue
            w=max(.4*h,.03);g=np.arange(-max(.6*h,.1),max(.6*h,.1)+1e-9,.02);m=[np.mean(f[abs(d-u)<w]) for u in g if (abs(d-u)<w).sum()>=2]
            if m: v.append(1e3*(np.median(f[o])-min(m))/F)
        if v: O.append(f'{s}:{np.median(v):.0f}')
    return r,' '.join(O)
if __name__=='__main__':
    with Pool(4) as p: pd.DataFrame(p.map(one,open(H+'candidates.txt').read().split(),chunksize=1),columns=['row','raw']).to_csv(H+'raw.csv',index=False)
