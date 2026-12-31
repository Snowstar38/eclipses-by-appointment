"""TIC 317690273: both stars from Gaia DR4's two velocity swings and TESS's three whole eclipses.   python3 fit.py > output.txt (1 min on 4 cores)
Star 1 is the heavier (K1); it stands in front at the eclipse seen, near periastron.  Gaia's G, parallax and colour hold the sum of the light.  Gaia's errors are widened by the square root of its own misfit (864 for 102 velocities less 7)."""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/';L=np.genfromtxt(H+'light.csv',delimiter=',',names=True);W=(863.8/95)**.5
P=80.552845;K0,K0e=np.array([41.111,42.495]),np.array([.224,.336])*W;E0,W0=(.61878,.00275*W),(np.radians(324.079),np.radians(.262*W))
G_,PLX,COL=8.2628,6.0786+.02,.8456   # Gaia DR4
RS=6.957e5;NM='K1 K2 e w R1 R2 cosi T1 T2 third u1 t0'.split();EC=sorted(set(L['eclipse']));ONE_=os.environ.get('ONLY');X_=[]
for k in EC:
    if ONE_ and k!=int(ONE_): continue
    i=L['eclipse']==k;t=L['btjd'][i];y=L['light'][i];d=t-{0:2216.45700,18:3666.40821,26:4310.83097}[k];o=abs(d)>.45;s_=max(1.48*np.median(abs(np.diff(y[o])))/2**.5,np.std(y[o]),3e-4);X_.append(np.c_[d,y,np.full(len(d),s_)])
X_=np.concatenate(X_);g=np.round(X_[:,0]*96).astype(int);X_=X_[abs(g)<=70];g=g[abs(g)<=70];ug=np.unique(g);w_=1/X_[:,2]**2      # the three eclipses on one another, 15-min bins
D=np.array([(np.average(X_[g==u,0],weights=w_[g==u]),np.average(X_[g==u,1],weights=w_[g==u]),max(w_[g==u].sum()**-.5,1.2e-4)) for u in ug]).T;Q=np.linalg.qr(np.c_[np.ones(D.shape[1]),D[0]]/D[2][:,None])[0]
rh=(np.arange(60)+.5)/60;pl=lambda T:1/np.expm1(1.4387769e-2/786e-9/T);MU=1-np.sqrt(1-rh**2)
def hid(d,r,R,u1,u2=.20):   # light of a limb-darkened disc r lost behind a disc R at distance d; walkers x times
    q=rh*r[:,None];o=np.zeros(d.shape);R=R[:,None]
    I=(1-u1[:,None]*MU-u2*MU**2)*rh;I=I/I.sum(1)[:,None];k=d<(r[:,None]+R);w,t=np.nonzero(k);D_=d[k][:,None];q_=q[w];x=(q_*q_+D_*D_-R[w]**2)/(2*q_*np.maximum(D_,1e-9));o[k]=(np.arccos(np.clip(x,-1,1))/np.pi*I[w]).sum(1);return o
def orb(X,d):      # sky distance in Suns, d days from conjunction with star 1 in front
    K1,K2,e,w,_,_,ci=(X[:,j][:,None] for j in range(7));si=np.sqrt(1-ci*ci);A=(K1+K2)*P*86400*np.sqrt(1-e*e)/2/np.pi/si/RS;nu0=-np.pi/2-w;Ea=2*np.arctan2(np.sqrt(1-e)*np.sin(nu0/2),np.sqrt(1+e)*np.cos(nu0/2));Ma=Ea-e*np.sin(Ea);m=Ma+2*np.pi*d/P;E=Ea+(m-Ma)/(1-e*np.cos(Ea))
    for _ in range(5): E=E-(E-e*np.sin(E)-m)/(1-e*np.cos(E))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));r=A*(1-e*np.cos(E));s=np.sin(nu+w);return r*np.sqrt(np.maximum(1-(si*s)**2,0)),A[:,0]
BC=lambda T:np.interp(T,[4500,4750,5000,5250,5500,5772,6000,6250,6500,7000],[-.52,-.38,-.27,-.18,-.12,-.08,-.055,-.035,-.02,-.01])
TC=lambda c:np.interp(c,[.55,.60,.65,.70,.75,.82,.90,1.0,1.1,1.25],[6700,6450,6220,6060,5900,5772,5470,5180,4930,4600])   # BP-RP of the Sun .82
def light(X,d=None):
    d=D[0] if d is None else d;R1,R2,T1,T2,l3,u1,t0=(X[:,j] for j in(4,5,7,8,9,10,11));f=R2*R2*pl(T2);f=f/(f+R1*R1*pl(T1));m=0
    for h in(-1/250,0,1/250): m=m+hid(orb(X,(d-t0[:,None]+h))[0],R2,R1,u1)/3
    return 1-((1-l3)*f)[:,None]*m
