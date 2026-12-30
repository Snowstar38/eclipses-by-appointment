"""A104 (TIC 353453805): do both its stars vibrate?  Each wave is offered to either star, on the orbit that the eclipses give (e cos w 0.414, e sin w 0.08) and the swings that Gaia's velocities foretell (51.5 and 45.0 s); the gain is held against light made up with one vibrating star.
python3 a104.py -> a104-output.txt (6 min);  python3 a104.py light -> a104-light.npz (network)"""
import os,sys;os.environ['OMP_NUM_THREADS']='1';H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H)
import numpy as np,fit as F
from concurrent.futures import ProcessPoolExecutor
P,T,CUTS=14.3509487,8.2966,[(8.2966,0.249),(4.8086,0.249)]
ec,es,A1,A2=.4142,.08,51.5,45.0
if sys.argv[1:]==['light']:
    import light as L;Z={}
    for s,(x,y,dt) in L.fast(L.all_light(353453805,312.474658,42.837166),P,CUTS,312.474658,42.837166,353453805).items(): Z[f't{s}'],Z[f'y{s}'],Z[f'd{s}']=x,(1e6*y).round().astype('i4'),dt
    np.savez_compressed(H+'a104-light.npz',**Z);sys.exit()
_z=np.load(H+'a104-light.npz');D={int(k[1:]):(_z[k],_z['y'+k[1:]]/1e6,float(_z['d'+k[1:]])) for k in _z.files if k[0]=='t'}
def pref(c):
    """for each wave alone: how much better on star 1 (+) than on star 2 (-), other waves held on star 1's or their own side, two rounds"""
    n=len(c.F);z=F.far(c.t,P,T,ec,es);y=c.y*c.w;side=np.ones(n);a=c.a
    def cols(sd): 
        av=np.where(sd>0,A1,-A2);u=(c.t-c.t0)[:,None]-z[:,None]*av[None]/86400;p=2*np.pi*u*c.F;k=np.sinc(c.F[None]*c.dt[:,None])*c.w[:,None];return np.cos(p)*k,np.sin(p)*k,u
    def chi(sd):
        C,S,u=cols(sd);M=np.c_[C,S];q=np.linalg.lstsq(M.T@M,M.T@y,rcond=1e-10)[0];d_=2*np.pi*(q[n:]*C-q[:n]*S)*u;A=np.c_[M,d_-0];G=A.T@A;x=np.linalg.lstsq(G,A.T@y,rcond=1e-10)[0];return y@y-x@(A.T@y)
    for _ in range(2):
        base=chi(side);g=np.zeros(n)
        for j in range(n): s2=side.copy();s2[j]*=-1;g[j]=(chi(s2)-base)/c.unit**2*side[j]
        side=np.where(g>=0,1,-1)
    return g,(chi(np.ones(n))-chi(side))/c.unit**2,side
def make(seed):
    rng=np.random.default_rng(seed);b=c.twin();b.a=A1;b.solve(z,2,hold=True);n=len(b.F);C,S,_=b.cols(z);m=(C@b.p[:n]+S@b.p[n:])/b.w;q=b.r/b.w;L=72;i=np.arange(0,len(q)-L,L);n2=q.copy()
    for u,v in zip(i,rng.permutation(i)): n2[u:u+L]=q[v:v+L]
    D2={s:(b.t[sec==s],(m+n2)[sec==s],D[s][2]) for s in D};k=F.Clock(D2);k.a=A1;k.grow(F.far(k.t,P,T,ec,es),24);g,t,s=pref(k);return t,np.sort(g)[:4].round(1).tolist()
def two(c,z,side,hold=None):
    """two swings free"""
    a=np.array([51.5,45.]);n=len(c.F);f=c.F.copy();y=c.y*c.w
    for i in range(9):
        av=np.where(side>0,a[0],-a[1]);u=(c.t-c.t0)[:,None]-z[:,None]*av[None]/86400;p=2*np.pi*u*f;k=np.sinc(f[None]*c.dt[:,None])*c.w[:,None];M=np.c_[np.cos(p)*k,np.sin(p)*k];q=np.linalg.lstsq(M.T@M,M.T@y,rcond=1e-10)[0];r=y-M@q
        if i==8: break
        d_=2*np.pi*(q[n:]*M[:,:n]-q[:n]*M[:,n:]);J=-(d_*f)*z[:,None]/86400;A=np.c_[M,d_*u,J[:,side>0].sum(1),-J[:,side<0].sum(1)];V=np.linalg.pinv(A.T@A);x=V@(A.T@r);f=f+np.clip(x[2*n:3*n],-1e-3,1e-3);a=a+np.clip(x[-2:],-20,20)
    m=8;R=np.add.reduceat(r,np.arange(0,len(r),m))[:-1];un=np.sqrt(r@r/len(r))*max(1,np.sqrt((R**2).mean()/m/r.var()));return a,np.sqrt(np.diag(V)[-2:])*un,r@r/un**2
c=F.Clock(D);sec=np.concatenate([np.full(len(D[s][0]),s) for s in sorted(D)]);z=F.far(c.t,P,T,ec,es);c.a=50.;c.grow(z,24)
if __name__=='__main__':
    L=[];say=lambda v:(print(v,flush=True),L.append(v));g,t,side=pref(c);n=len(c.F);say(f'one star: swing {c.a:.1f} +- {c.err:.1f} s, no swing worse by {c.worse(z,0):.0f}; {len(D)} sectors')
    say('waves a day (ppt): better on the star hidden at the deeper eclipse (+) or on the other (-)');say('  '+'  '.join(f'{c.F[j]:.3f} ({1e3*np.hypot(c.p[j],c.p[j+n]):.2f}): {g[j]:+.0f}' for j in np.argsort(c.F)));say(f'two vibrating stars better than one by {t:.0f}')
    with ProcessPoolExecutor(4) as ex: R=sorted(v[0] for v in ex.map(make,range(24)))
    say('light made up with one vibrating star: '+' '.join(f'{v:.0f}' for v in R));a,e,x=two(c,z,side);say(f'both swings free: {a[0]:.0f} +- {e[0]:.0f} and {a[1]:.0f} +- {e[1]:.0f} s (Gaia 51.5 and 45.0)')
    for q in D: b=c.twin({k:v for k,v in D.items() if k!=q});v=two(b,F.far(b.t,P,T,ec,es),side)[0];say(f'  without sector {q}: {v[0]:.0f} and {v[1]:.0f}')
    open(H+'a104-output.txt','w').write('\n'.join(L)+'\n')
