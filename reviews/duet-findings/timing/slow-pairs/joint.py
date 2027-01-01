"""R2937 from both sides at once, climbing from many starts: the light of its eclipses in TESS (tilt.py) and Gaia DR4's velocities of its two stars (velocities.py).
python3 joint.py 353 356 1    (a minute)  -> joint-R2937.json, a line for each wide period (Levenberg-Marquardt), started where Gaia's velocities alone put both orbits
python3 joint.py report     -> the best with errors and the next eclipses"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,time,ctypes,numpy as np,pandas as pd,velocities as V,tilt as T
from multiprocessing import Pool
F=T.H+'joint-R2937.json';cd=ctypes.c_double;NV=len(V.v)
LO=np.array([.985,-.6,-.85,-.85,-5,np.log(100),-50,-.8,-.8,-.9,-1.5,-.2,-6.,-6.,-3,0,-.7]);HI=np.array([1.02,.6,.85,.85,1.2,np.log(3000),50,.8,.8,.9,1.5,.2,-2.5,-2.5,1.5,.8,.3]);ST=np.array([1e-6,1e-4,1e-4,1e-4,1e-3,1e-5,1e-3,1e-3,1e-3,2e-3,2e-3,2e-4,1e-3,1e-3,1e-2,3e-3,1e-3])
def vel(s,x):
    m,st,R,L=np.empty(3),np.empty(18),np.empty(3),np.empty(4);T.Lb.stl_(ctypes.byref(s.d),T.p_(x),T.p_(m),T.p_(st),T.p_(R),T.p_(L));o=np.empty((NV,18));T.Lb.states(T.p_(m),T.p_(st),cd(s.Ec+s.off),cd(s.d.h),T.p_(V.VT),NV,T.p_(o));k=-1731.45684;a,b=k*o[:,11],k*o[:,14]
    if V.FL: a,b=b,a
    return a,b
def res(s,x,wv=1.,wl=1.,tm=False):
    x=np.ascontiguousarray(x,float);c,q,m=s.chi(x)
    if c>=1e8: return None
    a,b=vel(s,x);A,B=V.V1-a,V.V2-b;g=(A+B).mean()/2;e=np.hypot(x[2],x[3]);e3=np.hypot(x[7],x[8]);d=s.d
    p=[x[4]*.5,max(0,e3-.4)/.15,(e-d.eg)/d.se,x[16]/.5,x[15]/.15,x[9]/.4,x[10]/.5]
    return np.concatenate([(s.y-m)/s.e*wl,(A-g)/2*wv,(B-g)/2*wv,p])
E_=pd.read_csv(T.H+'eclipses.csv');E_=E_[(E_.row=='R2937')&E_.use.astype(bool)&(E_.kind==0)].mid.values
CI=[.065]      # the pair's cos i while the light is left out
def res_t(s,x,wv=1.):
    """main eclipses' times (good to 4 min) and the velocities, the light left out"""
    import predict as P
    x=np.ascontiguousarray(x,float);e=np.hypot(x[2],x[3]);e3=np.hypot(x[7],x[8])
    if e>.8 or e3>.8: return None
    a=P.passes(s,x,E_.min()-20);b=P.passes(s,x,E_.max()+20);t=np.sort(np.r_[a[0][a[2]==0],b[0][b[2]==0]])
    if len(t)<20: return None
    d=np.array([t[abs(t-q).argmin()]-q for q in E_])/.003;A,B=vel(s,x);A,B=V.V1-A,V.V2-B;g=(A+B).mean()/2
    return np.concatenate([d,(A-g)/2*wv,(B-g)/2*wv,[x[4]*.5,(e-s.d.eg)/s.d.se,x[16]/.5,x[9]/.05,x[10]/.05,(x[11]-CI[0])/.002]])
def climb(s,x,n=40,wv=1.,res=None,free=range(17)):
    res=res or globals()['res'];r=res(s,x,wv)
    if r is None: return 1e9,x
    c=r@r;lam=1e-2
    for _ in range(n):
        J=[]
        for j in range(17):
            if j not in free: J.append(0*r);continue
            y=x.copy();h=ST[j] if x[j]+ST[j]<HI[j] else -ST[j];y[j]+=h;u=res(s,y,wv);J.append((u-r)/h if u is not None else 0*r)
        J=np.array(J).T;g=J.T@r;H=J.T@J;D=np.diag(H)+1e-9*np.diag(H).max()*0+1e-12;ok=False
        for _ in range(7):
            y=np.clip(x-np.linalg.lstsq(H+lam*np.diag(D),g,rcond=None)[0],LO+1e-9,HI-1e-9);u=res(s,y,wv);cu=u@u if u is not None else 1e9
            if cu<c: ok=True;dc=c-cu;x,r,c=y,u,cu;lam=max(lam/5,1e-8);break
            lam*=6
        if not ok or dc<1e-3*max(1,c*1e-3): break
    return c,x
