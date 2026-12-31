"""How heavy the body that crossed R611 can be.  Three stars under gravity: the pair as Gaia and the eclipses give it, the body in front of star 1 at BTJD 4388.675 on orbits of 60-700 d.  Its pull on the eclipse times grows in step with its mass, so one light body gives the pattern and the times give the size.
python3 mass.py > mass-output.txt   (needs gcc)   -> mass.csv"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,ctypes,numpy as np,pandas as pd
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/';so=os.path.expanduser('~/.cache/duet-tipping/r611-three.so')
if not os.path.exists(so): os.makedirs(os.path.dirname(so),exist_ok=True);os.system(f'gcc -O3 -shared -fPIC {H}three.c -o {so} -lm')
lib=ctypes.CDLL(so);lib.run.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_double,ctypes.c_double,ctypes.c_int,ctypes.c_void_p,ctypes.c_int]
G=2.9591220828559e-4;PB,T0=12.773378,2973.259816;M1,M2=.947,.357;TD=4388.675
def kep(M,e):
    E=M+e*np.sin(M)
    for _ in range(50): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return E
def rel(P,e,w,i,Om,nu,m):   # body relative to the centre, z to the observer; body in front at nu=90-w.. (w = the body's own)
    a=(G*m*P*P/4/np.pi**2)**(1/3);r=a*(1-e*e)/(1+e*np.cos(nu));h=np.sqrt(G*m*a*(1-e*e));u=nu+w;cu,su=np.cos(u),np.sin(u);ci,si=np.cos(i),np.sin(i)
    # in-plane axes: x along node, y' tilted: in front (z>0) at u=90
    X=np.array([r*cu,-r*su*ci,r*su*si]);vr=G*m/h*e*np.sin(nu);vt=h/r;V=np.array([vr*cu-vt*su,-(vr*su+vt*cu)*ci,(vr*su+vt*cu)*si]);c,s=np.cos(Om),np.sin(Om);R=np.array([[c,-s,0],[s,c,0],[0,0,1]]);X,V=R@X,R@V;return X,V
EI,WI=.240,np.radians(209.5)       # star 1's omega; star 2's is +180
def ecc():   # e and omega that also put the second eclipse at 0.36824
    from itertools import product
    return EI,WI
def mean(nu,e): E=2*np.arctan(np.sqrt((1-e)/(1+e))*np.tan(nu/2));return E-e*np.sin(E)
def inner(t,e=EI,w1=WI):
    w=w1;nu0=np.pi/2-w;M=mean(nu0,e)+2*np.pi*(t-T0)/PB;E=kep(np.mod(M,2*np.pi),e);nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));return rel(PB,e,w,np.pi/2,0.,nu,M1+M2)
def second(e,w1): w=w1;return ((mean(np.pi*1.5-w,e)-mean(np.pi/2-w,e))/2/np.pi)%1
def times(P3,m3,e3,w3,dinc,OmM,e=EI,w1=WI):
    X,V=inner(TD,e,w1);Mt=M1+M2;x1,v1=-M2/Mt*X,-M2/Mt*V;x2,v2=M1/Mt*X,M1/Mt*V
    # the body over star 1 at TD: true longitude near 90 deg, moved to match star 1's x
    lo=np.pi/2
    for _ in range(30):
        Y,U=rel(P3,e3,w3,np.pi/2+dinc,OmM,lo-w3,Mt+m3);lo-=(x1[0]-Y[0])/abs(np.hypot(Y[0],Y[2]))*(-1)*-1
        if abs(x1[0]-Y[0])<1e-7: break
    s=np.r_[x1,v1,x2,v2,Y,U];m=np.array([M1,M2,m3]);s=s.reshape(3,6);c=(m[:,None]*s).sum(0)/m.sum();s=(s-c).ravel();O=[]
    for h,n in((.02,int(20/.02)),(-.02,int(2900/.02))):
        q=s.copy();o=np.zeros(2000);k=lib.run(m.ctypes.data,q.ctypes.data,TD,h,n,o.ctypes.data,900);O.append(o[:2*k].reshape(-1,2))
    return np.concatenate(O)
D=pd.read_csv(H+'times.csv');D=D[(D.s!=7)|(D.kind=='second')]
def pick(O):
    r=[];
    for k,n,t in zip(D.kind,D.n,D['t']):
        z=O[O[:,1]==(1 if k=='main' else -1)][:,0];i=abs(z-t).argmin();r.append(z[i])
    return np.array(r)
e_=np.hypot(D.e,.00015).values;t_=D['t'].values;main=(D.kind=='main').values;A=np.c_[D.n,main*1.,~main*1.]/e_[:,None];Qm=np.linalg.qr(A)[0]
out=lambda y:y-Qm@(Qm.T@y)
def job(a):
    P3,e3,w3,dinc,Om=a
    try: b=pick(times(P3,1e-9,e3,w3,dinc,Om));c=pick(times(P3,.004,e3,w3,dinc,Om))
    except Exception as x: return (*a,np.nan,np.nan,np.nan,np.nan)
    g=out((c-b)/e_)/.004;y=out(t_/e_);y=out((t_-b)/e_);m=(g@y)/(g@g);s=1/np.sqrt(g@g);return (*a,m,s,y@y,((c-b)-np.polyval(np.polyfit(D.n,c-b,1),D.n)).std()*1440/.004*.08)
if __name__=='__main__':
    print('second eclipse phase for Gaia e, omega:',second(EI,WI),'ask .3682')
    x=times(150,1e-9,0,0,0,0);z=x[x[:,1]==1][:,0];z=np.sort(z);print('mean period of the bare run',np.polyfit(np.arange(len(z)),z,1)[0],abs(z-T0).min())
    J=[(P,e,w,0.,0.) for P in(62,70,80,90,100,115,130,150,175,200,230,265,300,350,400,500,600,700) for e,ws in((0.,(0.,)),(.15,np.arange(8)*np.pi/4),(.3,np.arange(8)*np.pi/4)) for w in ws]
    with Pool(4) as p: R=np.array(p.map(job,J,chunksize=4))
    d=pd.DataFrame(R,columns='P e w dinc Om m s chi0 amp'.split());d.to_csv(H+'mass.csv',index=False);MJ=1047.6
    d['top']=(d.m+3*d.s).clip(lower=0)*MJ
    for P,g in d.groupby('P'): c=g[g.e==0].iloc[0];print(int(P),'circle: %.1f +- %.1f MJ; star of 0.08 would shift %.2f min; 3-sigma top over all orbits %.0f MJ (median %.0f)'%(c.m*MJ,c.s*MJ,c.amp,g.top.max(),g.top.median()),'chi0 %.1f'%c.chi0)

    print('orbits leaning by Om degrees from the pair, e 0 and 0.3')
    J=[(P,e,w,0.,np.radians(Om)) for P in(75,100,150,250,400,600) for e,ws in((0.,(0.,)),(.3,np.arange(4)*np.pi/2)) for w in ws for Om in(10,20,40,60,90,120,150,180)]
    with Pool(4) as p: R=np.array(p.map(job,J,chunksize=4))
    d=pd.DataFrame(R,columns='P e w dinc Om m s chi0 amp'.split());MJ=1047.6;d['top']=(d.m+3*d.s).clip(lower=0)*MJ;d['Om']=np.degrees(d.Om).round();print('highest mass within 3 sigma (MJ), by period and lean');print(d.pivot_table(index='P',columns='Om',values='top',aggfunc='max').round(1).to_string());print('best',(d.pivot_table(index='P',columns='Om',values='m',aggfunc='median')*MJ).round(1).to_string());d.to_csv(H+'mass-leaning.csv',index=False)
    print("the same with the pair's e sin omega halved (0.2155, 196 deg), as Gaia's own numbers would have it")
    EI,WI=.2155,np.radians(196.2);times.__defaults__=(EI,WI);inner.__defaults__=(EI,WI)
    with Pool(4) as p: R=np.array(p.map(job,J,chunksize=4))
    d=pd.DataFrame(R,columns='P e w dinc Om m s chi0 amp'.split());d['top']=(d.m+3*d.s).clip(lower=0)*MJ;d['Om']=np.degrees(d.Om).round();print(d.pivot_table(index='P',columns='Om',values='top',aggfunc='max').round(1).to_string())
