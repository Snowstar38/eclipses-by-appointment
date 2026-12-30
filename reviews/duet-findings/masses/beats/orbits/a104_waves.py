"""A104: does each wave swing as light travel says?  Light travel delays every wave of a star by the same seconds; a tide that pushes the waves once an orbit pushes each by its own amount.
Each wave is put on one star with the swing that Gaia DR4's 27 double-lined velocities give (49.8 and 42.9 s; Earthshine's fit), then freed, and the gain is held against light made up with those swings.
python3 a104_waves.py -> a104-waves-output.txt (4 min on 4 cores)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import numpy as np,a104 as X
from concurrent.futures import ProcessPoolExecutor
c,z,H=X.c,X.z,X.H;n=len(c.F);K1,K2=49.8,42.9;y0=c.y*c.w
def fit(y,held=None,free=False,rounds=5):
    A=np.zeros(n);f=c.F.copy();h=np.zeros(n) if held is None else held;V=None
    for i in range(rounds):
        u=(c.t-c.t0)[:,None]-z[:,None]*(h+A)[None]/86400;p=2*np.pi*u*f;s=np.sinc(f[None]*c.dt[:,None])*c.w[:,None];M=np.c_[np.cos(p)*s,np.sin(p)*s];q=np.linalg.lstsq(M.T@M,M.T@y,rcond=1e-10)[0];r=y-M@q
        if i==rounds-1: break
        d=2*np.pi*(q[n:]*M[:,:n]-q[:n]*M[:,n:]);B=np.c_[M,d*u] if not free else np.c_[M,d*u,-(d*f)*z[:,None]/864];V=np.linalg.pinv(B.T@B,rcond=1e-11);x=V@(B.T@r);f=f+np.clip(x[2*n:3*n],-1e-3,1e-3)
        if free: A+=100*np.clip(x[3*n:],-1.5,1.5)
    return A,(100*np.sqrt(np.abs(np.diag(V)[3*n:]))*c.unit if free else None),r@r/c.unit**2,(M@q)/c.w,r/c.w
def gain(y):
    A,e,own,_,_=fit(y,None,True);s=np.where(abs(A-K1)<abs(A+K2),K1,-K2);b=fit(y,s,rounds=4)[2]
    for j in np.argsort(-e):                   # each wave on the star that suits it better
        t=s.copy();t[j]=-K2 if s[j]==K1 else K1;v=fit(y,t,rounds=4)[2]
        if v<b: s,b=t,v
    return b-own,s,A,e
R0=gain(y0)
def made(seed):
    rng=np.random.default_rng(seed);_,_,_,m,res=fit(y0,R0[1],rounds=4);L=72;i=np.arange(0,len(res)-L,L);q=res.copy()
    for u,v in zip(i,rng.permutation(i)): q[u:u+L]=res[v:v+L]
    return gain((m+q)*c.w)[0]
if __name__=='__main__':
    g,s,A,e=R0;L=['waves a day: swing of each alone (s), and the star it suits (+50 the one hidden at the deeper eclipse, -43 the other)','  '+'  '.join(f'{c.F[j]:.3f}: {A[j]:+.0f} +- {e[j]:.0f} ({s[j]:+.0f})' for j in np.argsort(c.F)),f'each wave with its own swing beats the velocities\' swings by {g:.0f} in chi2 for {n} waves']
    with ProcessPoolExecutor(4) as ex: S=np.sort(list(ex.map(made,range(100))))
    L.append(f'light made up with the velocities\' swings, 100 tries: median {np.median(S):.0f}, 95th {S[94]:.0f}, highest {S[-1]:.0f}; {(S>=g).sum()} reach the real one');print('\n'.join(L));open(H+'a104-waves-output.txt','w').write('\n'.join(L)+'\n')
