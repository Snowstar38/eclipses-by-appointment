"""How much of the dying star's gas did the giants keep?  Two made-up peoples of giants, ordinary and fed, are weighed with FLAME's own scatter and set against the real ones: spread of W by FLAME weight, and how the fed ones' weights are spread.
Donors of 0.85-2.5 Msun (power -2.3), partners 0.3-1 of them, births even over 12.5 Gyr; the donor leaves 0.43 Msun; the partner keeps a share of the rest, is set back in its life by it (as in ../fed.py), and is seen when it is a giant.  Spread of W grows as age^0.441, its scale and FLAME's scatter set on the ordinary giants alone.
python3 kept.py > kept-output.txt   (40 s)"""
import numpy as np,sys;from fed_giants import g,sp,er,like,c0
M0=np.array([.8,.85,.9,.95,1.,1.1,1.2,1.3,1.5,1.7,2.,2.5,3.,4.]);T0=np.array([19,15.2,12.3,10.,8.4,5.9,4.4,3.5,2.3,1.65,1.05,.6,.37,.17])     # Gyr to the giant branch's end at [M/H] -0.2
life=lambda m:np.exp(np.interp(np.log(m),np.log(M0),np.log(T0)));stay=lambda m:np.interp(m,[1.,1.8,2.1,2.5,3.,4.],[.15,.13,.25,.18,.1,.04])  # and how long it shines as a giant like these
B=np.array([.9,1.1,1.3,1.5,1.7,1.9,2.2,2.6]);r=np.random.default_rng(3);N=3000000
def imf(a,b,n): return (a**-1.3-r.uniform(size=n)*(a**-1.3-b**-1.3))**(-1/1.3)
def pick(m,t,w): k=r.uniform(size=len(m))<w*(t<12.5);return m[k],t[k]
def fed(keep,qmax,old=12.5):
    a=imf(.85,2.5,N);b=a*r.uniform(.3,1,N);td=life(a);k=(td<old)&(a<qmax*b);a,b,td=a[k],b[k],td[k];m=b+keep*(a-.43);k=(m>.85)&(m<4);a,b,td,m=a[k],b[k],td[k],m[k];l=life(m);t=td+l*np.clip(1-td/life(b)*b/m,.02,1);return pick(m,t,stay(m)/.25)
def see(m,t,s,c,A=1.): f=A*m*10**r.normal(0,s,len(m));return [np.sqrt(np.mean(c*c*(t[k]/10)**.882)) if k.sum()>100 else np.nan for k in((f>=u)&(f<v) for u,v in zip(B[:-1],B[1:]))],np.histogram(f,B)[0]
def real(q): return np.array([sp(q.W[q.m_rvs.between(u,v)]) for u,v in zip(B[:-1],B[1:])]),np.array([er(q.W[q.m_rvs.between(u,v)].values) for u,v in zip(B[:-1],B[1:])]),np.histogram(q.m_rvs,B)[0]
z=g[g.period.between(400,950)&(g.e<.14)&(g.p>.75)];o=c0[c0.period.between(300,2000)];so,eo,ho=real(o);sf,ef,hf=real(z);mo=imf(.85,4,N);to=life(mo);mo,to=pick(mo,to,stay(mo)/.25)
best=min(((((np.array(see(mo,to,s,c)[0])-so)**2/(eo**2+1)).sum(),s,c) for s in(.03,.05,.07,.09,.11,.13,.15) for c in np.arange(20,40,1.)));s,c=best[1:];print('ordinary giants, spread of W by FLAME weight',B.tolist(),'\n   seen',so.round(1).tolist(),'\n   made',np.round(see(mo,to,s,c)[0],1).tolist(),f' with a scatter of {s} dex and {c:.0f} km/s at 10 Gyr')
print('fed giants\n   seen',sf.round(1).tolist(),'+-',ef.round(1).tolist(),' shares by weight',(hf/hf.sum()).round(2).tolist())
for qm in(1.2,1.5,2.,9.):
    for keep in(0,.15,.3,.45,.6,.8,1.):
        m,t=fed(keep,qm);w,h=see(m,t,s,c);w=np.array(w);h=h/h.sum();x=((w-sf)**2/(ef**2+1))[np.isfinite(w)].sum();print(f'   donor up to {qm} times its partner, keeps {keep:.2f}: spread',w.round(1).tolist(),' shares',h.round(2).tolist(),f' chi2 of the spread {x:.0f}; weights off by {abs(h-hf/hf.sum()).sum()/2:.2f}; mean true weight {m.mean():.2f}, median age {np.median(t):.1f} Gyr')
