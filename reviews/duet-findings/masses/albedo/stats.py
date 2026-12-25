import os,sys,numpy as np,pandas as pd
from scipy.optimize import minimize
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H]
from table import table
z=pd.read_csv(os.path.join(H,'albedo.csv'));g=table().set_index('row_id')
V=z[[f'v{i}' for i in range(11)]].values;gd=np.array([-.4,0,.1,.2,.3,.45,.6,.8,1.,1.3,1.6])
z['slope']=(V[:,6]-V[:,3])/.4
for c in('c1a','c1b','s2','rms','n'): z[c]=g[c].reindex(z.row_id).values
z['clean']=~z.don&(z.chi<6)&(z.b<1.05)&(z.T2i<4700)&(z.L3<1)&(z.b+z.k<1.35)&(z.R2.between(.12,.95))&(z.r1<.42)&(z.slope<-60)
def pre(i,A): return np.interp(A,gd,V[i])
def nll(p,y,I,r,n,lx=None):
    A=p[0]+(p[3]*lx if len(p)>3 else 0);A=np.broadcast_to(A,len(y));m=np.array([np.interp(a,gd,V[i]) for a,i in zip(A,I)]) if len(p)>3 else M(p[0],I)
    s=np.hypot(p[1],p[2]*r/np.sqrt(n))+10;u=(y-m)/s;return (np.log(s)+2*np.log1p(u*u/3)).sum()+1e4*(p[2]<0)
gg=np.linspace(-.4,1.6,201);VV=np.array([np.interp(gg,gd,v) for v in V]);M=lambda A,I:VV[I,int(np.clip(round((A+.4)*100),0,199))]+ (np.clip((A+.4)*100,0,199.999)-round(np.clip((A+.4)*100,0,199)))*(VV[I,np.minimum(int(np.clip(round((A+.4)*100),0,199))+1,200)]-VV[I,int(np.clip(round((A+.4)*100),0,199))])
def fit(q,y=None,B=60):
    I=q.index.values;y=(q.c1-q.ell).values if y is None else y;r=q.rms.values;n=q.n.values
    f=lambda k:min((minimize(nll,[a,100,.3],args=(y[k],I[k],r[k],n[k]),method='Nelder-Mead',options=dict(maxiter=500,xatol=2e-3,fatol=1e-2)) for a in(.25,.7)),key=lambda o:o.fun).x[0]
    G=np.random.default_rng(1);k=np.arange(len(y));b=[f(G.integers(0,len(y),len(y))) for _ in range(B)];return f(k),1.4826*np.median(np.abs(np.array(b)-np.median(b)))
def show(n,q):
    Z=V[q.index.values,1];o=[fit(q)]+[fit(q,Z+q[c].values,30) for c in('c1a','c1b','s2')]
    print(f'{n:26s}{len(q):4d} x {q.x.median():.3f} T1 {q["T1"].median():.0f} R2 {q.R2.median():.2f}  A',*['%+.2f+-%.2f'%a for a in o],flush=True)
if __name__=='__main__':
    c=z[z.clean];h=c[c['T1']>6200];show('all clean',c);show('T1>6200',h);show('T1 5900-6200',c[c['T1']<=6200])
    for lo,hi in((0,.07),(.07,.13),(.13,.3),(.3,3)): show(f'hot x {lo}-{hi}',h[h.x.between(lo,hi)])
    show('hot R2<.45',h[h.R2<.45]);show('hot R2>.45',h[h.R2>=.45]);show('hot L3<.1',h[h.L3<.1]);show('hot b<.8',h[h.b<.8])
