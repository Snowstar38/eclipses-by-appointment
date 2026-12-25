"""R1296 (TIC 282651115, 7.883632 d): is the third body of Gaia DR4's 759-d orbit dark (0.07 Msun) or a near-twin of the bright star?  Eclipse times from the full-frame cubes of TESS sectors 14, 15, 41 and 55 (cube clock, no QLP time) and from QLP (clocks corrected),
one eclipse shape for every event, quadratic baselines, each sector sharing 0.2 min more; then DR4's light travel times k, with P, e, omega, T_p free within DR4's errors.  k 1 is a dark body, k the negative of (a12 of the twin over DR4's photocentre) a near-twin;
the omega branch is free (Gaia's astrometry leaves it open), so both signs are scanned.
Run from the repository root:  python3 reviews/duet-findings/triples/substellar/r1296_times.py > reviews/duet-findings/triples/substellar/r1296-times-output.txt   (network, under a minute; writes r1296-times.csv)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd
from scipy.optimize import least_squares,minimize
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));D=os.path.join(H,'..','..')+'/';sys.path[:0]=[D+'timing',D+'long-orbits'];_a,sys.argv=sys.argv,['x']
import qlp,cube_retime as CR
from time_offsets import correction_min
sys.argv=_a;TIC,RA,DE=282651115,312.21622,27.417571;P,T0=7.883632,2170.999292;SEC=(14,15,41,55)
C0=np.array([758.8249,.470724,60.358,936.875-102.86998]);SE=np.array([16.7608,.24068,19.961,39.048]);PLX=1.360578;A0,EA=.1211046/PLX,.0232699/PLX;SI=np.sin(np.radians(110.766))*8.3168
def shp(x,dt,T,q,u):
    n=max(1,int(round(dt/.0023)));return sum(np.clip((T/2-np.abs(x+((i+.5)/n-.5)*dt))/(T/2*(1-q)),0,1)**(1+u) for i in range(n))/n
def load(a):
    s,k=a;r=CR.cube_lc(s,RA,DE) if k=='cube' else qlp.lc(TIC,s);return None if r is None else (s,np.asarray(r[0]),np.asarray(r[1]))
def times(L,cor):
    W=[]
    for s,t,f in L:
        dt=np.median(np.diff(t));off=correction_min(np.array([s]),np.array([t.mean()]),RA,DE,tic=str(TIC))[0]/1440 if cor else 0;t=t-off
        for c in range(int((t[0]-T0)//P),int((t[-1]-T0)//P)+2):
            m=T0+c*P;k=np.abs(t-m)<.3;d=t[k]-m
            if (np.abs(d)<.07).sum()<.14/dt*.8 or (d<-.08).sum()<4 or (d>.08).sum()<4: continue
            y=f[k]/np.median(f[k]);W.append((s,c,d,y,dt,1.4826*np.median(np.abs(np.diff(y)-np.median(np.diff(y))))/1.414))
    def res(p,full=0):
        O=[]
        for i,(s,c,x,y,dt,sg) in enumerate(W): A=np.c_[np.ones(len(x)),x,x*x,-shp(x-p[3+i],dt,*p[:3])];O.append((y-A@np.linalg.lstsq(A,y,rcond=None)[0])/sg)
        return O if full else np.concatenate(O)
    N=len(W);f=min((least_squares(res,[.118,.1,.3]+[d]*N,bounds=([.05,0,0]+[-.1]*N,[.25,.9,3]+[.1]*N),x_scale=[.02,.1,.2]+[.003]*N,loss='soft_l1',diff_step=1e-3) for d in(0,.01,-.01)),key=lambda z:z.cost)
    C=np.linalg.pinv(f.jac.T@f.jac);O=res(f.x,1);return [(s,c,T0+c*P+f.x[3+i],C[3+i,3+i]**.5*max(1,np.std(O[i]))*1440) for i,(s,c,*_) in enumerate(W)]
def shape(t,p):
    P2,e,w,Tp=p;w=np.radians(w);M=2*np.pi*((t-Tp)/P2%1);x=M.copy()
    for _ in range(60): x=x-(x-e*np.sin(x)-M)/(1-e*np.cos(x))
    return (1-e*np.cos(x))*np.sin(2*np.arctan2(np.sqrt(1+e)*np.sin(x/2),np.sqrt(1-e)*np.cos(x/2))+w)
def best(a):
    E,k=a;s=E[:,0];c=E[:,1];W=np.linalg.cholesky(np.linalg.inv(np.diag(E[:,3]**2)+.04*(s[:,None]==s[None]))).T;B=W@np.c_[np.ones(len(c)),c];y=(E[:,2]-T0-c*P)*1440
    def f(p):
        if not 0<=p[1]<.9: return 1e6
        v=W@(y-k*A0*SI*shape(E[:,2],p));z=v-B@np.linalg.lstsq(B,v,rcond=None)[0];return z@z+(((p-C0)/SE)**2).sum()
    g=np.random.default_rng(1);z=min((minimize(f,C0+SE*g.normal(size=4)*(i>0),method='Nelder-Mead',options=dict(maxiter=700)) for i in range(8)),key=lambda q:q.fun);return z.fun,((z.x-C0)/SE).round(1)
if __name__=='__main__':
    KS=(0,1,2,3,5,7,9.4,12,-1,-2,-3,-5,-7,-9.4,-12);out=[]
    with Pool(4) as p:
        for kind in('cube','QLP'):
            L=[x for x in p.map(load,[(s,kind) for s in SEC],chunksize=1) if x is not None];E=np.array(times(L,kind=='QLP'));co=np.polyfit(E[:,1],E[:,2],1,w=1/E[:,3]);print(f'{kind}: {len(E)} eclipses')
            for x in E: o=(x[2]-np.polyval(co,x[1]))*1440;print(f'  s{int(x[0])} {x[2]:.4f} {o:+.2f} +- {x[3]:.2f} min');out.append([kind,int(x[0]),int(x[1]),x[2],x[3],o])
            for k,(c,q) in zip(KS,p.map(best,[(E,k) for k in KS],chunksize=1)): print(f'   k {k:+.1f}: chi2 {c:.1f}; pulls {q}')
    pd.DataFrame(out,columns='light,sector,cycle,btjd,err_min,oc_line_min'.split(',')).round(5).to_csv(os.path.join(H,'r1296-times.csv'),index=False,lineterminator='\n')
