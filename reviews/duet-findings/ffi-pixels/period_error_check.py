# Times 2026 FFI eclipses (mirror symmetry) against tabled ephemerides; compares O-C with |n|*sigma_P. Summary: period-error-check-output.txt
import sys, numpy as np, pandas as pd, concurrent.futures as cf
import os; H=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,H); import ffi_ephemeris_test as T
cov=pd.read_csv(H+'/ffi-coverage.csv'); cov=cov[cov['sample'].astype(str)=='2026']
e=T.ephemerides(); st=pd.read_csv(H+'/ffi-stars.csv',index_col=0)
ids=[r for r in st[(st['sample'].astype(str)=='2026')&st.detected].index if np.isfinite(e.loc[r].Perr)]
def flat(t,f,w): return np.array([f[i]-np.median(f[np.abs(t-t[i])<w/2]) for i in range(len(t))])
def tmid(t,y,c,D,span):
    m=np.abs(t-c)<span+1.2*D; tt,yy=t[m],y[m]; best=None
    for tc in np.arange(c-span,c+span,0.001):
        a=tt-tc; i=np.abs(a)<1.2*D; a,y2=a[i],yy[i]; L,R=a<0,a>0
        if L.sum()<3 or R.sum()<3: continue
        r=np.mean((y2[R]-np.interp(a[R],-a[L][::-1],y2[L][::-1]))**2)
        if best is None or r<best[0]: best=(r,tc)
    return None if best is None else best[1]
def one(rid):
    z=e.loc[rid]; D=float(np.clip(z.primary_duration_h/24 if np.isfinite(z.primary_duration_h) and z.primary_duration_h>0 else 0.1*z.P**(1/3),1/24,1.5))
    out=[]
    for _,x in cov[cov.review_id==rid].iterrows():
        t,f,r,rc=T.cutout(rid,x.sector,x.cam,x.ccd,x.col,x.row); L=T.lightcurve(t,f,r)
        if L is None: continue
        t,y=L; y=flat(t,y,max(1.0,4*D))
        for n in range(int(np.ceil((t.min()-z.t0)/z.P)),int(np.floor((t.max()-z.t0)/z.P))+1):
            c=z.t0+n*z.P; span=min(max(0.15,3*abs(n)*z.Perr),0.25*z.P)
            if not (t.min()+span+D<c<t.max()-span-D): continue
            tc=tmid(t,y,c,D,span)
            if tc is not None: out.append(dict(review_id=rid,tier=z.tier,sector=x.sector,n=n,oc_d=tc-c,sig_pred=abs(n)*z.Perr,P=z.P,Perr=z.Perr,D=D))
    return out
with cf.ProcessPoolExecutor(4) as ex: res=list(ex.map(one,ids))
d=pd.DataFrame([r for x in res for r in x]); d.to_csv(H+'/period-error-check.csv',index=False); print(len(d), d.review_id.nunique())
