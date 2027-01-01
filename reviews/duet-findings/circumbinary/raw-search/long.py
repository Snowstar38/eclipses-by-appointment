"""Dips of a day to five days in every catalogue star's raw light: its own eclipses cut and folded light taken off, then ../../edge-on/long-eclipses/longfit.py's whole-sector fit.
python3 long.py lc C0.csv (sectors 99-111, 1 min); python3 long.py lc1 C1.csv (1-98, 3 min), after light.py; then long_pick.py"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,glob,numpy as np,pandas as pd,warnings
from multiprocessing import Pool
warnings.filterwarnings('ignore')
C=os.path.expanduser(os.environ.get('MINE','~/.cache/duet-longlight/'));B=os.path.expanduser(os.environ.get('ALSO','~/.cache/duet-giantlight/'))
yy,xx=np.mgrid[:7,:7];W=(16,24,36,54,80,120)
def light(f,xy):
    r=np.hypot(xx-xy[0],yy-xy[1]);m=np.median(f,2);far=(r>2.7)&(m<=np.percentile(m[r>2.7],35));bg=np.median(f[far],0);g=f-bg;return g[r<=1.6].sum(0),g[r<=2.6].sum(0),bg,g
def sets(fn):
    b=os.path.basename(fn);L=[]
    for d in(C,B):
        p=d+os.path.basename(os.path.dirname(fn))+'/'+b
        if os.path.exists(p): L.append((d==C,np.load(p)))
    return L
def curves(Z):
    O={}
    for r in Z.files:
        if '|' in r or r in('t','cr'): continue
        a,b,bg,g=light(Z[r].astype(float),Z[r+'|xy']);m=np.median(a)
        if m>100: O[r]=(a/m,b/np.median(b),bg/m)
    return O
MODE="long"
def rstd(x): return 1.4826*np.median(np.abs(x-np.median(x)))
def drifts(t,Cv,n=4):
    """principal drifts of the CCD's quiet stars"""
    Y=np.array([v[0] for v in Cv.values()])
    if len(Y)<12: return np.ones((0,len(t))),None,np.ones(len(t),bool)
    bg=np.median([v[2]-np.median(v[2]) for v in Cv.values()],0);Y=Y-np.median(Y,1)[:,None];s=np.array([rstd(y) for y in Y]);hf=np.array([rstd(np.diff(y))/1.41 for y in Y])
    k=(s<np.percentile(s,60));Y=Y[k]/s[k][:,None];med=np.median(np.abs(Y),0);ok=med<6*np.median(med);Y=np.clip(Y,-5,5)
    U,S,V=np.linalg.svd(Y[:,ok],full_matrices=False);P=np.zeros((n,len(t)));P[:,ok]=V[:n];return P,S[:n]**2/(S**2).sum(),ok
def trap(t,tc,w,ing=.18):
    x=np.abs(t-tc)/(w/48);return np.clip((1+ing-x)/(2*ing),0,1)   # half-depth length w
def basis(t,P,ok):
    """everything that one CCD's stars share: the nuisance frame and the templates with it taken out"""
    u=(t-t.mean())/(t[-1]-t[0])*2;A=np.c_[np.ones(len(t)),u,u*u,P.T][ok];T=t[ok];Q=np.linalg.qr(A)[0];g=np.arange(t[0]-.5,t[-1]+.5,.15);R=[]
    for w in W:
        X=trap(T[None],g[:,None],w);n=(X>.5).sum(1);k=n>.45*2*w;X=X[k];XX=X-(X@Q)@Q.T;v=(XX**2).sum(1);tot=((X-X.mean(1)[:,None])**2).sum(1);j=(v>.12*tot)&(v>3);R.append((np.full(j.sum(),w),g[k][j],n[k][j]/(2*w),v[j],XX[j].astype('f4')))
    w,c,cov,v=[np.concatenate([r[i] for r in R]) for i in range(4)];return T,Q,w,c,cov,v,np.concatenate([r[4] for r in R])
def mend(y):
    """lone bad points put on the running median"""
    z=np.lib.stride_tricks.sliding_window_view(np.pad(y,3,mode='edge'),7);m=np.median(z,1);h=rstd(np.diff(y))/1.41+1e-6;return np.where(np.abs(y-m)>6*h,m,y)
