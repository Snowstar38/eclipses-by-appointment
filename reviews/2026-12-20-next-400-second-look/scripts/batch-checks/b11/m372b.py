import sys;sys.path.insert(0,'/home/user/work/agent_scripts/b11')
from meas import *
tic='372102262'
t,f,s,g=load('12',tic);seg=s*100+g
P=18.33837;T0=3011.79292
def model(x,tc,T14,tau,depth):
    # symmetric trapezoid with ingress duration tau
    a=np.abs(x-tc);h=T14/2
    m=np.clip((h-a)/tau,0,1)
    return -depth*m
def fit_event(x,yv,tc0,T140=0.9,npoly=2):
    best=(np.inf,)
    for tc in tc0+np.arange(-0.12,0.1201,0.004):
        for T14 in np.arange(0.80,1.05,0.01):
            for tau in (0.06,0.09,0.12):
                m=model(x,tc,T14,tau,1.0)
                cols=[(x-tc0)**k for k in range(npoly+1)]+[m]
                A=np.vstack(cols).T;cf,*_=np.linalg.lstsq(A,yv,rcond=None)
                chi=((yv-A@cf)**2).sum()
                if chi<best[0]: best=(chi,tc,T14,tau,-cf[-1])
    return best
def errs(x,yv,tc0,b,npoly=2):
    # profile chi2 for tc and T14 separately
    chi0,tc,T14,tau,dep=b;dof=len(x)-npoly-4;s2=chi0/dof
    out=[]
    for which in ('tc','T14'):
        grid=np.arange(-0.06,0.0601,0.002);ch=[]
        for d in grid:
            bb=np.inf
            # re-optimise other param coarse
            for d2 in np.arange(-0.04,0.0401,0.004):
                tcc=tc+(d if which=='tc' else d2);TT=T14+(d if which=='T14' else d2)
                m=model(x,tcc,TT,tau,1.0);cols=[(x-tc0)**k for k in range(npoly+1)]+[m]
                A=np.vstack(cols).T;cf,*_=np.linalg.lstsq(A,yv,rcond=None);bb=min(bb,((yv-A@cf)**2).sum())
            ch.append(bb)
        ch=np.array(ch);ok=ch<chi0+s2
        out.append((grid[ok].max()-grid[ok].min())/2)
    return out
n0=int(np.floor((t.min()-T0)/P));n1=int(np.ceil((t.max()-T0)/P))
res=[]
for n in range(n0,n1+1):
    tc0=T0+n*P;m=(np.abs(t-tc0)<1.5)
    if m.sum()<30: continue
    # same segment only
    sg=np.bincount(seg[m]).argmax();m&=seg==sg
    x=t[m];yv=f[m]-1
    has_in=((x>tc0-1.3)&(x<tc0-0.55)).sum()>10;has_out=((x>tc0+0.55)&(x<tc0+1.3)).sum()>10
    b=fit_event(x,yv,tc0)
    e=errs(x,yv,tc0,b)
    print(f'n={n} s{s[m][0]} npts {m.sum()} pre {has_in} post {has_out}: tc={b[1]:.4f}+-{e[0]:.4f} (O-C {(b[1]-tc0)*1440:+.0f}+-{e[0]*1440:.0f} min) T14={b[2]*24:.1f}+-{e[1]*24:.1f} h tau={b[3]*24:.1f} h depth={b[4]*1e3:.2f} ppt rms {np.sqrt(b[0]/len(x))*1e3:.2f}')
    res.append((n,b[1],e[0],b[2],e[1],b[4],has_in and has_out,s[m][0]))
r=np.array([(a,b,c) for a,b,c,d,e_,f_,ok,_ in res if ok])
w=1/np.maximum(r[:,2],0.004)**2
A=np.vstack([np.ones(len(r)),r[:,0]]).T
cov=np.linalg.inv(A.T@(A*w[:,None]));cf=cov@(A.T@(w*r[:,1]))
resid=(r[:,1]-A@cf)*1440
print('linear ephemeris from fully covered events: T0',cf[0],'P',cf[1],'+-',np.sqrt(cov[1,1]),'chi2',(w*(r[:,1]-A@cf)**2).sum(),'dof',len(r)-2)
print('resid min:',' '.join(f'n{int(a)}:{b:+.0f}+-{c*1440:.0f}' for a,b,c in zip(r[:,0],resid,np.maximum(r[:,2],0.004))))
