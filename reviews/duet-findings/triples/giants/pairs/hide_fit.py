"""R5209 and TIC 197066119: a pair passes in front of its red giant, or goes behind it, one star after the other.   python3 hide_fit.py R5209|T197066119"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,json,numpy as np
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/'
ST=dict(R5209=dict(id='2100093395472957824',ra=284.73599,de=38.25802,K1=34.1,pin=1.227386,t0=2760.622),T197066119=dict(id='955683584035166848',ra=95.87993,de=38.49758,K1=35.81,pin=1.210664,t0=None))
ORB=json.load(open(H+'hide-orbits.json'));N0=sys.argv[1];S0=ST[N0];o_=o=ORB[N0];P0,E,W,K1=o['P'],o['e'],np.radians(o['w']),o['k1'];PIN=S0['pin'];F=1.0361e-7*K1**3*P0*(1-E*E)**1.5
D=np.loadtxt(H+N0.lower()+'-light.csv',delimiter=',',skiprows=1);TC0=o['tc'];lap=np.round((D[:,1]-TC0)/P0);k=abs(D[:,1]-TC0-lap*P0)<o['half'];D=D[k];T,Y,LAP=D[:,1],D[:,2],lap[k]
seg=np.cumsum(np.r_[0,np.diff(T)>1.5]);B=[]
for s in np.unique(seg):
    m=seg==s;u=(T-T[m].mean())/np.ptp(T[m])*2;L=np.polynomial.legendre.legvander(np.clip(u,-1,1),o['deg'])*m[:,None];B.append(L)
B=np.concatenate(B,1)
T0=o['t0']
NM='tc R1 b fa fb ra rb k t0 bi P'.split();LO=np.array([TC0-1.2,3,0,.001,.001,.3,.3,.3,-.06,0,P0-o['dP']]);HI=np.array([TC0+1.2,25,.999,.05,.05,4,4,1.8,.06,1,P0+o['dP']]);KK,KE=.8,.25
Q=np.linalg.qr(B)[0];QT=Q.T
def half(u): u=np.clip(u,-1,1);return .5+(u*np.sqrt(1-u*u)+np.arcsin(u))/np.pi
def lens(d,a,b):   # area shared by two discs
    d=np.maximum(d,1e-6);x=np.clip((d*d+a*a-b*b)/(2*d*a),-1,1);y=np.clip((d*d+b*b-a*a)/(2*d*b),-1,1);s=a*a*(np.arccos(x)-x*np.sqrt(1-x*x))+b*b*(np.arccos(y)-y*np.sqrt(1-y*y));return np.where(d>=a+b,0,np.where(d<=abs(a-b),np.pi*min(a,b)**2,s))
def scale(k):
    Mp=F*(1+k)**2;M=Mp*(1+k);A=4.2083*P0**(2/3)*M**(1/3);c=(1 if o['front'] else -1)*np.sin(W)   # cos of the true anomaly at the conjunction
    return Mp,A*(1-E*E)/(1+E*c),2*np.pi*A/P0*(1+E*c)/np.sqrt(1-E*E),4.2083*PIN**(2/3)*Mp**(1/3)
def model(p,t):
    tc,R1,b,fa,fb,ra,rb,k,t0,bi,P=p;si=1.;Mp,r,v,a=scale(k);o=0
    for h in(-.007,0,.007):
        x=r*np.sin(v/r*(t+h-tc-LAP*P));th=2*np.pi*((t+h-T0-t0)/PIN);xs,ys=a*np.sin(th)*si,a*np.cos(th)*bi*.2   # a and b weigh alike; at th=0 a is behind b
        da,db=np.hypot(x+xs/2,b*R1+ys/2),np.hypot(x-xs/2,b*R1-ys/2);ha,hb=half((R1-da)/ra),half((R1-db)/rb);ov=lens(np.hypot(xs,ys),ra,rb);f=np.cos(th)>0
        if o_['front']:   # each star takes a piece of the giant away; what one star hides of the other no longer hides the giant
            I_=lambda d:(1-.55*(1-np.sqrt(np.clip(1-(d/R1)**2,.02,1))))/(1-.55/3);g=(1-fa-fb)/np.pi/R1**2;o=o+(g*(ha*I_(da)*np.pi*ra**2+hb*I_(db)*np.pi*rb**2-np.minimum(ha,hb)*I_(np.hypot(x,b*R1))*ov)+np.where(f,fa*ov/np.pi/ra**2,fb*ov/np.pi/rb**2))/3
        else:
            la=fa*(1-ha)*(1-np.where(f,ov,0)/np.pi/ra**2);lb=fb*(1-hb)*(1-np.where(f,0,ov)/np.pi/rb**2);o=o+(fa+fb-la-lb)/3
    return 1-o
SIG=[o['sig']]
def chi(p,full=False):
    if (p<LO).any() or (p>HI).any(): return 1e99
    m=model(p,T);X=B+0.;Yk=Y-(m-1);c=QT@Yk;z=(Yk-Q@c)/SIG[0]
    if full: return m,Q@c+m-1,z
    return np.minimum(z*z,25).sum()+((p[7]-KK)/KE)**2+((p[10]-o['Pg'])/o['ePg'])**2
def run(seed,N=int(os.environ.get("GENS",5000)),W_=40):
    r=np.random.default_rng(seed);n=len(LO);X=LO+(HI-LO)*r.random((W_,n));X[:,3:5]=r.uniform(.002,.012,(W_,2));C=np.array([chi(x) for x in X]);O=[]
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
    np.savetxt(H+N0.lower()+'-model.csv',np.c_[T,Y,f],delimiter=',',fmt='%.5f',header='btjd,light,model',comments='');json.dump(dict(zip(NM,b[:-1])),open(H+N0.lower()+'-fit.json','w'),indent=1)
