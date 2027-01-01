"""R5160: a red giant hides an eclipsing pair, one star after the other.  Fit of sector 15.   python3 r5160_fit.py"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,numpy as np
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/'
D=np.loadtxt(H+'r5160-light.csv',delimiter=',',skiprows=1);k=(D[:,0]==15)&(D[:,1]>1711.3)&(D[:,1]<1733.3)&(D[:,3]<np.median(D[D[:,0]==15,3])+.05);T,Y=D[k,1],D[k,2];seg=np.searchsorted([1719.56,1724.],T)
P,PIN,E,W,K1,KK,KE=221.54,.9618983,.336,np.radians(77.96),30.64,.753,.19   # Gaia DR4; weight ratio giant/pair from the clock
F=1.0361e-7*K1**3*P*(1-E*E)**1.5
B=np.zeros((len(T),5));B[:,0]=1;B[:,1]=seg>0;B[:,2]=(seg==0)*(T-1716);B[:,3]=(seg>0)*(T-1729);B[:,4]=(seg>0)*np.exp(-np.clip(T-1724.97,0,99)/.7)*(T>1724)
NM='tc R1 b fa fb ra rb k t0 bin si'.split();LO=np.array([1717.,3,0,.002,.002,.3,.3,.3,-.02,0,.9]);HI=np.array([1719.5,14,.99,.08,.08,3,3,1.6,.02,.5,1.1])
def half(u): u=np.clip(u,-1,1);return .5+(u*np.sqrt(1-u*u)+np.arcsin(u))/np.pi
def lens(d,a,b):   # area shared by two discs
    d=np.maximum(d,1e-6);x=np.clip((d*d+a*a-b*b)/(2*d*a),-1,1);y=np.clip((d*d+b*b-a*a)/(2*d*b),-1,1);s=a*a*(np.arccos(x)-x*np.sqrt(1-x*x))+b*b*(np.arccos(y)-y*np.sqrt(1-y*y));return np.where(d>=a+b,0,np.where(d<=abs(a-b),np.pi*min(a,b)**2,s))
def scale(k):
    Mp=F*(1+k)**2;M=Mp*(1+k);A=4.2083*P**(2/3)*M**(1/3);c=-np.sin(W)   # cos of the true anomaly when the pair is behind
    return Mp,A*(1-E*E)/(1+E*c),2*np.pi*A/P*(1+E*c)/np.sqrt(1-E*E),4.2083*PIN**(2/3)*Mp**(1/3)
def model(p,t):
    tc,R1,b,fa,fb,ra,rb,k,t0,bi,si=p;Mp,r,v,a=scale(k);o=0
    for h in(-.007,0,.007):
        x=r*np.sin(v/r*(t+h-tc));th=2*np.pi*((t+h-2809.78034-t0)/PIN);xs,ys=a*np.sin(th)*si,a*np.cos(th)*bi*.2   # a and b weigh alike; at th=0 a is behind b
        da,db=np.hypot(x+xs/2,b*R1+ys/2),np.hypot(x-xs/2,b*R1-ys/2);ha,hb=half((R1-da)/ra),half((R1-db)/rb);ov=lens(np.hypot(xs,ys),ra,rb);f=np.cos(th)>0
        la=fa*(1-ha)*(1-np.where(f,ov,0)/np.pi/ra**2);lb=fb*(1-hb)*(1-np.where(f,0,ov)/np.pi/rb**2);o=o+(fa+fb-la-lb)/3
    return 1-o
SIG=[.0012]
def chi(p,full=False):
    if (p<LO).any() or (p>HI).any(): return 1e99
    m=model(p,T);X=B*m[:,None];c=np.linalg.lstsq(X,Y,rcond=None)[0];z=(Y-X@c)/SIG[0]
    if full: return m,X@c,z
    return np.minimum(z*z,25).sum()+((p[7]-KK)/KE)**2+((p[10]-1)/.03)**2
def run(seed,N=5000,W_=40):
    r=np.random.default_rng(seed);n=len(LO);X=LO+(HI-LO)*r.random((W_,n));X[:,0]=r.uniform(1717.7,1718.8,W_);X[:,3:5]=r.uniform(.01,.04,(W_,2));X[:,10]=1;C=np.array([chi(x) for x in X]);O=[]
    for g in range(N):
        opt=g<N*.5
        for i in range(W_):
            a,b=r.choice(W_,2,replace=False);s=(r.uniform(.3,.9) if opt else (1. if g%8==0 else .55));mk=r.random(n)<r.choice([1,.5,.3]);v=X[i]+mk*(s*(X[a]-X[b])+(opt and r.random()<.4)*r.uniform(0,.7)*(X[C.argmin()]-X[i])+r.normal(0,1e-6,n));c=chi(v)
            if c<C[i] if opt else np.log(r.random())<(C[i]-c)/2: X[i],C[i]=v,c
        if g>N*.65 and g%10==0: O.append(np.c_[X,C])
    return np.concatenate(O)
if __name__=='__main__':
    with Pool(4) as p: G=p.map(run,range(4))
    print('points',len(T),[round(g[:,-1].min(),1) for g in G]);O=np.concatenate([g for g in G if g[:,-1].min()<min(x[:,-1].min() for x in G)+12]);b=O[O[:,-1].argmin()];m,f,z=chi(b[:-1],True);s=1.4826*np.median(abs(z))*SIG[0];print('scatter %.2f ppt, rms %.2f'%(s*1e3,np.std(z)*SIG[0]*1e3))
    Mp,r,v,a=np.array([scale(k) for k in O[:,7]]).T
    dur=2*np.sqrt(np.maximum((O[:,1])**2-(O[:,2]*O[:,1])**2,0))/v
    for n_,x in dict(**dict(zip(NM,O.T)),pair_msun=Mp,giant_msun=Mp*O[:,7],a_rsun=a,tilt_deg=90-np.degrees(np.arcsin(O[:,2]*O[:,1]/r)),chord_d=dur,fa_over_fb=O[:,3]/O[:,4],logg=4.438+np.log10(Mp*O[:,7]/O[:,1]**2),b_front=O[:,2]*(1-E*np.sin(W))/(1+E*np.sin(W))).items(): print('  %-10s %.4f  (%.4f to %.4f)'%(n_,np.median(x),*np.percentile(x,[16,84])))
    np.savetxt(H+'r5160-model.csv',np.c_[T,Y,f],delimiter=',',fmt='%.5f',header='btjd,light,model',comments='');json.dump(dict(zip(NM,b[:-1])),open(H+'r5160-fit.json','w'),indent=1)
