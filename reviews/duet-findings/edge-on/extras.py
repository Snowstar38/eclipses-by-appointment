"""dips outside a star's own eclipses: a third star's sign"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import vet as V,search as S,pandas as pd,numpy as np
from concurrent.futures import ProcessPoolExecutor
def one(a):
    r,LL=a;O=[];B=[]
    for T in(3/24,6/24,14/24):
        for s,t,X in LL:
            c=S.curves([(s,t,X)],T)
            if c is None: continue
            g,y,e,_=c;m=np.zeros(len(g),bool)
            for t0,P,w in r['own']: ph=abs(((g-t0)/P+.5)%1-.5)*P if P else abs(g-t0);m|=ph<w+T*1.3+.35
            z=np.where(m,0,y/e)
            for _ in range(3):
                j=int(np.argmax(z))
                if z[j]<7: break
                B.append((g[j],T,s,z[j]));z=np.where(abs(g-g[j])<1.2*T+.1,0,z)
    B.sort(key=lambda b:-b[3]);done=[]
    for c0,T,s,z in B[:40]:
        if any(abs(c0-d)<.35 for d in done): continue
        done.append(c0);t,X=[(t,X) for q,t,X in LL if q==s and t[0]<=c0<=t[-1]][0];f=X[0].astype(float);h=V.fit(t,f,c0,T*1.1)
        if h is None: continue
        cx,cy=V.cen(t,X,h['c'],h['T']);k=abs(t-h['c'])<.6*h['T'];p=t[k]-h['c'];v=f[k]/np.median(f);asy=np.nan
        if (p<0).sum()>1 and (p>0).sum()>1: x=np.abs(p[p<0])[::-1];asy=np.sqrt(np.mean((v[p<0][::-1]-np.interp(x,p[p>0],v[p>0]))**2))/h['d']
        O.append(dict(tic=r['tic'],z0=z,sector=s,asy=asy,cx=cx,cy=cy,**h))
        if len(O)>=14: break
    return O
if __name__=='__main__':
    x=pd.read_parquet(S.W+'summ.parquet');x=x[x.t0.notna()&(x.period>5)];g=pd.read_parquet(S.W+'ones_good.parquet');D=S.load();J=[]
    for t,r in x.iterrows():
        o=[(r.t0,r.Pe,r['T']/48)]
        if r.B_t0==r.B_t0: o.append((r.B_t0,r.Pe,r.B_T/48))
        J.append((dict(tic=t,own=o),sorted(D[t],key=lambda q:q[1][0])))
    for t,q in g[~g.tic.isin(x.index)].groupby('tic'): b=q.sort_values('sn').iloc[-1];J.append((dict(tic=t,own=[(b.c,0,b['T']/2)]),sorted(D[t],key=lambda q:q[1][0])))
    del D;print(len(J),flush=True)
    with ProcessPoolExecutor(3) as p: O=[y for q in p.map(one,J,chunksize=6) for y in q]
    d=pd.DataFrame(O);d['sn']=np.sqrt(d.dchi.clip(0));d['good']=(d.sn>10)&(d.d>4*d.sg)&(d.nin>=3)&(d.nl>4)&(d.nr>4)&(d.asy<.2)&(d.d>.002);d.to_parquet(S.W+'extras.parquet');k=d[d.good].groupby('tic').size();print(len(d),d.good.sum(),len(k),k.value_counts().sort_index().to_dict())
