"""How often noise makes a comb: each giant's spectrum replaced by structureless noise of the same resolution and number of stretches (five draws each), through dnu.py's search.
Run from the repository root:  python3 reviews/duet-findings/masses/oscillations/null.py > reviews/duet-findings/masses/oscillations/null-output.txt   (1.5 min on 4 cores)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import pickle,numpy as np,pandas as pd,dnu,osc
from multiprocessing import Pool
R=pickle.load(open(os.path.join(osc.K,'giants-dnu.pkl'),'rb'))
def go(a):
    x,seed=a;nm,ns,span=x[1],x[8],x[9];rng=np.random.default_rng(seed);sg=.66*nm**.88/2.355;df=11.574/max(span,24)
    g=np.arange(0,290,df);n=rng.gamma(ns,1/ns,len(g));S=np.interp(dnu.F,g,n)
    keep=dnu.longspec;dnu.longspec=lambda L,mk,f:(S,ns,span)
    r=dnu.dnu(None,None,nm);dnu.longspec=keep;return x[0],r[3],r[4]
if __name__=='__main__':
    with Pool(4) as p: r=p.map(go,[(x,i*1000+x[0]%997) for x in R for i in range(5)],chunksize=2)
    n=pd.DataFrame(r,columns='tic contrast sig'.split());d=pd.read_csv(os.path.join(osc.H,'giants-dnu.csv'));print(len(n),'combs fitted to structureless humps')
    for v in(1.2,1.3,1.5,1.7,2): print('  contrast over %.1f: %.3f of them, %d of the %d giants'%(v,(n.contrast>v).mean(),(d.contrast>v).sum(),len(d)))
