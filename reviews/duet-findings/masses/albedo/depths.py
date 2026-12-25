"""The albedo a second way, without fitting eclipse shapes: the companion's size from the eclipse depth, its temperature from the ratio of the two depths (or from its size
where no second eclipse is seen), R1/a from the TIC radius and mass or masses/companions. One albedo per group of hosts by maximum likelihood (Student errors, scatter free,
bootstrap errors), beside the same fit on three terms that should be zero. Rows with both eclipses alike, lobe-filling donors and heavy blends are left out.
Run from the repository root:  python3 reviews/duet-findings/masses/albedo/depths.py > reviews/duet-findings/masses/albedo/depths-output.txt   (seconds; after measure.py, tic.py)"""
import os;os.environ["OMP_NUM_THREADS"]=os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys,glob,numpy as np,pandas as pd
from multiprocessing import Pool
from scipy.optimize import minimize
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H];import refl;from refl import sb,c1,T2of,j;from table import table
def sample():
    g=table();g=g[(g.d1<.25)&(g.d2/g.d1<.45)].reset_index(drop=True);g['M1']=g.mass.fillna(pd.Series(np.interp(g.Teff,np.sort(j[:,0]),np.sort(j[:,3])),index=g.index));g['R1']=g.rad.fillna(pd.Series(np.interp(g.Teff,refl.a[:,0],refl.a[:,1]),index=g.index))
    rm=np.array([[.08,.0971],[.1,.1206],[.11,.1311],[.15,.1744],[.2,.2165],[.25,.2505],[.3,.2894],[.35,.3259],[.4,.3666],[.5,.4568],[.6,.5503],[.7,.6327],[.8,.7144]])
    g=g[(g.Teff>4900)&(g.Teff<11000)&(g.d1>.001)&(g.R1<5)].copy();g['aR']=4.2083*((g.M1*1.35)*g.P**2)**(1/3)/g.R1
    cp=pd.read_csv(os.path.join(H,'..','companions','companions.csv')).set_index('row_id').reindex(g.row_id);i=(cp.M2.between(.08,.72)).values;g.loc[i,'aR']=cp.aR.values[i];g.loc[i,'R1']=(4.2083*((cp.M1+cp.M2)*cp.P**2)**(1/3)/cp.aR).values[i]
    g['k2o']=g.d1/1.13;g['R2']=g.R1*np.sqrt(np.clip(g.k2o*(1+g.contratio.fillna(.1)),0,1));g['M2r']=np.interp(g.R2,rm[:,1],rm[:,0]);Tg=np.linspace(2500,9000,400);S=sb(Tg)
    g['ok2']=(g.d2/g.d2_e>4)&(g.d2>3e-4);Td=np.interp(g.d2/g.k2o*sb(g.Teff),S,Tg);Ts=np.maximum(Td**4-.35*g.Teff**4/g.aR**2*.6,2300.**4)**.25;g['T2']=np.where(g.ok2,Ts,T2of(g.M2r))
    dn=set(pd.concat([pd.read_csv(f) for f in glob.glob(os.path.join(H,'..','donors','*.csv'))]).row_id)
    g=g[(g.T2<4600)&g.R2.between(.1,.85)&(g.aR>2.3)&~g.row_id.isin(dn)&(g.contratio.fillna(.1)<1)].copy();g['T2']=g.T2.clip(2600,4600)
    u=.45;gr=np.interp(g.Teff,[5000,6500,8000],[.35,.25,.6]);al=25*u/(24*(15+u))*(gr+2)/(gr+1);g['ell']=np.minimum(g.c2,0)*3*al/g.aR;g['x']=g.Teff**4/(4*g.aR**2*g.T2**4);g['y']=g.c1-g.ell;return grid(g)
def grid(g,fT=1.,fa=1.,f2=1.):
    P=np.array([[c1(t*fT,a*fa,min(u*f2,4700),np.sqrt(k),A)[0] for A in(0.,.25,.5,.75,1.)] for t,a,u,k in zip(g.Teff,g.aR,g.T2,g.k2o)])
    for i in range(5): g[f'p{i}']=P[:,i]
    return g
G5=np.array([0,.25,.5,.75,1.]);Pc=[f'p{i}' for i in range(5)]
def pred(A,P):
    A=np.clip(A,-.5,2)*np.ones(len(P));i=np.clip(np.searchsorted(G5,A)-1,0,3);f=(A-G5[i])/.25;r=np.arange(len(P));return P[r,i]*(1-f)+P[r,i+1]*f
def ll(p,y,P,r,n,lx,sl):
    s=np.hypot(p[1],p[2]*r/np.sqrt(n))+10;A=p[0]+(p[3]*lx if sl else 0);z=(y-pred(A,P))/s;return (np.log(s)+2*np.log1p(z*z/3)).sum()+(0 if 0<=p[2]<5 else 1e4)
def f1(a):
    y,P,r,n,lx,sl,x0=a;return minimize(ll,x0,args=(y,P,r,n,lx,sl),method='Nelder-Mead',options=dict(maxiter=1500,xatol=1e-3,fatol=1e-3)).x
def fit(q,pool,col='y',sl=False,B_=80):
    v=(q[col].values,q[Pc].values,q.rms.values,q.n.values,np.log10(q.x.values/.1));x0=[.4,100,.3]+([0.] if sl else []);b=f1((*v,sl,x0));r=np.random.default_rng(1);J=[]
    for _ in range(B_): i=r.integers(0,len(q),len(q));J.append((*[k[i] for k in v],sl,b))
    c=np.array(pool.map(f1,J,chunksize=5));return b,1.4826*np.median(np.abs(c-np.median(c,0)),0),len(q)
if __name__=='__main__':
    g=sample()
    with Pool(4) as pool:
        h=g[(g.Teff>6200)&(-g.p4>80)]
        def F(n,q,C=('y','c1a','c1b','s2'),b=60): print(f'{n:28s} {len(q):4d} rows, F/F2 {q.x.median():.2f}, P {q.P.median():.2f} d: A',' | '.join('%+.2f +- %.2f'%(lambda o:(o[0][0],o[1][0]))(fit(q,pool,c,B_=b)) for c in C),flush=True)
        print('F/F2: starlight caught over the companion\'s own; A from the cosine at P | from the cosine at 0.83 P | at 1.21 P | from the sine of twice the phase')
        F('host over 6,200 K',h);F('  second eclipse seen',h[h.ok2]);F('host 5,500-6,200 K',g[g.Teff.between(5500,6200)&(-g.p4>80)])
        for lo,hi in((0,.06),(.06,.1),(.1,.17),(.17,.4)): F(f'  F/F2 {lo}-{hi}',h[h.x.between(lo,hi)])
        F('  with K1',h[h.K1.notna()]);F('  without K1',h[h.K1.isna()])
        b=fit(h,pool,sl=True);print('A = a + b log10(F/F2 / 0.1): a %.2f +- %.2f, b %+.2f +- %.2f'%(b[0][0],b[1][0],b[0][3],b[1][3]))
        q=h[h.ok2]
        for n,k in(('host 2.5% hotter',dict(fT=1.025)),('host 2.5% cooler',dict(fT=.975)),('a/R1 5% larger',dict(fa=1.05)),('a/R1 5% smaller',dict(fa=.95)),('companion 3% hotter',dict(f2=1.03)),('companion 3% cooler',dict(f2=.97))): F('  second eclipse, '+n,grid(q.copy(),**k),('y',),30)
        s_=refl.sb;refl.sb=lambda T:1/(np.exp(14388/.787/np.asarray(T,float))-1);F('  second eclipse, black bodies',grid(q.copy()),('y',),30)
