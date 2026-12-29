"""the strongest lone dips of the rest: trapezoid quality, centroid"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import vet as V,search as S,pandas as pd,numpy as np
from concurrent.futures import ProcessPoolExecutor
def one(a):
    r,LL=a;B=[]
    for u in(.35,.6,.95):
        T=min(max(u*r['dur'],2.5),60)/24;c=S.curves(LL,T)
        if c is None: continue
        g,y,e,s=c;z=y/e
        for _ in range(4):
            j=int(np.argmax(z))
            if z[j]<9: break
            B.append((g[j],T,s[j],z[j]));z=np.where(abs(g-g[j])<1.2*T,0,z)
    O=[];B.sort(key=lambda b:-b[3]);done=[]
    for c0,T,s,z in B:
        if any(abs(c0-d)<1 for d in done): continue
        done.append(c0);t,X=[(t,X) for q,t,X in LL if q==s and t[0]<=c0<=t[-1]][0];f=X[0].astype(float);h=V.fit(t,f,c0,T*1.1)
        if h is None: continue
        cx,cy=V.cen(t,X,h['c'],h['T']);sm=[]
        # mirror symmetry of the dip against its own scatter
        k=abs(t-h['c'])<.6*h['T'];p=t[k]-h['c'];v=f[k]/np.median(f);L=np.interp(np.abs(p[p<0])[::-1],-0+np.abs(p[p<0])[::-1],v[p<0][::-1]) if (p<0).sum()>2 and (p>0).sum()>2 else None
        asy=np.nan
        if L is not None: x=np.abs(p[p<0])[::-1];R=np.interp(x,p[p>0],v[p>0]);asy=np.sqrt(np.mean((L-R)**2))/h['d']
        O.append(dict(tic=r['tic'],z0=z,sector=s,asy=asy,cx=cx,cy=cy,**h))
        if len(O)>=5: break
    return O
if __name__=='__main__':
    b=pd.read_parquet(S.W+'best.parquet').reset_index();n=pd.read_parquet(S.W+'summ.parquet');n=n[(n.same_cyc>=2)&(n.nsec>=2)&(n.d>.002)&(n.same/n['cov']>.7)&(n.rms<30)];b=b[~b.tic.isin(n.index)&(b.one>9)];D=S.load();J=[(r,sorted(D[r['tic']],key=lambda x:x[1][0])) for r in b.to_dict('records')];del D
    with ProcessPoolExecutor(2) as p: O=[y for x in p.map(one,J,chunksize=10) for y in x]
    d=pd.DataFrame(O);d['sn']=np.sqrt(d.dchi.clip(0));k=(d.sn>12)&(d.d>5*d.sg)&(d.nin>=4)&(d.nl>5)&(d.nr>5)&(d.asy<.12)&(d.d>.003)&(d.q>.05);d[k].to_parquet(S.W+'ones_good.parquet');print(len(b),'stars',k.sum(),'good dips on',d[k].tic.nunique())
