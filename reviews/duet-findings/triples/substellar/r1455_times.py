"""R1455 (TIC 267358000, two near-equal K dwarfs, 15.8127 d): both eclipses' times on TESS (QLP, sectors 1-95) against Gaia DR4's outer orbit, and the third body's mass.
Every whole eclipse has its own mid-time (one shape a kind, quadratic baselines; QLP clocks corrected); primaries and secondaries share a period and have their own epochs, and each sector shares an error of 0.10 min.
DR4's P, e, omega and T_p enter with their errors.  k is the pair's light travel over what DR4's photocentre orbit gives (1 for a dark third body, less than 0).  Then a sampler with k free, and with the third body dark (DR4's a0 with its error).
Run from the repository root:  python3 reviews/duet-findings/triples/substellar/r1455_times.py > reviews/duet-findings/triples/substellar/r1455-times-output.txt   (network, emcee; under a minute; writes r1455-times.csv)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np,pandas as pd,emcee
from scipy.optimize import least_squares,minimize
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(H,'..','..','timing'),os.path.join(H,'..','..','long-orbits')]
import qlp
from time_offsets import correction_min
TIC,RA,DE=267358000,8.429042,-73.411167;P,T0=15.812689,2791.7808;PH={'P':0.,'S':.4955};SEC=(1,27,28,67,68,94,95)
C0=np.array([2759.06,.31915,39.49,936.875+373.4817]);SE=np.array([674.01,.1174,19.27,92.2]);A0,EA=.653302/3.137725,.113873/3.137725;SI=np.sin(np.radians(91.232))*8.3168
def shp(x,dt,T,q,u):
    n=max(1,int(round(dt/.0023)));return sum(np.clip((T/2-np.abs(x+((i+.5)/n-.5)*dt))/(T/2*(1-q)),0,1)**(1+u) for i in range(n))/n
def times(kind):
    W=[]
    for s,(t,f) in L.items():
        dt=np.median(np.diff(t))
        for c in range(-110,90):
            m=T0+(c+PH[kind])*P;k=np.abs(t-m)<.3;d=t[k]-m
            if (np.abs(d)<.09).sum()<.18/dt*.85 or (d<-.11).sum()<4 or (d>.11).sum()<4: continue
            W.append((s,c,d,f[k]/np.median(f[k]),dt))
    def res(p,full=0):
        O=[]
        for i,(s,c,x,y,dt) in enumerate(W): A=np.c_[np.ones(len(x)),x,x*x,-shp(x-p[3+i],dt,*p[:3])];O.append((y-A@np.linalg.lstsq(A,y,rcond=None)[0])/.0012)
        return O if full else np.concatenate(O)
    N=len(W);f=min((least_squares(res,[T,.1,.3]+[d]*N,bounds=([.05,0,0]+[-.15]*N,[.4,.9,3]+[.15]*N),x_scale=[.02,.1,.2]+[.003]*N,loss='soft_l1',diff_step=1e-3) for T in(.14,.2) for d in(0,.03,-.03)),key=lambda z:z.cost)
    C=np.linalg.pinv(f.jac.T@f.jac);O=res(f.x,1);return [(kind,s,c,T0+(c+PH[kind])*P+f.x[3+i]-correction_min(np.array([s]),np.array([T0+c*P]),RA,DE,tic=str(TIC))[0]/1440,C[3+i,3+i]**.5*np.std(O[i])*1440) for i,(s,c,*_) in enumerate(W)]
def shape(t,p):
    P2,e,w,Tp=p;w=np.radians(w);M=2*np.pi*((t-Tp)/P2%1);x=M.copy()
    for _ in range(60): x=x-(x-e*np.sin(x)-M)/(1-e*np.cos(x))
    return (1-e*np.cos(x))*np.sin(2*np.arctan2(np.sqrt(1+e)*np.sin(x/2),np.sqrt(1-e)*np.cos(x/2))+w)
def chi(p,a12,prior=1.):                                   # a12 in au (signed)
    if not 0<=p[1]<.9 or p[0]<200: return 1e7
    y=W_@(D.min_.values-a12*SI*shape(D.btjd.values,p));B=W_@B_;z=y-B@np.linalg.lstsq(B,y,rcond=None)[0];return z@z+prior*(((p-C0)/SE)**2).sum()
def best(k):
    r=np.random.default_rng(1);return min((minimize(chi,C0+SE*r.normal(size=4)*(i>0),(k*A0,),method='Nelder-Mead',options=dict(maxiter=900,xatol=1e-2,fatol=1e-2)) for i in range(10)),key=lambda z:z.fun)
def lnp(q,dark):
    if not .01<q[4]<5: return -np.inf
    c=chi(q[:4],q[4]);return -np.inf if c>1e6 else -.5*c-(.5*((q[4]-A0)/EA)**2 if dark else np.log(q[4]))
L={s:qlp.lc(TIC,s) for s in SEC}
D=pd.DataFrame(times('P')+times('S'),columns='kind sector cycle btjd err_min'.split());c=D.cycle.values.astype(float);B_=np.c_[D.kind=='P',D.kind=='S',c].astype(float)
D['min_']=(D.btjd-T0-(c+D.kind.map(PH))*P)*1440;s=D.sector.values;W_=np.linalg.cholesky(np.linalg.inv(np.diag(D.err_min.values**2)+.01*(s[:,None]==s[None]))).T
if __name__=='__main__':
    co=np.linalg.lstsq(W_@B_,W_@D.min_.values,rcond=None)[0];D['oc_line_min']=D.min_-B_@co;print(f'{len(D)} eclipses; a line with one period: chi2 {chi(C0,0,0):.1f} for {len(D)-3}')
    for x in D.sort_values('btjd').itertuples(): print(f'  {x.kind} s{x.sector} {x.btjd:.4f} {x.oc_line_min:+.2f} +- {x.err_min:.2f} min')
    ks=(.5,.75,1,1.25,1.5,2,3,5,8,-1,-1.5,-3)
    with Pool(4) as p:
        for k,r in zip(ks,p.map(best,ks,chunksize=1)): print(f'k {k:+.2f}: chi2 {r.fun:.1f} (DR4 terms in), P2 {r.x[0]:.0f} e2 {r.x[1]:.2f} omega {r.x[2]:.0f} Tp {r.x[3]:.0f}; pulls',((r.x-C0)/SE).round(1))
        rng=np.random.default_rng(3)
        for dark in(0,1):
            S=emcee.EnsembleSampler(24,5,lnp,args=(dark,),pool=p);S.run_mcmc(np.c_[C0+SE*rng.normal(size=(24,4))*.2,np.abs(rng.normal(.27,.03,24))],3000,skip_initial_state_check=True);x=S.get_chain(discard=1000,thin=10,flat=True);M=rng.normal(1.76,.08,len(x));m=np.full(len(x),.1)
            for _ in range(80): m=((x[:,4]**3/(x[:,0]/365.25)**2)*(M+m)**2)**(1/3)
            print('third body dark, DR4 a0 in:' if dark else 'size of the pair\'s orbit from the times alone:',f'tau {S.get_autocorr_time(quiet=True).max():.0f}; '+', '.join(f'{n} {np.median(v):.3g} ({np.percentile(v,16):.3g}-{np.percentile(v,84):.3g}; 95% {np.percentile(v,2.5):.3g}-{np.percentile(v,97.5):.3g})' for n,v in(('P2',x[:,0]),('e2',x[:,1]),('omega',x[:,2]),('a12 au',x[:,4]),('m3 Msun',m))),f'; P(m3 < 0.075) {(m<.075).mean():.3f}')
    D.drop(columns='min_').round(5).to_csv(os.path.join(H,'r1455-times.csv'),index=False,lineterminator='\n')
