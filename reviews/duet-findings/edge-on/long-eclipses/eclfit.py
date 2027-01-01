"""Each eclipse's middle, length between half depths, slope and depth, from the sector it lies in.   eclfit.py in.csv out.csv"""
import sys,numpy as np,pandas as pd,os
import longfit as L
from multiprocessing import Pool
def nm(f,x0,st,n=220):
    k=len(x0);S=[np.array(x0,float)]+[np.array(x0,float)+np.eye(k)[i]*st[i] for i in range(k)];F=[f(x) for x in S]
    for _ in range(n):
        o=np.argsort(F);S=[S[i] for i in o];F=[F[i] for i in o];c=np.mean(S[:-1],0);r=2*c-S[-1];fr=f(r)
        if fr<F[0]:
            e=3*c-2*S[-1];fe=f(e);S[-1],F[-1]=(e,fe) if fe<fr else (r,fr)
        elif fr<F[-2]: S[-1],F[-1]=r,fr
        else:
            q=.5*(c+S[-1]);fq=f(q)
            if fq<F[-1]: S[-1],F[-1]=q,fq
            else:
                S=[S[0]]+[.5*(s+S[0]) for s in S[1:]];F=[F[0]]+[f(s) for s in S[1:]]
    i=int(np.argmin(F));return S[i],F[i]
CACHE={}
def frame(f):
    if f not in CACHE:
        s=int(f.split('-')[0]);S=L.sets(L.C+('lc' if s>98 else 'lc1')+'/'+f+'.npz');t=S[0][1]['t'];Cv={};cr=S[0][1]['cr']
        for m,Z in S: Cv.update({(k if m else 'c'+k):v for k,v in L.curves(Z).items()})
        P,sh,ok=L.drifts(t,Cv);CACHE.clear();CACHE[f]=(t,Cv,P,ok,cr)
    return CACHE[f]
def one(a):
    r,f,tc,w=a;t,Cv,P,ok,cr=frame(f);y=L.mend(Cv[r][0])[ok];T=t[ok];u=(T-T.mean())/13.;A=np.c_[np.ones(len(T)),u,u*u,P.T[ok]]
    wd=w/24.;near=np.abs(T-tc)<max(4.5,2*wd+2)
    Q=np.linalg.qr(A[near])[0];Tn,yn=T[near],y[near];yr=yn-Q@(Q.T@yn);h=L.rstd(np.diff(yn))/1.41
    def parts(p):
        c,lw,li=p;W=np.exp(lw);ing=1/(1+np.exp(-li))*.5;x=np.clip((1+ing-np.abs(Tn-c)/(W/2))/(2*ing),0,1);xr=x-Q@(Q.T@x);v=(xr**2).sum()
        if v<1e-3: return 1e9,0,v,ing
        d=-(xr@yr)/v;return ((yr+d*xr)**2).sum(),d,v,ing
    b=None
    for c0 in(tc-.25,tc,tc+.25):
        for k in(.8,1.2):
            x,F=nm(lambda p:parts(p)[0]+(1e9 if abs(p[1]-np.log(wd))>1.3 or abs(p[0]-tc)>wd else 0),[c0,np.log(wd*k),-1.],[.1,.15,.6],160)
            if b is None or F<b[1]: b=(x,F)
    x,F=nm(lambda p:parts(p)[0],b[0],[.01,.02,.1],120);c2,d,v,ing=parts(x);n=len(Tn);s2=c2/(n-9);red=max(s2,h*h)
    # errors from curvature, with the noise as seen over 4 h
    H=np.zeros((3,3));e=[.01,.01,.05]
    for i in range(3):
        for j in range(3):
            g=lambda a_,b_:parts(x+np.eye(3)[i]*e[i]*a_+np.eye(3)[j]*e[j]*b_)[0]
            H[i,j]=(g(1,1)-g(1,-1)-g(-1,1)+g(-1,-1))/(4*e[i]*e[j])
    try: E=np.sqrt(np.abs(np.diag(np.linalg.inv(H/2)))*red*3)
    except Exception: E=np.full(3,np.nan)
    W=np.exp(x[1]);left=((Tn>x[0]-W/2*(1+ing)-.3)&(Tn<x[0]-W/2*(1-ing))).sum();right=((Tn>x[0]+W/2*(1-ing))&(Tn<x[0]+W/2*(1+ing)+.3)).sum();sh=L_delay(x[0],r,cr)
    return dict(row=r,f=f,t_raw=x[0],t=x[0]+sh,te=E[0],w_h=W*24,we_h=W*24*E[1],ing=ing,ppt=d*1e3,rms=np.sqrt(s2)*1e3,left=left,right=right)
q=None
def L_delay(t,r,cr):
    a=q.loc[r];return float(lk.delay(np.array([t]),a.ra_deg,a.dec_deg)[0]-lk.delay(np.array([t]),*cr)[0])
sys.path[:0]=[os.path.dirname(os.path.abspath(__file__))+'/../../'+x for x in('triples/tipping','ffi-pixels','novelty')];import cut as lk
q=pd.read_csv(L.C+'rows.csv').drop_duplicates('row_id').set_index('row_id')
if __name__=='__main__':
    d=pd.read_csv(sys.argv[1]).sort_values('f');J=list(d[['row','f','t','w']].itertuples(index=False,name=None))
    with Pool(4) as p: O=p.map(one,J,chunksize=3)
    pd.DataFrame(O).to_csv(sys.argv[2],index=False)
