"""Tidally excited oscillations in the catalogue's eccentric pairs: light at exact harmonics of the orbit, n = 4-60 below 10 c/d.
Per sector (30-min bins of QLP SAP, eclipses out, a line or parabola per TESS orbit and the predicted tide taken off) the complex amplitude at a frequency is fitted on the eclipse clock; the sectors' weighted mean is the statistic,
so a signal has to keep its phase over years. Noise: the same mean at 0.2-0.8 of the way between harmonics, n +- 1.5. Kept: 6 times the noise, twice both neighbouring harmonics (a heartbeat's own series falls smoothly),
two sectors or more, the largest single sector under 0.75 of the weight in the sum.  Writes ringing.csv.
Run from the repository root after tides.py:  python3 reviews/duet-findings/heartbeats/catalogue/ringing.py > reviews/duet-findings/heartbeats/catalogue/ringing-output.txt   (1 min on 4 cores)"""
import sys;sys.argv=['x']
import os;os.environ['OMP_NUM_THREADS']='1'
import numpy as np,pandas as pd
from multiprocessing import Pool
import tides as T
H=os.path.dirname(os.path.abspath(__file__));OFF=np.array([.2,.3,.4,.5,.6,.7,.8])
def one(r):
    e,w=r.e,np.radians(r.w);nuc=(np.pi/2 if r.side=='A' else 1.5*np.pi)-w;Mc=T.mean_at((nuc+np.pi)%(2*np.pi)-np.pi,e);f0=1/r.P;n=np.arange(3,min(61,int(10*r.P))+1)
    if len(n)<4: return []
    fr=np.r_[n,(n[:,None]+OFF).ravel()]*f0;Z=[];W=[];S=[]
    for s,t,f in T.lcs(int(r.tic)):
        M=2*np.pi*(t-r.T0)/r.P+Mc;td,bm,_,u,sep=T.shapes(M,r);z=np.abs(np.cos(u))*sep*r.aR;g=np.diff(t)>.5;seg=np.r_[0,np.cumsum(g)];ok=z>2.2
        for a in np.r_[t[0],t[1:][g],t[:-1][g],t[-1]]: ok&=np.abs(t-a)>=.25
        cols=[]
        for k in np.unique(seg):
            i=seg==k;L=np.ptp(t[i])
            if (i&ok).sum()<60: ok&=~i;continue
            x=np.where(i,(t-t[i].mean())/max(L/2,.1),0);cols+=[i*1.,x,x*x*i,x**3*i]
        if ok.sum()<200: continue
        N=np.column_stack(cols+[td,np.cos(M),np.sin(M),np.cos(2*M),np.sin(2*M)]);y=(f-1)*1e6-bm;k=ok.copy()
        for _ in range(4): p,*_=np.linalg.lstsq(N[k],y[k],rcond=None);d=y-N@p;sd=1.4826*np.median(np.abs(d[k]-np.median(d[k])));k=ok&(np.abs(d)<4*sd)
        Q,_=np.linalg.qr(N[k]);d=d[k];ex=np.exp(-2j*np.pi*np.outer(t[k]-r.T0,fr));c=ex.real-Q@(Q.T@ex.real);q=ex.imag-Q@(Q.T@ex.imag)
        a,b,h=(c*c).sum(0),(q*q).sum(0),(c*q).sum(0);u1,u2=d@c,d@q;det=a*b-h*h;Z.append(((b*u1-h*u2)-1j*(a*u2-h*u1))/det*1.);W.append(k.sum()/sd**2);S.append(s)
    if len(Z)<2: return []
    Z,W=np.array(Z),np.array(W);m=np.abs((Z*W[:,None]).sum(0)/W.sum());A=m[:len(n)];B=m[len(n):].reshape(len(n),-1);out=[]
    for j in range(1,len(n)-1):
        nz=np.median(B[max(0,j-2):j+2])/.8326       # Rayleigh median to sigma
        if A[j]>5*nz:
            c=(Z[:,j]*W)/W.sum();ph=np.angle(c.sum());out.append(dict(row_id=r.row_id,tic=r.tic,P=r.P,e=e,n=n[j],f=n[j]*f0,amp=A[j],snr=A[j]/nz,neigh=max(A[j-1],A[j+1])/A[j],top=np.max(np.real(c*np.exp(-1j*ph)))/A[j],n_sec=len(S),agree=int((np.abs(np.angle(Z[:,j]*np.exp(-1j*ph)))<np.pi/4).sum()),off=B[max(0,j-1):j+1].max()/A[j]))
    return out
if __name__=='__main__':
    q=T.q
    with Pool(4) as p: R=[x for y in p.map(one,[r for _,r in q.iterrows()],chunksize=4) for x in y]
    d=pd.DataFrame(R).round(4);d['keep']=(d.snr>6)&(d.neigh<.5)&(d.top<.75)&(d.off<.6);d.to_csv(os.path.join(H,'ringing.csv'),index=False)
    print(len(q),'rows searched;',len(d),'harmonics over 5 times the noise in',d.row_id.nunique(),'rows;',d.keep.sum(),'kept in',d[d.keep].row_id.nunique());print(d[d.keep].sort_values('snr',ascending=False).round(2).to_string(index=False))
