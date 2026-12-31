"""R1565's third star from its eclipses alone: the best readings of free.py polished, the clock's swing, the period's error, the seasons, and the last year hidden.
python3 r1565.py   (needs free.py R1565 on a fine grid first; 2 min) -> r1565.json, r1565-output.txt"""
import os,sys,json,numpy as np,fit3 as F,free
from concurrent.futures import ProcessPoolExecutor
ROW='R1565'
def pol(a):
    x,drop,seed=a;s=free.Free(ROW,446.,.03,) if not drop else Cut(drop);g=np.random.default_rng(seed);lo,hi=s.bounds();x=np.clip(np.array(x)+(g.normal(size=18)*s.sg*.7 if seed else 0),lo+1e-6,hi-1e-6)
    for _ in range(3 if not drop else 2): c,x=F.lm(s.r2,x,s.sg,lo,hi,30,.3)
    return c,x.tolist()
class Cut(free.Free):
    def __init__(s,drop):
        super().__init__(ROW,446.,.03);k=~np.isin(s.sec,drop);f=k[s.id];E0,Tc=s.E0,s.Tc;new=np.cumsum(k)-1;s.t,s.y,s.e,s.ex=s.t[f],s.y[f],s.e[f],s.ex[f];s.id=new[s.id[f]];s.sec,s.kind,s.ob=s.sec[k],s.kind[k],s.ob[k];s.W=[w for w,q in zip(s.W,k) if q];s.o=np.argsort(s.t,kind='stable');s.io=np.argsort(s.o);s.A=[]
        for i in range(k.sum()): j=np.flatnonzero(s.id==i);x=s.t[j]-s.t[j].mean();s.A.append((j,np.linalg.qr(np.c_[np.ones(len(j)),x/np.ptp(x)]/s.e[j][:,None])[0]))
        s.gs=[np.flatnonzero(np.isin(s.id,np.flatnonzero(s.sec==u))) for u in np.unique(s.sec)]
def fix(a):
    x,P=a;s=free.Free(ROW,446.,.03);lo,hi=s.bounds();x=np.array(x);x[12]=P;x[13]*=1;f=lambda z:s.r2(np.insert(z,12,P));o=np.delete(np.arange(18),12);c,z=F.lm(f,x[o],s.sg[o],lo[o],hi[o],25,.3);return P,c
if __name__=='__main__':
    O=[];say=lambda *a:(print(*a),O.append(' '.join(map(str,a))));R=sorted(json.load(open(F.C+f'free-{ROW}.json')),key=lambda r:r[3])[:6]
    with ProcessPoolExecutor(4) as p:
        Q=sorted(p.map(pol,[(r[6],(),k) for r in R[:4] for k in(0,1)]),key=lambda q:q[0]);U=[]
        for q in Q:
            if q[0]<Q[0][0]+150 and all(abs(F.lean(np.array(q[1]))-F.lean(np.array(u[1])))>4 or abs(q[1][12]-u[1][12])>3 for u in U): U.append(q)
        json.dump(U,open(F.H+'r1565.json','w'));s=free.Free(ROW,446.,.03)
        for c,x in U: x=np.array(x);say(F.summary(s,c,x),f'P3 {x[12]:.2f}')
        x=U[0][1];pr=list(p.map(fix,[(x,x[12]+d) for d in(-3,-1.5,-.75,.75,1.5,3)]));say('chi2 by period:',', '.join(f'{P:.1f}:{c:.0f}' for P,c in pr),f'best {x[12]:.2f}:{U[0][0]:.0f}')
        late=tuple(int(v) for v in np.unique(s.sec) if v>=73);V=min(p.map(pol,[(U[i%len(U)][1],late,1+i) for i in range(8)]),key=lambda q:q[0]);y=np.array(V[1])
    say(f'without sectors {late[0]}-{late[-1]}: P3 {y[12]:.1f}, lean {F.lean(y):.0f}');m,Rr,L,o=s.allpass(y,s.t.min()-20,s.t.max()+20);d=s.dep(Rr,L,o);z=[]
    for w,ob in zip(s.W,s.ob):
        if w['s'] in late:
            a=(o[:,2]<0) if w['k']==0 else (o[:,2]>=0);j=abs(o[a,0]-ob[0]).argmin();z.append((w['s'],w['k'],1e3*ob[2],1e3*ob[3],1e3*d[a][j],1440*(o[a,0][j]-ob[0]),1440*ob[1]))
    for k,n in((0,'main'),(1,'second')): say(f'  {n}, sector: seen/foretold ppt (minutes off)',', '.join(f'{int(v[0])}: {v[2]:.0f}/{v[4]:.0f} ({v[5]:+.0f})' for v in z if v[1]==k))
    a=np.array([[ob[0],1440*(ob[0]-s.T0-(s.ph if ob[4] else 0)*s.P-round((ob[0]-s.T0-(s.ph if ob[4] else 0)*s.P)/s.P)*s.P),ob[4]] for ob in s.ob if ob[1]<.1]);say('clock, minutes off a steady one, from',*[f"{n} {a[a[:,2]==k,1].min():.0f} to {a[a[:,2]==k,1].max():.0f}" for k,n in((0,'main'),(1,'second'))])
    open(F.H+'r1565-output.txt','w').write('\n'.join(O)+'\n')
