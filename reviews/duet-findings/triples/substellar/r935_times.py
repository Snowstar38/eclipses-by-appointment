"""R935's 41 primary times (the fold review's phot.json, sectors 12-103) against Gaia DR4's outer orbit.  The light travel is k times what the pair moves if the photocentre moves with it (k = 1 for a dark third body; a near-twin needs 12-14);
its sign is free, since an astrometric orbit does not tell omega from omega + 180.  DR4's P, e, omega and T_p are fitted within their errors, with a line; each sector shares an error of 0.10 or 0.25 min (spots, clocks).
Run from the repository root:  python3 reviews/duet-findings/triples/substellar/r935_times.py > reviews/duet-findings/triples/substellar/r935-times-output.txt   (under a minute)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import json,numpy as np
from scipy.optimize import minimize
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));d=json.load(open(os.path.join(H,'..','..','..','2026-12-19-dr4-fold-review','stars','84090323','phot.json')));E=[dict(zip(d['events_columns'],e)) for e in d['events']];E=[e for e in E if e['used']==1]
s=np.array([e['sector'] for e in E]);c=np.array([e['cycle'] for e in E],float);t=np.array([e['time_btjd'] for e in E]);f=np.array([e['time_err_d'] for e in E])*1440;oc=(t-d['T0']-c*d['P'])*1440
C0=np.array([1552.862,.605956,136.0233,936.875-409.2042]);SE=np.array([53.2925,.065568,7.445,21.576]);A=.362865/3.41905*np.sin(np.radians(65.399))*8.3168
def shape(t,P,e,w,Tp):
    M=2*np.pi*((t-Tp)/P%1);x=M.copy()
    for _ in range(60): x=x-(x-e*np.sin(x)-M)/(1-e*np.cos(x))
    return (1-e*np.cos(x))*np.sin(2*np.arctan2(np.sqrt(1+e)*np.sin(x/2),np.sqrt(1-e)*np.cos(x/2))+w)
def chi(p,k,W,B):
    if not 0<p[1]<.93: return 1e6
    y=W@(oc-k*A*shape(t,p[0],p[1],np.radians(p[2]),p[3]));z=y-B@np.linalg.lstsq(B,y,rcond=None)[0];return z@z+(((p-C0)/SE)**2).sum()
def best(a):
    k,j=a;W=np.linalg.cholesky(np.linalg.inv(np.diag(f**2)+j*j*(s[:,None]==s[None]))).T;B=W@np.c_[np.ones(len(t)),c];r=np.random.default_rng(0)
    if k==0: return chi(C0,0,W,B)
    return min(minimize(chi,C0+SE*r.normal(size=4)*(i>0),(k,W,B),method='Nelder-Mead',options=dict(maxiter=700,xatol=1e-2,fatol=1e-2)).fun for i in range(5))
if __name__=='__main__':
    for q in sorted(set(s)): m=s==q;w=f[m]**-2;print(f'sector {q}: {m.sum()} primaries, O-C {np.sum(oc[m]*w)/w.sum():+.2f} +- {max(w.sum()**-.5,oc[m].std(ddof=1)/m.sum()**.5):.2f} min')
    ks=[0,-1,1,-2,2,-3,-6,6,-10,10,-13,13]
    with Pool(4) as p: R=p.map(best,[(k,j) for j in(.1,.25) for k in ks],chunksize=1)
    for i,j in enumerate((.1,.25)): print(f'shared error {j} min, {len(t)} times: '+', '.join(f'k {k:+d}: {r:.1f}' for k,r in zip(ks,R[i*len(ks):])))
