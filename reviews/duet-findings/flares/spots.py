"""The once-an-orbit wave of the catalogue's eclipsing stars under 4.5 d, from the folds detect.py makes, both conjunctions left out: where it is darkest, and which way it changes between sectors.
Run from the repository root:  python3 reviews/duet-findings/flares/spots.py > reviews/duet-findings/flares/spots-output.txt   (needs detect.py run first, 5 s)"""
import phase as Ph,numpy as np,pandas as pd;rng=np.random.default_rng(1)
_,M=Ph.read('qlp.pkl');M['row']=Ph.D.row_id.reindex(M.tic).fillna('').values;M=M[(M.row!='')&(M.P<4.5)&(M['cov']>.8)];R=[]
for r in M.itertuples():
    T=r.T;n=len(T);i=np.nanargmin(T);x=(np.arange(n)-i)/n%1;k=np.isfinite(T)&(np.minimum(x%.5,.5-x%.5)>.08)
    if k.sum()<20: continue
    X=np.column_stack([np.ones(k.sum())]+[f(2*np.pi*j*x[k]) for j in(1,2) for f in(np.cos,np.sin)]);c=np.linalg.lstsq(X,T[k],rcond=None)[0];R.append((r.row,r.tic,r.s,r.P,np.hypot(c[1],c[2]),(np.arctan2(c[2],c[1])/2/np.pi+.5)%1,np.hypot(c[3],c[4]),c[1],c[2],r.dep))
R=pd.DataFrame(R,columns='row tic s P a1 pmin a2 c1 s1 dep'.split())
print('the wave itself, one vote a star')
for a in(.003,.005,.01,.02):
    z=R[R.a1>a];b=z.groupby('tic').pmin.agg([lambda p:np.cos(4*np.pi*p).mean(),lambda p:np.cos(2*np.pi*p).mean()]);print('  over %g ppt: %d stars, darkest phase C2 %+.3f +- %.3f, C1 %+.3f +- %.3f'%(a*1e3,len(b),b.iloc[:,0].mean(),b.iloc[:,0].std()/len(b)**.5,b.iloc[:,1].mean(),b.iloc[:,1].std()/len(b)**.5))
print('its change from sector to sector (three or more sectors), the steady part taken off')
# spots change, a heated face does not: scatter of the first-harmonic vector between sectors more than 60 d apart
g=[]
for t,z in R.groupby('tic'):
    if len(z)<3 or z.s.max()-z.s.min()<3: continue
    c,s=z.c1-z.c1.mean(),z.s1-z.s1.mean();a=np.hypot(c,s).pow(2).mean()**.5
    g.append((t,z.P.iloc[0],a,(c**2).mean(),(s**2).mean(),np.average(np.cos(2*np.arctan2(s,c)),weights=np.hypot(c,s)),len(z),z.dep.median()))
g=pd.DataFrame(g,columns='tic P a vc vs k n dep'.split());
for lo in(.001,.002,.004,.008):
    y=g[g.a>lo];b=[y.k.values[rng.integers(0,len(y),len(y))].mean() for _ in range(2000)];print('  over %g ppt: %d stars, C2 %+.3f +- %.3f'%(lo*1e3,len(y),y.k.mean(),np.std(b)))