def lnl(X,phot=True,parts=False):
    X=np.atleast_2d(X);K1,K2,e,w,R1,R2,ci,T1,T2,l3,u1,t0=X.T;ok=(R1>.3)&(R1<8)&(R2>.3)&(R2<8)&(ci>=0)&(ci<.1)&(T1>4200)&(T1<7500)&(T2>4200)&(T2<7500)&(l3>-.05)&(l3<.2)&(u1>0)&(u1<.8)&(e>.3)&(e<.9)&(abs(t0)<.05);o=np.full(len(X),-1e99);X=X[ok]
    if not len(X): return o
    K1,K2,e,w,R1,R2,ci,T1,T2,l3,u1,t0=X.T
    c=((K1-K0[0])/K0e[0])**2+((K2-K0[1])/K0e[1])**2+((e-E0[0])/E0[1])**2+((w-W0[0])/W0[1])**2+((l3-.012)/.008)**2+((u1-.33)/.07)**2
    if phot:
        l1,l2=R1**2*(T1/5772)**4*10**(.4*BC(T1)),R2**2*(T2/5772)**4*10**(.4*BC(T2));m=4.74-2.5*np.log10(l1+l2);c=c+((m-(G_+5*np.log10(PLX/100)-.05))/.05)**2+(((l1*T1+l2*T2)/(l1+l2)-TC(COL-.025))/110)**2
    b=orb(X,np.zeros(1))[1]*(1-e*e)/(1+e*np.sin(w))*ci;c=c+np.where(b<R1+R2,((R1+R2-b)/.01)**2,0)     # the other conjunction shows nothing
    q=(D[1]-light(X))/D[2];q=q-(q@Q)@Q.T;x2=(q*q).sum(1);o[ok]=-.5*(c+x2);return (o,x2) if parts else o
def chain(a):
    seed,phot,N=a;r=np.random.default_rng(seed);n=len(NM);Wk=40;X=np.array([[r.normal(41.1,.5),r.normal(42.5,.5),r.normal(.62,.006),W0[0]+r.normal(0,.01),r.uniform(1.4,3.4),r.uniform(1.2,3.),r.uniform(.02,.05),r.uniform(5300,6200),r.uniform(5300,6200),r.normal(.012,.004),r.normal(.33,.04),0] for _ in range(Wk)]);C=lnl(X,phot);O=[]
    for k in range(N):
        pi=r.permutation(Wk)
        for h in(pi[:Wk//2],pi[Wk//2:]):
            oth=np.setdiff1d(pi,h);a_=r.choice(oth,len(h));b_=r.choice(oth,len(h))
            if k<N*.35 and k%2: Y=X[h]+r.uniform(.3,.9,(len(h),1))*(X[C.argmax()]-X[h])*(r.random((len(h),1))<.5)+.7*(X[a_]-X[b_])+r.normal(0,1e-6,(len(h),n))
            else: Y=X[h]+(1. if k%8==0 else .48*r.choice([1,.4]))*(X[a_]-X[b_])*(r.random((len(h),n))<r.choice([1,.5]))+r.normal(0,1e-7,(len(h),n))
            c=lnl(Y,phot);g=np.log(r.random(len(h)))<c-C[h];X[h[g]],C[h[g]]=Y[g],c[g]
        if k>N*.5 and k%5==0: O.append(np.c_[X,C])
    return np.concatenate(O)
def derive(O):
    K1,K2,e,w,R1,R2,ci=O.T[:7];A=orb(O,np.zeros(1))[1];Mt=(A/215.032)**3/(P/365.25)**2;return np.c_[Mt*K2/(K1+K2),Mt*K1/(K1+K2),A,A*(1-e*e)/(1-e*np.sin(w))*ci]
if __name__=='__main__':
    N=int(sys.argv[1]) if len(sys.argv)>1 else 3000
    with Pool(4) as p: R=p.map(chain,[(1,True,N),(2,True,N),(3,True,N),(4,False,N)])
    print('Gaia errors widened by',round(W,2),'; bins',D.shape[1])
    for nm,O in(('chain 1',R[0]),('chain 2',R[1]),('chain 3',R[2]),('all three',np.concatenate(R[:3])),('without G, parallax and colour',R[3])):
        q=derive(O);f=lambda y,n=3:'%.*f +- %.*f'%(n,np.median(y),n,(np.percentile(y,84)-np.percentile(y,16))/2);b=O[O[:,-1].argmax()];l,x2=lnl(b[:-1],nm[0]!='w',True)
        print(nm,'\n  M1',f(q[:,0]),'M2',f(q[:,1]),'Msun; R1',f(O[:,4]),'R2',f(O[:,5]),'sum',f(O[:,4]+O[:,5]),'Rsun; T1',f(O[:,7],0),'T2',f(O[:,8],0),'\n  tilt',f(np.degrees(np.arccos(O[:,6]))),'nearest',f(q[:,3],2),'Rsun; e',f(O[:,2],4),'omega',f(np.degrees(O[:,3]),2),'K',f(O[:,0],2),f(O[:,1],2),'third light',f(O[:,9]),'u1',f(O[:,10]),'star 2 light',f(1/(1+O[:,4]**2*pl(O[:,7])/O[:,5]**2/pl(O[:,8]))),'\n  best chi2 %.1f, of it the eclipse %.1f'%(-2*l[0],x2[0]),'; share with star 1 the larger',np.mean(O[:,4]>O[:,5]).round(2))
    np.savetxt(H+'draws.csv',np.concatenate(R[:3])[::200],delimiter=',',fmt='%.6g',header=','.join(NM+['lnL']),comments='')
