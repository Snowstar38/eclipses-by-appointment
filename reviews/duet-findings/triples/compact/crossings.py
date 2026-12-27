"""When does the third star of a compact triple pass each star of its pair on the sky?  The clock solution (solutions.json) and 60 draws from its fitted errors, all orbits edge-on, run to 2027; middle and spread of each passage in a window of days.
F: the third star in front; B: behind.   Run from the repository root:
  python3 reviews/duet-findings/triples/compact/crossings.py R4769 3060 3085 4395 4475 > reviews/duet-findings/triples/compact/crossings-output.txt"""
import sys;A0=sys.argv;sys.argv=['x'];import os;D=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[D,D+'..'];import clock as C,a73_photodyn as A,json,math,numpy as np
r=A0[1];W=[(float(a),float(b)) for a,b in zip(A0[2::2],A0[3::2])];Z=json.load(open(C.SOL));b='01'[int(Z.get(f'{r}:1',[1e9])[0]<Z.get(f'{r}:0',[1e9])[0])];y0=np.array(Z[f'{r}:{b}'][1]);F=C.Fit(r);F.cal(y0);b=int(b)
hs=np.array([2e-5,2e-4,2e-3,.02,5e-4,5e-4,5e-4]);f=lambda y:F.res(y,b);J=np.array([(f(y0+h*e)-f(y0-h*e))/2/h for h,e in zip(hs,np.eye(7))]).T;V=np.linalg.inv(J.T@J);rng=np.random.default_rng(4);print(r,'errors of',' '.join('%s %.3g'%z for z in zip(('h1','k1','P2','Tp','ec','es','m3/M'),np.sqrt(np.diag(V)))))
def passes(y):
    F.kap=0;F.cal(y);h1,k1,P2,Tp,ec,es,m3=y;P1=F.Pm*(1+F.kap*m3);m,X,U=C.setup(P1,F.T1,h1,k1,P2,Tp,math.hypot(ec,es),math.atan2(es,ec),m3*F.M,F.M,F.q);H=P1/32;O={}
    a=[A.track(X.copy(),U.copy(),m,s*H,int(max(n,1)/H)+3)[0] for s,n in((-1,F.T1-min(w[0] for w in W)),(1,max(w[1] for w in W)-F.T1))];x=np.r_[a[0][:0:-1],a[1]];t=F.T1+H*(np.arange(len(x))-len(a[0])+1)
    for i in(0,1):
        d=x[:,2,0]-x[:,i,0];q=np.flatnonzero(d[1:]*d[:-1]<0);T=t[q]+H*d[q]/(d[q]-d[q+1])
        for (lo,hi) in W:
            for s in(1,-1): O[i,lo,s]=[v for v,k in zip(T,q) if lo<v<hi and np.sign(x[k,2,2]-x[k,i,2])==s]
    return O
B=passes(y0);S=[passes(y) for y in rng.multivariate_normal(y0,V,60)]
iso=lambda t:str(np.datetime64('2014-12-08T12:00')+np.timedelta64(int(round(t*1440)),'m')).replace('T',' ')
for k,v in B.items():
    for j,t in enumerate(v): q=[s[k][j] for s in S if len(s[k])==len(v)];print(f"  third star {'in front of' if k[2]>0 else 'behind'} star {k[0]+1}: BTJD {t:.2f} +- {np.std(q):.2f} ({iso(t)} UTC), {len(q)} of 60 draws alike")
