"""TIC 308384711 and TIC 100196036 again, now with Gaia DR4's epoch velocities (three-stars-velocities.csv; two sets of lines for the first) and ASAS-SN's nights (three-stars-asassn.csv, the second star): three stars under gravity against all of it at once.
three-stars-joint.json: the best solution and 40 draws from the chains.
python3 reviews/duet-findings/triples/three_stars_joint.py say           masses, dates, what the solution fitted to TESS alone makes of the velocities and nights (2 min)
python3 reviews/duet-findings/triples/three_stars_joint.py fit TIC SEC   chains of 48 walkers from the draws (10 min settles them)"""
import sys,os;os.environ['OMP_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H)
import json,time,numpy as np,pandas as pd,three_stars as S,t259232393 as M
S.Z={n:np.array(S.Z[n]) for n in S.Z.files};Z=S.Z;KM=6.957e5/86400;V=pd.read_csv(H+'three-stars-velocities.csv');A=pd.read_csv(H+'three-stars-asassn.csv');G,F='308384711','100196036'
v3,v1=V[V.tic==int(G)],V[V.tic==int(F)];N=[n for n in range(20) if S.NAMES[n]!='-']
LO={k:np.array(S.C[k]['LO'],float) for k in S.C};HI={k:np.array(S.C[k]['HI'],float) for k in S.C}
LO[G][[0,3,7]]=1.,3.5,.3;HI[G][[0,1,2,3,4,5,6,7]]=4.,2.2,2.2,9.,3.,3.,.3,3.
TT=np.r_[Z['t'+F],A.btjd];ix=np.argsort(TT,kind='stable');iv=np.argsort(ix)
def speeds(R,U,g0,h,t): x=(t-g0)/h;i=x.astype(int);f=(x-i)[:,None];return -KM*(U[i,:,2]*(1-f)+U[i+1,:,2]*f)
def parts(k,q):
    """residuals over errors: TESS, priors, velocities, ASAS-SN; the velocities' offsets are solved for"""
    if k==F:
        o,R,U,g0=S.light(k,q,TT[ix],a=-30.);o=o[iv];n=len(Z['t'+k]);v=speeds(R,U,g0,S.C[k]['h'],v1.btjd.values)[:,0];e=np.hypot(v1.e1,.5);d=v1.v1-v;r=(d-np.sum(d/e**2)/np.sum(1/e**2))/e;p=S.p100(q);p[4]*=.5;p[[0,1,2,3,8,9,10]]*=.03     # masses and radii free
        return (Z['f'+k]-o[:n])/Z['e'+k],p,r.values,((A.light-o[n:])/A.err).values,None
    o,R,U,g0=S.light(k,q,Z['t'+k],a=-60.);v=speeds(R,U,g0,S.C[k]['h'],v3.btjd.values);y1,y2=v3.v1.values,v3.v2.values;e1=np.hypot(.6,1.);e2=np.where(abs(y2-y1)<25,12.,np.hypot(.6,2.5));j=abs(y2[:,None]-v[:,1:]-np.median(y1-v[:,0])).argmin(1);w=v[np.arange(len(v)),1+j];n=len(v);O=np.ones(n)     # the second line is whichever twin is nearer
    B=np.r_[np.c_[O,0*O]/e1,np.c_[O,O]/e2[:,None],[[0,1/1.1]]];b=np.r_[(y1-v[:,0])/e1,(y2-w)/e2,0];r=b-B@np.linalg.lstsq(B,b,rcond=None)[0];p=S.p308(q);p[0]=(q[0]-2.1);p[1]=0
    return (Z['f'+k]-o)/Z['e'+k],p,r,np.zeros(0),(j,y1-v[:,0],y2-w)
def lnp(a):
    k,x,q0=a;q=np.array(q0);q[N]=x
    if (q<LO[k]).any() or (q>HI[k]).any() or np.hypot(q[16],q[17])>.85 or np.hypot(q[11],q[12])>.9: return -np.inf
    r=np.concatenate(parts(k,q)[:4]);return -.5*(np.where(np.isfinite(r),r,50.).clip(-1e3,1e3)**2).sum()
def wide(a): return S.wide(*a)
def own(q): g=np.arange(4000,5000,.02);y=S.light(G,q,g,1450,5100)[0];return [max([x for x in 1-y[(g>=a)&(g<a+100)] if x<.02],default=0) for a in range(4000,5000,100)]
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    J=json.load(open(H+'three-stars-joint.json'))
    if sys.argv[1]=='fit':
        import emcee;from multiprocessing import Pool
        k=sys.argv[2];g=np.random.default_rng(1);D=np.array(J[k]);sd=D[:,N].std(0);x=np.clip(D[g.choice(len(D),48)][:,N]+.05*sd*g.normal(size=(48,len(N))),LO[k][N]+1e-7,HI[k][N]-1e-7);f=lambda x:lnp((k,x,D[0]))
        with Pool(4) as P:
            s=emcee.EnsembleSampler(48,len(N),lambda X:np.array(P.map(lnp,[(k,x,D[0]) for x in X])),vectorize=True,moves=[(emcee.moves.DEMove(),.6),(emcee.moves.DESnookerMove(),.1),(emcee.moves.StretchMove(),.3)]);T=time.time()
            while time.time()-T<float(sys.argv[3]): x=s.run_mcmc(x,25)
        c=s.get_chain();l=s.get_log_prob();b=np.unravel_index(l.argmax(),l.shape);h=c[len(c)//2:].reshape(-1,len(N));O=[]
        for y in [c[b]]+list(h[g.choice(len(h),40)]): q=D[0].copy();q[N]=y;O.append([round(float(v),7) for v in q])
        J[k]=O;json.dump(J,open(H+'three-stars-joint.json','w'),indent=0);print(len(c),'steps, best chi2',-2*l.max());sys.exit()
    old=json.load(open(H+'three-stars-solutions.json'))
    for k in(G,F):
        print(f'\nTIC {k}')
        for nm,q in(('fitted to TESS alone',old[k][0]),('fitted to all',J[k][0])):
            a,p,r,s,x=parts(k,np.array(q));print(f'  {nm}: chi2 TESS {(a**2).sum():.0f}/{len(a)}, velocities {(r**2).sum():.1f}/{len(r)}'+(f', ASAS-SN {(s**2).sum():.0f}/{len(s)}' if len(s) else '')+(f'; the giant to {np.std(x[1]):.2f} km/s, its companion line to {np.std(x[2]):.2f}, twin seen {"".join("BC"[i] for i in x[0])}' if x else ''))
        D=np.array(J[k])[1:]
        for i in N: print(f'  {S.NAMES[i]:7s} {np.median(D[:,i]):.5f} +- {D[:,i].std():.5f}')
        l=[M.lean(q) for q in D];print(f'  lean {np.median(l):.2f} +- {np.std(l):.2f}')
        with ProcessPoolExecutor(4) as e: R=list(e.map(wide,[(k,q,*((2500,5300) if k==G else (1640,5100))) for q in D[:24]]));Y=np.array(list(e.map(own,D[:16]))) if k==G else None
        for t,w,d,h in R[0]:
            v=np.array([min((x for x in E if x[1]==w),key=lambda x:abs(x[0]-t),default=(np.nan,0,np.nan,np.nan))[::2]+(0,) for E in R]);v=v[abs(v[:,0]-t)<6]
            if t>4390: print(f'  star {w}: BTJD {np.median(v[:,0]):.2f} +- {v[:,0].std():.2f}  {S.day(np.median(v[:,0]))}  {np.median(v[:,1]):.0f}%  ({len(v)} of {len(R)} draws)')
        if k==G: print('  deepest of the pair\'s own eclipses by hundred days from BTJD 4000 (crossings of the giant above 1.5% included):',np.round(100*np.median(Y,0),3).tolist())
