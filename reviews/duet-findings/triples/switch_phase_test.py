"""Does the outer orbit have to be at Gaia's phase?  A row with a Gaia DR4 outer orbit in switch_photodyn.py is refitted (times, depths, empty seasons) with Gaia's passage moved by whole eighths of the period, everything else as published.
Run from the repository root:  python3 reviews/duet-findings/triples/switch_phase_test.py R776 [starts] [steps of the shift]   (about 2 min per four shifts on 4 cores)"""
import os,sys,math;os.environ['GAIA']='1'
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import numpy as np,switch_photodyn as S
from multiprocessing import Pool
def go(a):
    r,k,seed=a;S.G3[r]=dict(BASE[r]);S.G3[r]['Tp']+=k/8*BASE[r]['P'];S.setup(r);n=(S.EV[:,0]!=0)|(np.arange(len(S.EV))%3==0);S.EV=S.EV[n];st=S.setup;S.setup=lambda q:None
    try: c,x=S.dr4((r,seed))
    finally: S.setup=st
    p=S.prior(np.array(x));return k,c,float((p**2).sum()),x[5],S.tilt(x)
BASE={k:dict(v) for k,v in S.G3.items()}
if __name__=='__main__':
    r=sys.argv[1];n=int(sys.argv[2]) if len(sys.argv)>2 else 6;K=[int(k) for k in sys.argv[3].split(',')] if len(sys.argv)>3 else range(8)
    with Pool(4) as p: Q=p.map(go,[(r,k,i) for i in range(n) for k in K],chunksize=1)
    for k in K: b=min((q for q in Q if q[0]==k),key=lambda q:q[1]);print(r,'Gaia passage moved by %d/8 of the period: best chi2 %.1f of %d starts (priors %.1f of it), outer period %.2f d, tilt %.0f deg'%(k,b[1],n,*b[2:]),flush=True)
