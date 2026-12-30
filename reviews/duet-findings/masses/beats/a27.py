"""A27 (TIC 143198335, HD 63923): the brighter star's own beats against its velocity orbit in Gaia DR3, thirty waves on steady pitches through all sectors at once (a192.py's fit).  python3 a27.py -> a27-output.txt (1 min)"""
from velocities import *;import a192 as A9
T=143198335;o=EL.loc[T];K=1.222/o.K1
D=flat({s:r for s in range(1,99) if (r:=Q.lc(T,s)) is not None});x,y,q=[np.concatenate([v[i][:len(v[0])//n*n].reshape(-1,n).mean(1) if i<2 else np.full(len(v[0])//n,s) for s,v in D.items() for n in[1 if v[2]>.0055 else 3]]) for i in range(3)]
A9.orb=lambda u,a,**k: a*tau(u-k.get('turn',0.)*o.P,o)
L=[]
for start in(1.,0.):
    f=A9.Fit.__new__(A9.Fit);f.t,f.y,f.sec=x,y,q;f.w=np.empty(len(x))
    for s in np.unique(q): f.w[q==s]=1/np.std(y[q==s])
    f.F=[];f.a=start;f.grow(23);A=np.arange(-1,3.01,.2);c=np.array([f.solve(a,f.F,3)[0] for a in A]);n=len(x)/c.min();i=c.argmin();p=np.polyfit(A[i-2:i+3],c[i-2:i+3]*n,2);b=-p[1]/2/p[0]
    L.append(f"waves picked with {start:.0f} times Gaia's orbit: best {b:.2f} +- {p[0]**-.5:.2f} times; chi2 {c.min():.0f} ({len(x)} points), no delay +{(c[5]-c.min())*n:.0f}, the other star's side +{(c[0]-c.min())*n:.0f}")
    if start: L.append('   dates a quarter turn off: '+' '.join(f'+{(min(f.solve(a,f.F,3,turn=u)[0] for a in(0,.7,1.4))-c.min())*n:.0f}' for u in(.25,.75)));B=f.a
print('\n'.join(L));open(D6+'a27-output.txt','w').write('\n'.join(L)+'\n')
