"""Do the two orbits of a triple share a plane?  A pair that eclipses is edge-on.  If its wide orbit is as well, Gaia's mass function for it, m3^3 sin^3 i/M^2, runs higher than in like stars whose pair does not eclipse.
python3 .../planes.py > planes-output.txt   (needs eclipsers.csv and $EDGE)"""
import numpy as np,pandas as pd,clocks as C,partners as R
s=R.stars();e=pd.read_csv(C.H+'eclipsers.csv').set_index('tic');bad=set(e.index[e.clock=='steady']);seen=set(pd.read_parquet(C.W+'best.parquet').index);x=set(C.pairs().tic)
a=s[s.period2.notna()&(s.period2>60)&(s.period2/s.period>8)&(s.period<15)].copy();a['f2']=1.0361e-7*a.semi_amplitude_primary2**3*a.period2*(1-a.eccentricity2**2)**1.5;b=a[~a.index.isin(x)&a.index.isin(seen)];A=a[a.index.isin(e.index)&~a.index.isin(bad)]
def ranks(A,b,dp=.3,dq=.4,dm=.3,col='f2'):
    z=[]
    for t,r in A.iterrows():
        m=b[(b.index!=t)&(abs(np.log(b.period/r.period))<dp)&(abs(np.log(b.period2/r.period2))<dq)&(abs(b.m1-r.m1)<dm)&(b.solution_type==r.solution_type)]
        if len(m)>=4: z.append(((m[col]<r[col]).mean(),np.log(r[col]/m[col].median())))
    z=np.array(z);return len(z),z[:,0].mean(),z[:,0].std()/len(z)**.5,np.exp(np.median(z[:,1]))
sh=lambda n,r:print(f'{n}: {r[0]} pairs, mean rank {r[1]:.3f} +- {r[2]:.3f}, median ratio {r[3]:.2f}')
sh('all',ranks(A,b));sh('closer matches',ranks(A,b,.2,.3,.15));sh('wide orbit under 500 d',ranks(A[A.period2<500],b));sh('500-1,200 d',ranks(A[A.period2.between(500,1200)],b));sh('over 1,200 d',ranks(A[A.period2>1200],b))
for t in('SB1SB1','SB2SB1'): sh(t,ranks(A[A.solution_type==t],b))
sh('the same with e2 in place of the mass function (should be 0.5)',ranks(A,b,col='eccentricity2'));sh('with the fit\'s significance',ranks(A,b,col='significance'))
g=np.random.default_rng(0);r=[ranks(b.sample(len(A),random_state=i),b)[1] for i in range(40)];print(f'as many stars drawn from those that do not eclipse, 40 times: mean rank {np.mean(r):.3f}, scatter {np.std(r):.3f}')
# what a given lean between the planes would do: true mass functions log-normal, every way up equally likely, as wide as the controls ask
lf=np.log(b.f2[(b.period2>60)]);lf=lf[np.isfinite(lf)];iqr=np.subtract(*np.percentile(lf,[75,25]))/1.349;N=400000;s3=lambda c:1.5*np.log(1-c*c);iso=g.uniform(0,1,N);print(f'spread of ln f2 among controls {iqr:.2f}')
for cut in(0,.15):       # orbits too face-on to be found
    k=iso[np.sqrt(1-iso**2)>.35+cut];w0=s3(k);tau=np.sqrt(max(iqr**2-(np.subtract(*np.percentile(w0,[75,25]))/1.349)**2,.01));c=w0+tau*g.standard_normal(len(w0));O=[]
    for lean in(0,10,20,30,40,60,None):
        if lean is None: q=s3(g.uniform(0,.936,N))
        else:
            j=np.radians(lean)*np.sqrt(-2*np.log(g.uniform(1e-9,1,N)))/1.1774;j=np.minimum(j,np.pi/2);n=g.uniform(0,2*np.pi,N);q=s3(np.clip(np.sin(j)*np.cos(n),-.93,.93))     # median lean
        d=q+tau*g.standard_normal(N);c_=np.sort(c);O.append(f"{'any' if lean is None else lean}: {np.searchsorted(c_,d).mean()/len(c_):.3f}")
    print('mean rank foretold for a median lean of (deg)',', '.join(O))
