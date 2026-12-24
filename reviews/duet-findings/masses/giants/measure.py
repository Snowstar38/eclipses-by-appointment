"""Ellipsoidal light of the sample's stars at Gaia's eclipse clock, from every QLP sector (SAP, 30-min bins; ~/.cache/duet-qlp-binned.pkl, made by triples/extra-dips/search_all.py).
Outside the eclipses, each sector gets its own quadratic and all sectors share cosines and sines at 1, 2 and 3 cycles an orbit, phase 0 at the tabled eclipse.  Errors leave out one sector at a time.  The control repeats the fit at 0.85, 0.93, 1.07 and 1.15 times the period, where a tide has no business.
Run from the repository root:  python3 reviews/duet-findings/masses/giants/measure.py > reviews/duet-findings/masses/giants/measure-output.txt   (writes tides.csv)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import pickle,collections,numpy as np,pandas as pd
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__));s=pd.read_csv(os.path.join(H,'sample.csv')).drop_duplicates('tic').set_index('tic');D=collections.defaultdict(list)
def fit(L,P,T0,ps,dur,clip=True):
    A=[];Y=[];I=[];n=0;keep=[]
    for j,(sec,t,f) in enumerate(L):
        p=((t-T0)/P+.5)%1-.5;h=.58*dur/24/P;m=(np.abs(p)>h)&(np.abs((p-(ps if ps==ps else .5)+.5)%1-.5)>h*(1 if ps==ps else 1.15))
        if m.sum()<150: continue
        t,f,p=t[m],f[m],p[m];b=np.floor(t*8).astype(int);b-=b[0];c=np.bincount(b);g=c>2;t=(np.bincount(b,t)[g]/c[g]);p=((t-T0)/P)%1;f=np.bincount(b,f)[g]/c[g];x=(t-t.mean())/13
        A.append((x,p));Y.append(f/np.median(f));keep.append(sec)
    k=len(Y)
    if k<3: return None
    G=[np.ones(len(y),bool) for y in Y];X=[(np.c_[np.ones_like(x),x,x*x],np.concatenate([[np.cos(2*np.pi*h*p),np.sin(2*np.pi*h*p)] for h in(1,2,3)]).T) for x,p in A]
    for it in range(4):      # each sector's quadratic is projected out, so the shared six terms solve from per-sector normal matrices
        U=[];V=[];Q=[]
        for (B,C),y,g in zip(X,Y,G):
            q,_=np.linalg.qr(B[g]);Cp=C[g]-q@(q.T@C[g]);yp=y[g]-q@(q.T@y[g]);U.append(Cp.T@Cp);V.append(Cp.T@yp)
        U,V=np.array(U),np.array(V);lam=1e-6*np.trace(U.sum(0))*np.eye(6)/6;c=np.linalg.solve(U.sum(0)+lam,V.sum(0));r=[]
        for (B,C),y,g in zip(X,Y,G): w=y-C@c;q,*_=np.linalg.lstsq(B[g],w[g],rcond=None);r.append(w-B@q)
        z=np.concatenate([a[g] for a,g in zip(r,G)]);sd=1.4826*np.median(np.abs(z));G=[np.abs(a)<4*sd for a in r]
    J=np.array([np.linalg.solve(U.sum(0)-U[j]+lam,V.sum(0)-V[j]) for j in range(k)]);e=np.sqrt((k-1)/k*((J-J.mean(0))**2).sum(0));return c*1e3,e*1e3,sd*1e3,k
def go(t):
    r=s.loc[t];L=sorted(D[t],key=lambda x:x[0]);q=fit(L,r.P,r.T0,r.ps,r.dur)
    if q is None: return None
    c,e,sd,k=q;N=[]
    for f in(.85,.93,1.07,1.15):
        w=fit(L,r.P*f,r.T0,.5,.1)
        if w: N.append((np.hypot(w[0][2],w[0][3])))
    return (r.row_id,t,k,sd,*[v for p in zip(c,e) for v in p],np.median(N))
if __name__=='__main__':
    for tic,sec,t,f in pickle.load(open(os.path.expanduser('~/.cache/duet-qlp-binned.pkl'),'rb')):
        if tic in s.index: D[tic].append((sec,t,f.astype(float)))
    with Pool(4) as p: R=[x for x in p.imap_unordered(go,[t for t in s.index if t in D],chunksize=4) if x]
    d=pd.DataFrame(R,columns='row_id tic sectors rms_ppt c1 c1e s1 s1e c2 c2e s2 s2e c3 c3e s3 s3e control2'.split()).sort_values('row_id').round(3);d.to_csv(os.path.join(H,'tides.csv'),index=False)
    z=d.c2/np.hypot(d.c2e,.3);zs=d.s2/np.hypot(d.s2e,.3);print('%d stars with three or more usable sectors of %d; twice-an-orbit cosine beyond 4 sigma: %d dim at the eclipses, %d bright; sine beyond 4: %d; median |cos| %.2f, |sine| %.2f, control %.2f ppt'%(len(d),len(s),(z<-4).sum(),(z>4).sum(),(zs.abs()>4).sum(),d.c2.abs().median(),d.s2.abs().median(),d.control2.median()))
