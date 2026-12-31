"""Waves left after the tide in the stars of passed.csv: their rate in turns of the orbit, all cached sectors together, eclipses cut -> ringing-output.txt (1 min)
Each sector's light loses the tide's shape (its size free), a parabola per TESS orbit; amplitude against rate from 3 to 60 a turn, then the rate freed over the whole span."""
import shapes as K,numpy as np,pandas as pd,sys
from multiprocessing import Pool
p=pd.read_csv(K.H+'passed.csv').set_index('row');h=K.h
def clean(r):
    q=p.loc[r];out=[];hw=max(.03,min(.62*(h.q['T14'][r] if h.q['T14'][r]==h.q['T14'][r] else 2.4*q.P**.33)/24+.02,.13*q.P)/q.P)
    for s,t,f,_ in h.sect(r,cad=30):
        f=1e3*(f/np.median(f)-1);x=((t-q['T0'])/q.P+.5)%1-.5;m,r3,p2=K.shape(x,q.e,np.radians(q.w));k=(abs(x)>hw)&(abs((x-p2+.5)%1-.5)>hw);seg=np.r_[0,np.flatnonzero(np.diff(t)>.4)+1,len(t)];B=[m[:,None],r3[:,None],np.c_[np.cos(2*np.pi*x),np.sin(2*np.pi*x)]]
        for a,b in zip(seg[:-1],seg[1:]):
            if b-a>24: z=np.zeros((len(t),3));u=(t[a:b]-t[a:b].mean())/6;z[a:b]=np.c_[u**0,u,u*u];B.append(z)
        V=np.hstack(B);w=k&V[:,4:].any(1)
        for _ in range(4): c=np.linalg.lstsq(V[w],f[w],rcond=None)[0];e=f-V@c;sd=1.48*np.median(abs(e[w]));w=w&(abs(e)<4*sd)
        out.append((s,t[w],e[w],sd))
    return out
def amp(D,fr):
    t=np.concatenate([d[1] for d in D]);y=np.concatenate([d[2]/d[3]**2 for d in D]);W=np.concatenate([np.full(len(d[1]),d[3]**-2) for d in D]);A=[]
    for f in np.atleast_1d(fr): V=np.c_[np.cos(2*np.pi*f*t),np.sin(2*np.pi*f*t)];A.append(np.hypot(*np.linalg.solve(V.T@(V*W[:,None]),V.T@y)))
    return np.array(A)
def one(r):
    D=clean(r);P=p.P[r];n=np.arange(3,min(60,11*P)+.01,1.);a=amp(D,n/P);half=amp(D,(n[:-1]+.5)/P);nz=np.median(half);j=np.argsort(-a)[:4];o=[]
    for i in j:
        if a[i]<4*nz: continue
        g=n[i]+np.arange(-.6,.6001,.0002*max(1,P/5));A=amp(D,g/P);m=g[np.argmax(A)];s=[amp([d],n[i]/P)[0] for d in D];ph=[]
        for d in D: V=np.c_[np.cos(2*np.pi*n[i]*(d[1]-p['T0'][r])/P),np.sin(2*np.pi*n[i]*(d[1]-p['T0'][r])/P)];c=np.linalg.lstsq(V,d[2],rcond=None)[0];ph.append(round(float(np.arctan2(c[1],c[0])/(2*np.pi)),2))
        o.append(f'{n[i]:.0f} a turn {a[i]:.2f} ppt ({a[i]/nz:.0f}x the rest); best rate {m:.4f} ({A.max():.2f}); by sector '+' '.join(f'{v:.2f}@{q:+.2f}' for v,q in zip(s,ph)))
    return r,nz,o,[d[0] for d in D]
if __name__=='__main__':
    f=open(K.H+'ringing-output.txt','w')
    with Pool(4) as P:
        for r,nz,o,s in P.imap(one,list(p.index)):
            for g in(sys.stdout,f): print(r,'sectors',*s,f'| rest {nz:.2f} ppt','| '+('none' if not o else ''),*(['\n   '+v for v in o]),file=g)
