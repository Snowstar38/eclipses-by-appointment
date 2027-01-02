"""A Bootis in eclipse in 1990 and 1992: Hipparcos's nights (hipparcos.csv, pulled by Fable) against the edge that TESS saw in 2020.   python3 aboo_hipparcos.py > aboo-hipparcos-output.txt   (5 s)"""
import os,numpy as np,datetime
H=os.path.dirname(os.path.abspath(__file__))+'/';d=np.loadtxt(H+'hipparcos.csv',delimiter=',',skiprows=1);d=d[d[:,3]<=2];n=np.cumsum(np.r_[1,np.diff(d[:,0])>1]);m=np.median(d[:,1])
N=np.array([(d[n==k,0].min(),d[n==k,0].max(),(n==k).sum(),1e3*(np.median(d[n==k,1])-m)) for k in np.unique(n)]);q=N[:,3];print(len(N),'nights; faintest (BJD-2440000, visits, mmag):',[(round(x[0],2),int(x[2]),round(x[3],1)) for x in N[np.argsort(-q)][:5]]);two=np.sort(np.argsort(-q)[:2]);rest=np.delete(q,two);print('scatter of the other nights %.1f mmag (robust %.1f); the two together %.1f'%(rest.std(),1.48*np.median(abs(rest-np.median(rest))),q[two].mean()))
EDGE,eE=18954.1232,.0115;rng=np.random.default_rng(1);K=400000
P=rng.normal(212.0850,.0113,K)   # Gaia's 212.1419 +- .0278 and the tie to 1969, 212.0738 +- .0123 (errata), weighed together
D=2*np.abs(rng.normal(1.525,.2725,K));ed=rng.normal(EDGE,eE,K)
def inside(P,D,ed):
    k=np.ones(len(P),bool)
    for a,b in N[two][:,:2]: c=np.round((ed+D/2-(a+b)/2)/P);k&=(ed-c*P<a)&(ed+D-c*P>b)
    return k
k=inside(P,D,ed);print('the weighed period puts both nights in eclipse in %.2f of draws; then %.4f +- %.4f d'%(k.mean(),P[k].mean(),P[k].std()))
for nm,p,e in(('Gaia alone',212.1419,.0278),('the tie to 1969 alone',212.0738,.0123)): print(f'   {nm}: {inside(rng.normal(p,e,K),D,ed).mean():.3f} of draws; exactly {p}: {inside(np.full(K,p),D,ed).mean():.3f}')
F=rng.uniform(211.9,212.3,K);z=inside(F,D,ed);print('from the eclipses alone (edge 2020, nights 1990 and 1992): %.3f to %.3f d'%tuple(np.percentile(F[z],[2.5,97.5])))
r=np.random.default_rng(3);c=(r.uniform(0,212.08,(2,2000000))<3.05).all(0)
print('two nights at random both in a 3-d eclipse: %.1e'%np.mean(c))
U=lambda v:(datetime.datetime(2000,1,1,12)+datetime.timedelta(days=v-11545)).strftime('%Y-%m-%d %H:%M')
for j in(12,13,14): t=ed[k]+j*P[k];print('light falls',U(t.mean()),'+- %.1f h; back'%(24*t.std()),U((t+D[k]).mean()),'+- %.1f h'%(24*(t+D[k]).std()))
