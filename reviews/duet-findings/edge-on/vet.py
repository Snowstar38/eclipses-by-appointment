"""A trapezoid on a parabola at every due date of each star that folds (3 min) -> events.parquet"""
import sys,os;os.environ['OMP_NUM_THREADS']='1';sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,pandas as pd,search as S;from scipy.optimize import curve_fit
def trap(t,c,d,T,q,a,b,b2,t0): x=t-t0;return (1+a+b*x+b2*x*x)*(1-d*np.clip((T/2-abs(t-c))/(q*T/2),0,1))
def fit(t,f,c,T0,span=None):
    """trapezoid on a parabola near c"""
    w=max(1.6*T0,T0/2+.6);k=abs(t-c)<w;t,f=t[k],f[k]
    if k.sum()<12: return None
    f=f/np.median(f);b=None
    for m in(.7,1.4):
        T=min(T0*m,1.6*w)
        for dc in(0,):
            try: p,C=curve_fit(lambda x,*q:trap(x,*q,c),t,f,[c+dc,max(1e-4,np.median(f)-np.percentile(f,5)),T,.5,0,0,0],bounds=([c-.8*T0-.1,0,.04,.03,-.2,-1,-3],[c+.8*T0+.1,1,1.9*w,1,.2,1,3]),maxfev=160,ftol=1e-5,xtol=1e-5)
            except Exception: continue
            r=f-trap(t,*p,c);x=(r@r,p,C)
            if b is None or x[0]<b[0]: b=x
    if b is None: return None
    r2,p,C=b;sg=np.sqrt(r2/max(len(t)-7,1));flat=np.polyval(np.polyfit(t-c,f,2),t-c);r0=((f-flat)**2).sum();return dict(c=p[0],d=p[1],T=p[2],q=p[3],ec=np.sqrt(abs(C[0,0])),ed=np.sqrt(abs(C[1,1])),sg=sg,dchi=(r0-r2)/sg**2,nin=int((abs(t-p[0])<p[2]/2).sum()),nl=int((t<p[0]-p[2]/2).sum()),nr=int((t>p[0]+p[2]/2).sum()))
def cen(t,X,c,T):
    k=abs(t-c)<1.5*T+.3;i=abs(t[k]-c)<.4*T;o=abs(t[k]-c)>.55*T;x=t[k]-c;R=[]
    if i.sum()<2 or o.sum()<6: return (np.nan,)*2
    for j in(2,3): v=X[j][k].astype(float);g=np.isfinite(v)&o;p=np.polyfit(x[g],v[g],2);r=v-np.polyval(p,x);R.append(np.nanmean(r[i]))
    return tuple(R)
def events(LL,P,t0,T):
    O=[]
    for s,t,X in LL:
        f=X[0].astype(float)
        for N in range(int(np.floor((t[0]-t0)/P)),int(np.ceil((t[-1]-t0)/P))+1):
            c=t0+N*P
            if not((abs(t-c)<T/2).sum()>=2): continue
            r=fit(t,f,c,T)
            if r is None: continue
            r2={};x,y=cen(t,X,r['c'],r['T']);O.append(dict(sector=s,N=N,due=c,**r,dK=r2.get('d',np.nan),cx=x,cy=y))
    return pd.DataFrame(O)
import time
from concurrent.futures import ProcessPoolExecutor
def one(a):
    r,LL=a
    try:
        LL=sorted(LL,key=lambda x:x[1][0]);d=events(LL,r['P'],r['b0'],max(r['T']/.9 if r['u']>.5 else r['T']*1.3,3/24));d['tic']=r['tic'];d['kind']='A'
        O=[d]
        if r['s2']>6: e=events(LL,r['P'],r['ph2'],max(r['T']*1.2,3/24));e['tic']=r['tic'];e['kind']='B';O.append(e)
        return pd.concat([x for x in O if len(x)])
    except Exception as ex: return repr(ex)[:100]
if __name__=='__main__':
    s=pd.read_parquet(S.W+'best.parquet').reset_index();s=s[(s.q>6)&(s.q>1.4*s.ctl.fillna(0))];D=S.load();t=time.time();J=[(r,D[r['tic']]) for r in s.to_dict('records')];del D
    with ProcessPoolExecutor(4) as p: O=list(p.map(one,J,chunksize=8))
    print([o for o in O if isinstance(o,str)][:5]);d=pd.concat([o for o in O if not isinstance(o,str)]);d.to_parquet(S.W+'events.parquet');print(len(s),d.tic.nunique(),len(d),time.time()-t)