def job(a):
    P3,x0,dM=a;V.set_(V.W,V.FL);s=T.S('R2937');x=np.array(x0,float);x[6]+=dM;x[5]=np.log(P3);c0,x=climb(s,x,60,1.,res_t)
    if c0<600:      # then the stars' sizes, lean and light on that orbit, then everything, the light given its full weight by steps
        Y=[]
        for ci in(.045,.055,.065,.075,.085,.1):
            for r1,r2 in((.025,.025),(.03,.03),(.036,.036),(.043,.043),(.045,.03),(.03,.045)):
                y=x.copy();y[9]+=ci-y[11];y[11]=ci;y[12:16]=np.log(r1),np.log(r2),0.,.1;y[16]=min(max(y[16],-.2),.2);Y.append(climb(s,y,12,1.,lambda s,x,wv:res(s,x,1.,.1),[9,11,12,13,14,15]))
        Y.sort(key=lambda q:q[0]);Z=[]
        for _,y in Y[:3]:
            for w in(.1,.3,1.): cc,y=climb(s,y,20,1.,lambda s,x,wv:res(s,x,1.,w))
            Z.append((cc,y))
        x=min(Z,key=lambda q:q[0])[1]
    return P3,s.chi(x)[0],x.tolist(),c0
def report():
    """errors, and the next eclipses"""
    import predict as P
    V.set_(V.W,V.FL);s=T.S('R2937');c,y=climb(s,np.array(json.load(open(F))[0]),40);r=res(s,y);K=np.array([(res(s,y+ST*(np.arange(17)==j))-r)/ST[j] for j in range(17)]).T;C=np.linalg.pinv(K.T@K)*max(1,c/380);e=np.sqrt(np.diag(C));print('best of all: '+V.say(s,y));m3=V.W*np.exp(y[4]);print('stars %.2f, %.2f and %.2f +- %.2f Msun; wide orbit %.2f +- %.2f d; pair cos i %.3f +- %.3f'%(V.W/(1+np.exp(y[16])),V.W-V.W/(1+np.exp(y[16])),m3,m3*e[4],np.exp(y[5]),np.exp(y[5])*e[5],y[11],e[11]))
    a,b=vel(s,y);A,B=V.V1-a,V.V2-b;g=(A+B).mean()/2;print('velocities miss by %.2f and %.2f km/s; the whole at %.1f km/s'%(np.std(A-g),np.std(B-g),g));L=np.linalg.cholesky(C+1e-18*np.eye(17));N={0:[],1:[]}
    for z in [y]+[y+L@np.random.default_rng(i).normal(size=17) for i in range(30)]:
        t,q,k,R,_=P.passes(s,z,4800.)
        for w in(0,1): j=(k==w)&(t>4407.4);N[w].append(np.r_[t[j][:4],q[j][:4]])
    for w in(0,1): a=np.array(N[w]);print('next','main' if w==0 else 'other conjunction',[(P.day(a[0,i]),'+- %.2f h'%(np.std(a[1:,i])*24),'gap %.2f of the summed radii'%a[0,4+i]) for i in range(4)])
    json.dump([y.tolist()],open(F,'w'))
if __name__=='__main__':
    if sys.argv[1:]==['report']: report();sys.exit()
    lo,hi,step=map(float,sys.argv[1:4]);t=time.time();B=json.load(open(T.H+'tilt-R2937.json'))[:1];J=[];s0=T.S('R2937')
    # the velocities alone (two Kepler orbits) give, for BTJD 900: pair e 0.192, w 97; wide e 0.42, w 61, mean anomaly 2.86
    for P3 in np.arange(lo,hi,step):
        for w in np.radians([97,115]):
            for b in B:
                x=np.array(b,float);x[0]=1.;x[1]=0.;x[2:4]=.192*np.cos(w),.192*np.sin(w);x[4]=np.log(.3);x[7:9]=.42*np.cos(np.radians(61)),.42*np.sin(np.radians(61));x[6]=(2.86+2*np.pi*(s0.Ec+s0.off-900)/P3+np.pi)%(2*np.pi)-np.pi;J.append((P3,x.tolist(),0.))
    with Pool(4) as p: R=p.map(job,J,chunksize=1)
    V.set_(V.W,V.FL);s=T.S('R2937');A=sorted(R,key=lambda r:r[1]);old=json.load(open(F)) if os.path.exists(F) else []
    for P3,c,x,c0 in A[:8]: print('from %.1f, times and velocities %.0f: '%(P3,c0)+V.say(s,np.array(x)))
    print(len(J),'starts',round(time.time()-t));json.dump(sorted(old+[x for _,_,x,_ in A[:10]],key=lambda x:s.chi(np.array(x))[0])[:20],open(F,'w'))