def best(y,Bs,sign=1):
    T,Q,w,c,cov,v,XX=Bs;yr=y-Q@(Q.T@y);d=-(XX@yr)/v;s=np.where(d*sign>0,d*d*v,0)
    if not len(s) or s.max()<=0: return None
    i=s.argmax();res=yr+d[i]*XX[i];k=np.floor((T-T[0])/.33).astype(int);n=np.bincount(k);m=np.bincount(k,res)[n>7]/n[n>7];red=rstd(m)*4.;white=rstd(res);e=max(red,white)/np.sqrt(v[i])
    return dict(i=i,t=c[i],w=w[i],ppt=d[i]*1e3,sn=d[i]/e*sign,cov=cov[i],share=s[i]/(yr**2).sum(),red=red*1e3,white=white*1e3)
def at(y,Bs,i): T,Q,w,c,cov,v,XX=Bs;yr=y-Q@(Q.T@y);return -(XX[i]@yr)/v[i]*1e3

H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H+'../../'+x for x in('circumbinary/raw-search','triples/tipping','ffi-pixels','novelty')]
import dips as DD
q=DD.q
def one(fn):
    Z=np.load(fn);t=Z['t'];O=[];Cv={};s=int(os.path.basename(fn).split('-')[0]);tb=t+0.
    for r in Z.files:
        if '|' in r or r in('t','cr'): continue
        a,b,bg,g=light(Z[r].astype(float),Z[r+'|xy']);m=np.median(a)
        if not m>60: continue
        z=q.loc[r];D=(z['T14'] if z['T14']==z['T14'] else 3.*max(z.Puse,.3)**(1/3))/24;D=min(D,.15*z.Puse) if z.Puse>1 else D;ts=t+float(DD.lk.delay(np.array([t.mean()]),z.ra_deg,z.dec_deg)[0]-DD.lk.delay(np.array([t.mean()]),*Z['cr'])[0])
        try: y,ok=DD.clean(ts,a/m,bg,z.Puse,z['T0'],D);y2,_=DD.clean(ts,b/np.median(b),bg,z.Puse,z['T0'],D)
        except Exception: continue
        if ok.sum()<300: continue
        f=lambda v:np.interp(t,t[ok],v[ok]);Cv[r]=(f(y),f(y2),bg/m,ts,z)
    if len(Cv)<8: return O,len(Cv),[]
    P,sh,ok=drifts(t,Cv);B1=basis(t,P,ok);k=B1[2]>=24;B1=(B1[0],B1[1])+tuple(v[k] for v in B1[2:])
    for r,(a,b,bg,ts,z) in Cv.items():
        a,b,bg=[mend(v)[ok] for v in(a,b,bg)]
        for sg in(1,-1):
            x=best(a,B1,sg)
            if x is None or x['sn']<7: continue
            i=x.pop('i');ph=((x['t']+ts[0]-t[0]-z['T0'])/z.Puse+.5)%1-.5;O.append(dict(row=r,s=s,f=os.path.basename(fn)[:-4],sign=sg,d26=at(b,B1,i),d0=0,bg=at(bg,B1,i),nst=len(Cv),phase=ph,Puse=z.Puse,G=z.gaia_g_mag,**x))
    return O,len(Cv),[]
if __name__=='__main__':
    sub,out,MODE=sys.argv[1],sys.argv[2],(sys.argv[3] if len(sys.argv)>3 else 'long')
    F=[f for f in sorted(glob.glob(os.path.expanduser('~/.cache/duet-newlight/')+sub+'/*.npz'),key=os.path.getsize)[::-1] if 'tmp' not in f]
    with Pool(4) as p: X=p.map(one,F,chunksize=1)
    d=pd.DataFrame([x for v,_,_ in X for x in v]);pd.DataFrame([x for _,_,n in X for x in n],columns=['row','f','t0','t1']+['n%d'%w for w in W]).to_csv(out.replace('.csv','-noise.csv'),index=False);d.to_csv(out,index=False);print(len(F),sum(n for _,n,_ in X),len(d),d.sign.value_counts().to_dict(),[(k,((d.sn>k)&(d.sign==1)).sum(),((d.sn>k)&(d.sign==-1)).sum()) for k in(6,8,10,15,25)])
