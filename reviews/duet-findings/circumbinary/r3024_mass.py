"""How heavy R3024's crossing body can be: its pull would shift the pair's eclipses.
Every primary in the QLP light (sectors 16, 56, 57, 83, 84) timed with one shape; then three-body runs (triples/a73_photodyn.py's integrator) of the pair with a body on each orbit that joins the two dips, in front of star 1 at both, with free pair period, epoch, e and omega (Gaia DR4 and the eclipse's shape as priors) and outer eccentricity 0, 0.15 and 0.3 with six periastron angles; chi2 of the times against the body's mass.
Run from the repository root:  python3 reviews/duet-findings/circumbinary/r3024_mass.py"""
import os,sys,math,numpy as np
from multiprocessing import Pool
from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','triples')];import r3024_planet as R,a73_photodyn as A
PB,T0=R.PB,R.T0
def trap(t,c,d,w,g): return 1-d*np.clip((w/2-np.abs(t-c))/(w/2*g),0,1)
def times():
    S=[]
    for s,(t,f) in R.L.items():
        for n in range(-90,60):
            c=T0+n*PB;k=np.abs(t-c)<.45
            if k.sum()<20 or (np.abs(t[k]-c)<.1).sum()<.6*.2/np.median(np.diff(t[k])) or (t[k]<c-.17).sum()<4 or (t[k]>c+.17).sum()<4: continue
            S.append((s,n,t[k],f[k]))
    m=len(S);ex={16:1/48.}
    def F(q,full=False):
        r=[];d,w,g=q[:3]
        for i,(s,n,t,f) in enumerate(S):
            u=np.mean([trap(t+x*np.median(np.diff(t)),T0+n*PB+q[3+i],d,w,g) for x in(-.33,0,.33)],0);B=np.c_[u,u*(t-t.mean())];z,*_=np.linalg.lstsq(B,f,rcond=None);r.append((f-B@z)/ER[i])
        return np.concatenate(r)
    ER=np.ones(m);q=least_squares(F,[.027,.257,.2]+[0]*m,x_scale=[.001,.005,.05]+[.001]*m)
    j=0
    for i,(s,n,t,f) in enumerate(S): r=q.fun[j:j+len(t)];j+=len(t);b=np.floor(t*48);v=np.array([r[b==x].mean() for x in np.unique(b)]);ER[i]=max(r.std(),v.std()*math.sqrt(len(t)/len(v)))
    q=least_squares(F,q.x,x_scale=[.001,.005,.05]+[.001]*m);e=np.sqrt(np.diag(np.linalg.pinv(q.jac.T@q.jac)))
    return [(s,n,T0+n*PB+q.x[3+i],e[3+i]) for i,(s,n,_,_) in enumerate(S)]
def run(a):
    ev,P2,m3,e2,w2=a;TT=np.array([x[2] for x in ev]);TE=np.array([x[3] for x in ev]);A.T0R=2827.0
    def F(q):
        p=[q[0],q[1],q[2],q[3],89.6,P2+q[4],2827.19+q[5],e2*math.cos(w2),e2*math.sin(w2),90.,0.,m3,1.0375,.191];x,v,m=state(p);h=min(.16,P2/300);Xp,Vp=A.track(x,v,m,h,int(790/h));Xm,Vm=A.track(x,v,m,-h,int(1090/h));r=[]
        for t,e in zip(TT,TE): tc,_,k=meet(t,Xp,Vp,Xm,Vm,h);r.append((t-tc)/e if k>0 else 50.)
        r+=[(q[2]+.15)/.05,(q[3]+.168)/.05,(q[4])/(.004*P2/50),q[5]/.4];return np.array(r)
    try: b=least_squares(F,[PB,2831.734,-.15,-.168,0,0],x_scale=[1e-4,1e-3,.02,.02,.05,.2],max_nfev=25);return (P2,m3,e2,w2,2*b.cost)
    except Exception: return (P2,m3,e2,w2,1e9)
def state(p):
    A.T0R=2827.0;return _state(p,False)
_state=A.state.__wrapped__ if hasattr(A.state,'__wrapped__') else A.state
def meet(t,Xp,Vp,Xm,Vm,h): return A.meet(t-2827.0+A_T0,Xp,Vp,Xm,Vm,h)[0]+2827.0-A_T0,0,1.
A_T0=3453.5      # the jitted meet() keeps the reference time it is compiled with, so it is compiled here, before T0R moves
A.T0R=A_T0;_t=A.track(*A._W,.1,30);A.meet(A_T0+1,*_t,*_t,.1)
if __name__=='__main__':
    ev=times();x=np.array([e[1] for e in ev]);y=np.array([e[2] for e in ev]);s=np.array([e[3] for e in ev]);p=np.polyfit(x,y,1,w=1/s);o=1440*(y-np.polyval(p,x));print('primaries: sector, cycle, BTJD, O-C and error (min)')
    for e,q in zip(ev,o): print('  %d %d %.5f %+.2f %.2f'%(e[0],e[1],e[2],q,1440*e[3]))
    print('chi2 %.1f for %d about P %.6f d'%(np.sum((o/1440/s)**2),len(ev)-2,p[0]),flush=True)
    MJ=1/1047.6;PS=[744.,371.9,248.5,186.3,149.0,124.2,93.1];MS=[.5,2,4,8,16,32,64,80,120]
    J=[(ev,P,m*MJ,e2,w) for P in PS for m in MS for e2,ws in((0.,[0.]),(.15,np.arange(6)*math.pi/3),(.3,np.arange(6)*math.pi/3)) for w in ws]
    with Pool(4) as pool: Z=pool.map(run,J,chunksize=6)
    print('least chi2 of the times (over outer e 0, 0.15 and 0.3) by outer period and mass in Jupiters:');print('  P2     '+''.join('%8g'%m for m in MS))
    for P in PS: print('  %6.1f '%P+''.join('%8.1f'%min(z[4] for z in Z if z[0]==P and abs(z[1]-m*MJ)<1e-9) for m in MS))
