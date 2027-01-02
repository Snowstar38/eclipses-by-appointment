"""TIC 86252824: three stars under gravity against Gaia's 23 velocities, sector 13's four eclipses and the silence of four later sectors.  Run in this folder.
python3 three.py 1 60 55; python3 three.py 100 300 170     starts SEED to SEED, seconds -> sol-SEED.json      then spread.py, show.py      (light.npz from cut.py)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,ctypes,json,time,numpy as np,gzip,csv
from multiprocessing import Pool
T=os.environ.get('TIP','../../tipping/');so=os.path.expanduser('~/.cache/duet-tipping/gravity.so')
if not os.path.exists(so): os.makedirs(os.path.dirname(so),exist_ok=True);os.system(f'gcc -O3 -march=native -ffast-math -shared -fPIC -o {so} {T}gravity.c -lm')
Lb=ctypes.CDLL(so);dp=ctypes.POINTER(ctypes.c_double);p_=lambda a:a.ctypes.data_as(dp);G=2.959122082855911e-4;RS=215.032;D=ctypes.c_double
from swing import t as tv,v as vv,s as sv
o=np.argsort(tv);tv,vv,sv=tv[o].copy(),vv[o].copy(),np.hypot(sv[o],.5)
Z=np.load('light.npz');t,f,b=Z['13'];EC=[1659.878,1666.641,1672.427,1679.189];W=[]
for c in EC:
    i=np.abs(t-c)<.75;o=i&(np.abs(t-c)>.36);q=np.polyfit(t[o]-c,f[o],1);y=f[i]/np.polyval(q,t[i]-c);W.append(np.c_[t[i],y,np.full(i.sum(),max(.0008,np.std(y[np.abs(t[i]-c)>.36])))])
W=np.concatenate(W);tl,yl,sl=W.T.copy();sl=np.hypot(sl,.02*(1-yl).clip(0));ID=np.repeat(range(4),[((np.abs(t-c)<.75)).sum() for c in EC]);ex=np.full(len(tl),.0208)
NUL={k:[(a,z) for a,z in [(Z[k][0][0],Z[k][0][-1])]] for k in('39','66','93','104')}
E0=1672.427;TC3=1000.
def kep(M,e):
    M=(M+np.pi)%(2*np.pi)-np.pi;E=M+e*np.sin(M)
    for _ in range(15): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return E,2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2))
def body(t,P,T,e,w,i,Om,mt):
    a=(G*mt*P*P/4/np.pi**2)**(1/3);E,nu=kep(2*np.pi*(t-T)/P,e);r=a*(1-e*np.cos(E));q=2*np.pi/P*a/np.sqrt(1-e*e);u=nu+w;vr=q*e*np.sin(nu);vt=q*(1+e*np.cos(nu));si,ci=np.sin(i),np.cos(i);cO,sO=np.cos(Om),np.sin(Om)
    A=np.array([cO*np.cos(u)-sO*np.sin(u)*ci,sO*np.cos(u)+cO*np.sin(u)*ci,-np.sin(u)*si]);B=np.array([-cO*np.sin(u)-sO*np.cos(u)*ci,-sO*np.sin(u)+cO*np.cos(u)*ci,-np.cos(u)*si]);return r*A,vr*A+vt*B
def tp(tc,P,e,w): nu=np.pi/2-w;E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));return tc-P*(E-e*np.sin(E))/2/np.pi
#       lnm1 lnm2 lnm3 lnR1 lnR2 lnJ L3 P1 dT h1 k1 i1 P3 T3 h3 k3 i3 node   ; T3 = the pair farthest, near TC3
STEP=np.array([.02,.02,.03,.01,.01,.02,.02,1e-4,1e-3,.002,.002,.002,.1,.5,.01,.01,.01,.01])
SC=STEP*20
def state(x):
    m=np.exp(x[:3]);e=np.hypot(x[9],x[10]);w=np.arctan2(x[10],x[9]);e3=np.hypot(x[14],x[15]);w3=np.arctan2(x[15],x[14]);M=m.sum();mb=m[0]+m[1]
    r,v=body(E0,x[7],tp(E0+x[8],x[7],e,w),e,w,x[11],x[17],mb);R,V=body(E0,x[12],tp(TC3+x[13],x[12],e3,w3),e3,w3,x[16],0.,M);C,c=R*m[2]/M,V*m[2]/M
    return m,np.concatenate([C+r*m[1]/mb,C-r*m[0]/mb,-R*mb/M,c+v*m[1]/mb,c-v*m[0]/mb,-V*mb/M])
def run(x,T,exv,h=.11):
    m,st=state(x);R=np.array([np.exp(x[3]),np.exp(x[4]),.9*m[2]]);k=(R[1]/R[0])**2;J=np.exp(x[5]);L=np.array([1.,J*k,abs(x[6])*(1+J*k)*.5,abs(x[6])*(1+J*k)*.5]);L[2]=0.;L[3]=abs(x[6])*(1+J*k);ld=np.array([.35,.4,.4]);T=np.ascontiguousarray(T,float);n=len(T);o=np.empty(n);rv=np.empty((n,3));z=np.empty((n,2));Lb.run(p_(m),p_(st),D(E0),D(h),p_(T),p_(exv),n,p_(R),p_(L),p_(ld),p_(o),p_(rv),p_(z));return o,rv,z
def passes(x,t1,h=.11,n=4000): m,st=state(x);o=np.empty((n,3));k=Lb.passes(p_(m),p_(st),D(E0),D(h),D(t1),n,p_(o));return o[:k].copy()
def gapdepth(x,gap,sg):     # rough: how far into eclipse, in units of summed radii
    return np.maximum(0,(np.exp(x[3])+np.exp(x[4])-gap)/np.exp(x[4]))
def res(x,parts=False,null=True):
    if not(.3<np.exp(x[0])<4 and np.hypot(x[9],x[10])<.5 and np.hypot(x[14],x[15])<.75 and x[12]>60): return np.full(len(tv)+len(tl)+4+18,1e3) if not parts else None
    _,rv,_=run(x,tv,np.zeros(len(tv)));g=rv[:,0];w=1/sv**2;ga=((vv-g)*w).sum()/w.sum();a=(vv-g-ga)/sv
    o,_,_=run(x,tl,ex);r=(yl-o)
    for j in range(4):
        i=ID==j;A=np.c_[np.ones(i.sum()),tl[i]-EC[j]];r[i]-=A@np.linalg.lstsq(A,r[i],rcond=None)[0]
    b=r/sl;q=passes(x,4206.) if null else np.zeros((0,3));d=gapdepth(x,q[:,1],q[:,2]);c=np.array([10*max([0]+[y for T,y in zip(q[:,0],d) if a_-.1<T<z_+.1]) for k in NUL for a_,z_ in NUL[k]])
    m=np.exp(x[:3]);R=np.exp(x[3:5]);l3=min((m[2]/1.9)**4*.8,3.)
    pr=np.array([(m[0]-1.9)/.2,(R[0]-2.6)/.5,np.log(R[1]/(m[1]**.85*1.05))/.15,(x[6]-l3)/(.1+.4*l3),(x[5]-np.log((m[1]/m[0])**2.0))/.5]+[0.]*13)
    return (a,b,c,pr,ga) if parts else np.r_[a,b,c,pr]
def lm(x,it=40,tol=.02,null=True,verbose=False):
    fn=lambda x:res(x,null=null);f=fn(x);mu=.01;n=len(x)
    for k in range(it):
        J=np.array([(fn(x+np.eye(n)[i]*STEP[i]*.1)-f)/(STEP[i]*.1) for i in range(n)]).T*SC;H=J.T@J;g=J.T@f;ok=False
        for _ in range(7):
            d=-np.linalg.solve(H+mu*np.diag(np.diag(H)+1),g)*SC;nf=fn(x+d)
            if nf@nf<f@f: dn=f@f-nf@nf;x=x+d;f=nf;mu=max(mu/6,1e-7);ok=True;break
            mu*=6
        if not ok or dn<tol: break
    return x,f@f
def start(a):
    seed=a;g=np.random.default_rng(seed);s1=g.choice([-1,1]);e3=.21;i3=np.arccos(g.uniform(-.85,.85));x=np.array([np.log(1.9),np.log(1.1),np.log(1.35/np.sin(i3)**1.1),np.log(2.6),np.log(1.2),-1.,.3,12.549+g.normal(0,.004),0.,.01*g.normal(),.01*g.normal(),np.pi/2+s1*.06,252.7+g.normal(0,3),0.,.03,.2,i3,g.uniform(-np.pi,np.pi)])
    # the outer date from the velocities' own fit, any phase tried
    b=None
    for ph in np.linspace(0,252,9)[:-1]:
        y=x.copy();y[13]=ph;r=res(y,null=False);r=(r[:23]**2).sum()
        if b is None or r<b[0]: b=(r,y)
    x,c=lm(b[1],14,1,null=False);x,c=lm(x,16,.5,null=True);return c,x
if __name__=='__main__':
    t0=time.time();x=start(0);print(time.time()-t0,x[0])
    S=range(int(sys.argv[1]),int(sys.argv[2]))
    with Pool(4) as p:
        R=[]
        for r in p.imap_unordered(start,S,chunksize=1):
            R.append(r)
            if time.time()-t0>float(sys.argv[3]): p.terminate();break
    R.sort(key=lambda r:r[0]);json.dump([[c,list(x)] for c,x in R],open(f'sol-{sys.argv[1]}.json','w'));print(len(R),'n data',len(tv)+len(tl))
    for c,x in R[:12]: a,b,n,pr,ga=res(x,True);print('%.1f rv %.1f light %.1f null %.1f prior %.1f'%(c,a@a,b@b,n@n,pr@pr),np.round(np.exp(x[:5]),2),np.round(x[5:],3))
