"""Geometry of the pairs from their own eclipses: two limb-darkened spheres on a circular orbit, third light from the TIC contamination ratio, fitted to the folded
QLP eclipses (R1/a, R2/R1, chord, surface-brightness ratio). Rows with a host over 5,900 K and a second eclipse over 5 sigma. Writes geometry.csv.
Run from the repository root:  python3 reviews/duet-findings/masses/albedo/geometry.py   (after measure.py, whose light curves it reads from the cache; 2 min on 4 cores)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys,warnings,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H]
from astropy.io import fits;from multiprocessing import Pool;from scipy.optimize import least_squares
import refl;from table import table
sb=refl.sb;lT,lS=refl.lT,refl.lS;g=table().set_index('row_id');s=g
import glob
def fold(r):
    P,T0=s.P[r],s['T0'][r];w=g.w[r];tic=int(s.tic[r]);T=[];F=[]
    for p in sorted(glob.glob(os.path.expanduser(f'~/.cache/long-orbits-qlp/{tic:016d}_*'))):
        d=fits.open(p)[1].data;q=d['QUALITY'];t=d['TIME'];f=d['SAP_FLUX'].astype(float);ok=np.isfinite(t)&np.isfinite(f)&((q&~4096)==0);t,f=t[ok],f[ok];dt=np.median(np.diff(t))
        for ph in(0,.5):
            for k in range(int((t[0]-T0)/P)-1,int((t[-1]-T0)/P)+2):
                z=t-T0-(k+ph)*P;m=np.abs(z)<1.15*w+.03;o=m&(np.abs(z)>.62*w)
                if ((z<0)&o).sum()<3 or ((z>0)&o).sum()<3 or m.sum()<8: continue
                T.append(np.c_[z[m],np.full(m.sum(),ph),np.full(m.sum(),dt)]);F.append(f[m]/np.polyval(np.polyfit(z[o],f[o],2 if o.sum()>12 else 1),z[m]))
    T=np.concatenate(T);F=np.concatenate(F);out=[]
    for ph in(0,.5):
        k=T[:,1]==ph;x=T[k,0];y=F[k];b=np.linspace(-1.15*w-.03,1.15*w+.03,56);i=np.digitize(x,b)
        for u in range(1,56):
            m=i==u
            if m.sum()>=4: md=np.median(y[m]);out.append((np.mean(x[m]),ph,md,max(1.2533*1.4826*np.median(np.abs(y[m]-md))/m.sum()**.5,5e-5)))
    return np.array(out),np.median(T[:,2])
rr=(np.arange(120)+.5)/120
def occ(k,z,u):
    """light lost by a unit disc (total 1) behind a disc of radius k at distance z, linear limb darkening"""
    I=(1-u*(1-np.sqrt(1-rr**2)))/(1-u/3)*2*rr/120;z=np.maximum(np.abs(z),1e-6)[:,None]
    c=np.clip((z**2+rr**2-k*k)/(2*z*rr),-1,1);return (I*np.arccos(c)).sum(1)/np.pi
def model(p,D,P,ex,L3,u1,u2):
    r1,k,b,J=p[:4];ci=b*r1;t=D[:,0][:,None]+np.linspace(-.5,.5,5)*ex;th=2*np.pi*(t-np.where(D[:,1]==0,p[4],p[5])[:,None])/P
    z=np.sqrt(np.sin(th)**2+(ci*np.cos(th))**2)/r1;l=k*k*J;n=z.shape
    lo=np.where(D[:,1][:,None]==0,occ(k,z.ravel(),u1).reshape(n),l*occ(1/k,(z/k).ravel(),u2).reshape(n)).mean(1)
    return 1-lo/(1+l)/(1+L3)
def job(r):
    try:
        D,ex=fold(r);P=s.P[r];w=g.w[r];L3=g.contratio.fillna(.05)[r];T1=g.Teff[r];d1,d2=g.d1[r],g.d2[r];u1=np.interp(T1,[5000,6500,8000,12000],[.42,.3,.25,.18]);best=None
        for k0 in(.2,.45,.8,1.2):
            for b0 in(.2,.7,1.05):
                r10=np.clip(np.pi*w/P/(1+k0)*.95,.05,.42);J0=np.clip(d2/d1,.05,1.2)
                def res(p,full=False):
                    q=model(p,D,P,ex,L3,u1,u1);o=(np.abs(D[:,0])>.62*w)
                    q=q/np.where(D[:,1]==0,np.median(q[o&(D[:,1]==0)]),np.median(q[o&(D[:,1]==.5)]))
                    return (D[:,2]-q)/np.hypot(D[:,3],2e-4)
                f=least_squares(res,[r10,k0,b0,J0,.002,.002],bounds=([.02,.05,0,.01,-.05,-.05],[.5,3.,1.6,3,.05,.05]),x_scale=[.02,.1,.1,.1,.005,.005],loss='soft_l1',max_nfev=80,diff_step=.004)
                if best is None or f.cost<best.cost: best=f
        c=np.linalg.pinv(best.jac.T@best.jac);ch=2*best.cost/(len(D)-6);e=np.sqrt(np.diag(c)*max(ch,1));r1,k,b,J=best.x[:4]
        T2=np.exp(np.interp(np.log(J*sb(T1)),lS[np.argsort(lS)],lT[np.argsort(lS)]));
        return dict(row_id=r,T1=T1,T2=T2,r1=r1,r1_e=e[0],k=k,k_e=e[1],b=b,b_e=e[2],J=J,chi=ch,c1=g.c1[r],c1_e=g.c1_e[r],s1=g.s1[r],c2=g.c2[r],c3=g.c3[r],s3=g.s3[r],rms=g.rms[r],n=g.n[r],L3=L3,ell=.6*g.c3[r],P=P)
    except Exception as x: return dict(row_id=r,err=repr(x)[:80])
if __name__=='__main__':
    q=g[(g.d2/g.d1>.02)&(g.d1>.004)&(g.d2>8e-4)&(g.d2/g.d2_e>5)&(g.Teff>5900)]
    with Pool(4) as p: z=pd.DataFrame(p.map(job,list(q.index),chunksize=1))
    z=z[z.k.notna()];z.drop(columns='err',errors='ignore').round(6).to_csv(os.path.join(H,'geometry.csv'),index=False,lineterminator='\n');print(len(z),'rows fitted')
