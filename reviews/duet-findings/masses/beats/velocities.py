"""Do the beats of vibrating stars in long eclipsing binaries follow Gaia's velocity orbits, and which of the two stars beats?  velocities-stars.csv: 392 eclipsers of 40 days and more with a velocity orbit in Gaia (K1, K2, e, omega, periastron as BTJD).
For each star the delay that Gaia's orbit asks for, times a factor: 1 if the star Gaia measures vibrates, -K2/K1 if its companion does.
python3 velocities.py -> velocities.csv (downloads QLP light of all, 5 min; 1 min after)"""
import os,sys;os.environ['OMP_NUM_THREADS']='1';D6=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[D6+'../../long-orbits',D6+'../../triples/beats']
import numpy as np,pandas as pd,measure as M,qlp as Q
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
AU=499.004784/86400;SS=np.arange(-4,4.01,.1);EL=pd.read_csv(D6+'velocities-stars.csv').set_index('tic')
def flat(D):
    O={}
    for s,(x,f) in sorted(D.items()):
        x,f=x.astype(float),f.astype(float);k=(f>0)&((s!=85)|(x<3623.4));x,f=x[k],f[k]
        if len(x)<300 or s in(14,15,80): continue
        dt=np.median(np.diff(x));n=max(5,int(.35/dt));y=f/np.median(f);b=pd.Series(y).rolling(n,center=True,min_periods=n//3).median();b=b.rolling(n//2+1,center=True,min_periods=1).mean().to_numpy();y=y/b-1;sd=1.48*np.nanmedian(abs(y));ok=np.isfinite(y)&(abs(y)<6*sd)&(b>np.median(b)-max(4*1.48*np.median(abs(b-np.median(b))),.02))
        if ok.sum()>200 and sd>0: O[s]=(x[ok],y[ok],dt)
    return O
def tau(t,o):
    e,w=o.e,np.radians(o.w);m=2*np.pi*(t-o.Tp)/o.P;E=m+e*np.sin(m)
    for _ in range(40): E-=(E-e*np.sin(E)-m)/(1-e*np.cos(E))
    return o.K1*o.P/365.25*np.sqrt(1-e*e)/29.785*((np.cos(E)-e)*np.sin(w)+np.sqrt(1-e*e)*np.sin(E)*np.cos(w))*AU
def star(t):
    o=EL.loc[t];D={}
    with ThreadPoolExecutor(8) as p:
        for s,r in zip(range(1,99),p.map(lambda s:Q.lc(int(t),s),range(1,99))):
            if r is not None: D[s]=r
    D=flat(D);O=M.modes(D) if len(D)>1 else [];al=[f for f,_ in O];G=np.zeros((4,len(SS)));fs=[];each=[]
    for f,S in O:
        if S<80: continue
        B=[]
        for s,(x,y,dt) in D.items():
            g=[q for q in al if q<.5/dt]
            if f not in g: continue
            n=len(g);b=2*np.pi*np.outer(x,g);A=np.c_[np.cos(b),np.sin(b)];p=np.linalg.lstsq(A,y,rcond=None)[0];r=y-A@p;i=g.index(f);z=r+A[:,[i,n+i]]@p[[i,n+i]];v=r.var()*1.3;e=np.linspace(x[0],x[-1]+1e-6,max(1,int(round(np.ptp(x)/min(7.,max(2.,o.P/10)))))+1)
            for l,h in zip(e[:-1],e[1:]):
                q=(x>=l)&(x<h)
                if q.sum()>60: B.append((x[q].mean(),(z[q]*np.exp(-2j*np.pi*f*(x[q]-3000))).sum()/v,q.sum()/2/v,s))
        if len({b[3] for b in B})<2: continue
        x,C,n=[np.array([b[i] for b in B]) for i in range(3)];q=np.arange(-.015,.015,1/(5*max(np.ptp(x),60)));E=np.exp(-2j*np.pi*np.outer(q,x-3000));g=np.array([(abs((np.exp(2j*np.pi*f*SS[:,None]*tau(x-u*o.P,o))*C)@E.T)**2).max(1)/n.sum() for u in(0,.25,.5,.75)])      # 2 ln L
        if g[0].max()>.8*(abs(C)**2/n/2).sum(): G+=g;fs.append(f);each.append(SS[g[0].argmax()])      # waves steady from sector to sector only
    if not fs: return None
    g=G[0];i=g.argmax();z=SS[g>g[i]-4];return dict(row=o.row,tic=t,P=o.P,e=o.e,K1=o.K1,K2=o.K2,sectors=len(D),waves=len(fs),factor=round(SS[i],1),factor_lo=round(z.min(),1),factor_hi=round(z.max(),1),gain=round(g[i]-g[40],1),gain_quarter_off=round(G[[1,3]].max()-g[40],1),each=' '.join(f'{f:.2f}:{v:.1f}' for f,v in zip(fs,each)))
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex: R=[r for r in ex.map(star,EL.index,chunksize=2) if r]
    d=pd.DataFrame(R).sort_values('gain',ascending=False);d.to_csv(D6+'velocities.csv',index=False);print(len(EL),'stars,',len(d),'with steady waves');print(d.head(12).to_string())
