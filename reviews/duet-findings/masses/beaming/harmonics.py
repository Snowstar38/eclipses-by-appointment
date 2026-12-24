"""Light through the orbit outside eclipse for the rows of masses/companions (companions.csv: ephemeris, T14; sample.csv: K1, sectors), sector by sector:
QLP SAP flux, both eclipses cut out, 1-h medians, each spacecraft orbit its own polynomial (quadratic; straight line where the period is over 6 d), 0.4 and 0.3 d
dropped at its ends, 4-sigma clip; sine and cosine at the orbital period, its half and its third, phase 0 at the primary eclipse. ppm of the mean light.
Also the same fit on shifted periods (x0.83, x1.21: nothing should repeat there) for the noise. Writes harmonics.csv, one line per row and sector.
Run from the repository root:  python3 reviews/duet-findings/masses/beaming/harmonics.py   (network; sectors 1-98 but 80; about 3 min on 4 cores)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys,warnings,numpy as np,pandas as pd
from astropy.io import fits
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__));C=os.path.join(H,'..','companions');sys.path.insert(0,os.path.join(H,'..','..','long-orbits'));import qlp
warnings.filterwarnings('ignore')
D=pd.read_csv(os.path.join(C,'companions.csv'));S=pd.read_csv(os.path.join(C,'sample.csv'));Z=pd.read_csv(os.path.join(C,'secondaries.csv')).set_index('row_id')
D=D.merge(S[['row_id','secs','Tmag','gaia_eccentricity','w']],on='row_id');D=D[(D.P<12)&(D.Tmag<13)].reset_index(drop=True)
D['ph2']=[Z.sec_phase[r] if r in Z.index and Z.sn[r]>5 else .5+2/np.pi*(e*np.cos(np.radians(w)) if w==w else 0) for r,e,w in zip(D.row_id,D.gaia_eccentricity,D.w)]
D['wide']=[0 if (r in Z.index and Z.sn[r]>5) else 1 for r in D.row_id]
def bins(t,f,w=1/24):
    b=np.floor(t/w).astype(int);o=np.argsort(b,kind='stable');b,t,f=b[o],t[o],f[o];i=np.r_[0,np.where(np.diff(b))[0]+1,len(b)]
    k=[(a,c) for a,c in zip(i[:-1],i[1:]) if c-a>=1];return np.array([t[a:c].mean() for a,c in k]),np.array([np.median(f[a:c]) for a,c in k])
def fit(T,Y,O,P,T0,deg):
    a=2*np.pi*(T-T0)/P;X=[np.sin(a),np.cos(a),np.sin(2*a),np.cos(2*a),np.sin(3*a),np.cos(3*a)]
    for o in np.unique(O):
        m=O==o;z=np.zeros(len(T));z[m]=(T[m]-T[m].mean())/6
        X+=[np.where(m,z**k if k else 1.,0) for k in range(deg+1)]
    X=np.column_stack(X);k=np.ones(len(T),bool)
    for _ in range(5):
        c=np.linalg.lstsq(X[k],Y[k],rcond=None)[0];r=Y-X@c;s=1.4826*np.median(np.abs(r[k]));n=np.abs(r)<4*s
        if (n==k).all(): break
        k=n
    cov=np.linalg.pinv(X[k].T@X[k]);return c[:6]*1e6,np.sqrt(np.diag(cov))[:6]*s*1e6,s*1e6,k.sum()
def job(i):
    x=D.loc[i];out=[];w=x.T14_h/24;P=x.P
    for s in map(int,str(x.secs).split()):
        if s==80: continue
        try:
            p=qlp.get(int(x.tic),s)
            if p is None: continue
            d=fits.open(p)[1].data
        except Exception: continue
        q=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);ok=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0);t,f=t[ok],f[ok]
        if len(t)<300: continue
        u=(t-x.T0)/P;m=(np.abs(u-np.round(u))*P>.58*w+.02)&(np.abs(u-x.ph2-np.round(u-x.ph2))*P>.6*w+.02+(.06*x.wide if x.gaia_eccentricity>.03 else 0));t,f=t[m],f[m]
        g=np.r_[0,np.where(np.diff(t)>.8)[0]+1,len(t)];T=[];Y=[];O=[]
        for j,(a,b) in enumerate(zip(g[:-1],g[1:])):
            tt,ff=t[a:b],f[a:b]
            if len(tt)<50: continue
            k=(tt>tt[0]+.4)&(tt<tt[-1]-.3)
            if k.sum()<50 or np.ptp(tt[k])<max(4,.7*P): continue
            tt,ff=bins(tt[k],ff[k]);T.append(tt);Y.append(ff/np.median(ff)-1);O.append(np.full(len(tt),j))
        if not T: continue
        T,Y,O=map(np.concatenate,(T,Y,O))
        if len(T)<100: continue
        deg=1 if P>6 else 2;c,e,sd,n=fit(T,Y,O,P,x.T0,deg)
        r=dict(row_id=x.row_id,sector=s,n=n,rms=sd,s1=c[0],c1=c[1],s2=c[2],c2=c[3],s3=c[4],c3=c[5],e1=e[0])
        for q,nm in((.83,'a'),(1.21,'b')): z=fit(T,Y,O,P*q,x.T0,deg)[0];r['s1'+nm]=z[0];r['c1'+nm]=z[1]
        out.append(r)
    return out
if __name__=='__main__':
    J=[(int(t),s) for t,a in zip(D.tic,D.secs) if a==a for s in map(int,str(a).split()) if s!=80];print(len(D),'rows',len(J),'files',flush=True)
    with ThreadPoolExecutor(60) as p: list(p.map(lambda a:qlp.get(*a),J))
    with Pool(4) as p: z=pd.DataFrame([o for L in p.map(job,range(len(D)),chunksize=8) for o in L])
    z.round(1).to_csv(os.path.join(H,'harmonics.csv'),index=False,lineterminator='\n');print(len(z),'row-sectors',z.row_id.nunique(),'rows')
