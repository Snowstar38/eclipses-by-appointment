"""Control: the same harmonics on hot Jupiters whose TESS phase curves are published (cosine semi-amplitudes from Wong et al. 2020, arXiv 2003.06407, and 1910.01607 for KELT-9).
Run from the repository root:  python3 reviews/duet-findings/masses/albedo/control.py > reviews/duet-findings/masses/albedo/control-output.txt   (network; seconds)"""
import os
import sys,warnings,numpy as np;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(H,'..','beaming')]
import harmonics as M;from concurrent.futures import ThreadPoolExecutor;from astropy.io import fits
L=[('WASP-18',100100827,.94145299,'181.7 +- 8'),('WASP-121',22529346,1.2749255,'214 +- 26'),('KELT-9',16740101,1.4811235,'283 +- 8'),('WASP-19',35516889,.78883885,'311 +- 57'),('WASP-100',38846515,2.849375,'48.5 +- 6')]
J=[(t,s) for _,t,_,_ in L for s in range(1,99) if s!=80]
def g(a):
    try: return a,M.qlp.get(*a)
    except Exception: return a,None
with ThreadPoolExecutor(60) as p: F=dict(p.map(g,J))
for n,t,P,A in L:
    O=[]
    for s in range(1,99):
        f=F.get((t,s))
        if not f: continue
        d=fits.open(f)[1].data;q=d['QUALITY'];x=d['TIME'];y=d['SAP_FLUX'].astype(float);ok=np.isfinite(x)&np.isfinite(y)&((q&~4096)==0);x,y=x[ok],y[ok]
        if len(x)<300: continue
        O.append((s,x,y))
    if not O: print(n,'none');continue
    # epoch per sector
    R=[]
    for s,x,y in O:
        g_=np.r_[0,np.where(np.diff(x)>.8)[0]+1,len(x)];T=[];Y=[];K=[]
        for j,(a,b) in enumerate(zip(g_[:-1],g_[1:])):
            u=(x[a:b]>x[a]+.4)&(x[a:b]<x[b-1]-.3)
            if u.sum()>50 and np.ptp(x[a:b][u])>4:
                tt=x[a:b][u];ff=y[a:b][u];import pandas as pd
                T.append(tt);Y.append(ff/np.median(ff));K.append(np.full(len(tt),j))
        if not T: continue
        T,Y,K=map(np.concatenate,(T,Y,K));res=[]
        z=Y-pd.Series(Y).rolling(int(1.5*P/np.median(np.diff(T))),center=True,min_periods=5).median().values
        for f0 in np.arange(0,1,.01):
            u=(T/P-f0+.5)%1-.5;res.append(np.mean(z[np.abs(u)*P<.04])) 
        T0=P*(np.argmin(res)*.01);u=(T-T0)/P;w=.13
        m=(np.abs(u-np.round(u))*P>.6*w+.02)&(np.abs(u-.5-np.round(u-.5))*P>.6*w+.02)
        c,e,sd,nn=M.fit(T[m],Y[m]-1,K[m],P,T0,2);R.append(c)
    R=np.array(R);print(n,len(R),'sectors: c1',R[:,1].mean().round(),'+-',(R[:,1].std(ddof=1)/len(R)**.5).round() if len(R)>1 else '','ppm, published size',A,'| s1',R[:,0].mean().round(),'c2',R[:,3].mean().round())
