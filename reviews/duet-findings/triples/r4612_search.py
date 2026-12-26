"""Where r4612_photodyn.py's solution came from: the five crossings of R4612's third star (BTJD 2219-2223, 4311-4314, 4380) as two Kepler orbits, millions of random stars and shapes drawn, the best 120 a core annealed.
The pair's clock is the eclipses' own at each date and the outer clock may slip by up to 0.6 d between dates, which stands in for the pull of one orbit on the other.  Its best geometry, put into the three-body model with the pair's times and then the crossings brought in one date after another, ends at r4612-solution.json.
q = M1 M2 M3 R1 R2 R3 L1 L2 L3 e1 w1 e2 w2 T cos(i1) cos(i2) sense, slips.   Run from the repository root:  python3 reviews/duet-findings/triples/r4612_photodyn.py search 50"""
import os,sys,math,time,numpy as np,json
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
import a73_photodyn as A
from numba import njit
from multiprocessing import Pool
S,W,T,Y,SG=np.loadtxt(os.path.join(H,'r4612-light.csv'),delimiter=',',skiprows=1).T
W3=((2218.9,2223.3,2216.2865,8.6728,0),(4310.95,4314.2,4306.2999,8.672,18),(4379.,4381.7,4384.2898,8.667,19))
TT=[];YY=[];TI=[];N0=[]
for a,b,t1,p1,c in W3:
    k=(T>a)&(T<b)&(Y>.8);t=T[k];y=Y[k];g=np.floor(t*24*1.0).astype(int);u=np.unique(g);TT.append(np.array([t[g==v].mean() for v in u]));YY.append(np.array([y[g==v].mean() for v in u]));TI+=[(t1,p1,float(len(N0)))]*len(u);N0.append(1)
    o=(YY[-1]>np.percentile(YY[-1],60));YY[-1]/=np.median(YY[-1][o])
N=[len(t) for t in TT];TT=np.concatenate(TT);YY=np.concatenate(YY);TI=np.array(TI)
lost=A.lost
@njit(cache=False)
def pos(t,Tc,P,e,w):
    # returns x along orbit direction, z (toward us positive at Tc), in units of a, with conj at Tc nearest
    nu0=1.5*math.pi-w;E0=2*math.atan2(math.sqrt(1-e)*math.sin(nu0/2),math.sqrt(1+e)*math.cos(nu0/2));M=E0-e*math.sin(E0)+2*math.pi*(t-Tc)/P;E=M+e*math.sin(M)
    for _ in range(5): E-=(E-e*math.sin(E)-M)/(1-e*math.cos(E))
    nu=2*math.atan2(math.sqrt(1+e)*math.sin(E/2),math.sqrt(1-e)*math.cos(E/2));r=1-e*math.cos(E);u=nu+w
    return r*math.cos(u),-r*math.sin(u)
@njit(cache=False)
def chi(q,TT,YY,TI,out):
    # q: M1 M2 M3 R1 R2 R3 L1 L2 L3 e1 w1 e2 w2 TcC ci1 ci2 dirn
    M1,M2,M3,R1,R2,R3,L1,L2,L3,e1,w1,e2,w2,Tc,c1,c2,dr,s0,s1=q
    a1=4.2082*(M1+M2)**(1/3)*8.67**(2/3);a2=4.2082*(M1+M2+M3)**(1/3)*116.154**(2/3);f1=M2/(M1+M2);f2=M1/(M1+M2);s=0.
    for k in range(len(TT)):
        x,z=pos(TT[k],TI[k,0],TI[k,1],e1,w1);X,Z=pos(TT[k],Tc+(s0 if TI[k,2]==0 else s1 if TI[k,2]==1 else 0.),116.154,e2,w2)
        # inner: star2 relative to star1 ; outer: C relative to pair
        x*=a1*dr;y=z*a1*c1;z*=a1;X*=a2;Y_=Z*a2*c2;Z*=a2
        px=(-f1*x,f2*x,X);py=(-f1*y,f2*y,Y_);pz=(-f1*z,f2*z,Z);R=(R1,R2,R3);L=(L1,L2,L3);f=1.
        for i in range(3):
            for j in range(3):
                if i!=j and pz[j]>pz[i]:
                    d=math.hypot(px[i]-px[j],py[i]-py[j])
                    if d<R[i]+R[j]: f-=L[i]*lost(d/R[i],R[j]/R[i])
        out[k]=f;r=(f-YY[k])/(.005+.06*(1-YY[k] if YY[k]<1 else 0.));s+=r*r if r*r<100 else 100*(1+math.log(r*r/100))
    return s
MM=np.array([.15,.23,.37,.44,.50,.57,.63,.70,.73,.82,.88,.94,1.02,1.08,1.33,1.61,1.9,2.5]);MT=np.array([12.1,11.,9.6,8.7,8.05,7.4,7.05,6.3,6.,5.45,5.05,4.7,4.1,3.9,3.,2.35,1.6,.5])
R_=lambda M:M**.9 if M<1.05 else M**1.25
def draw(rng):
    M1=rng.uniform(.6,1.2);M2=M1*rng.uniform(.5,1.);M3=rng.uniform(.8,1.5);R=[R_(M1)*rng.uniform(.9,1.2),R_(M2)*rng.uniform(.9,1.2),R_(M3)*rng.uniform(1.,1.9)];L=10**(-.4*np.interp([M1,M2,M3],MM,MT))*np.array([1,1,(R[2]/R_(M3)/1.1)**1.5]);L/=L.sum();e2=rng.uniform(.12,.17);h=.14+rng.normal(0,.01);h=min(h,.999*e2);w2=math.acos(h/e2)*rng.choice([-1,1])
    return np.array([M1,M2,M3,*R,*L,abs(rng.normal(0,.05)),rng.uniform(0,6.283),e2,w2,4380.4+rng.normal(0,.8)-116.154*0,rng.normal(0,.03),rng.normal(0,.007),1.,0.,0.])
ST=np.array([.05,.05,.05,.04,.04,.05,0,0,0,.02,.3,.01,.1,.1,.004,0.001,0,.1,.1])
def go(a):
    seed,secs=a;rng=np.random.default_rng(seed);o=np.empty(len(TT));P=[];t0=time.time()
    while time.time()-t0<secs*.5:
        q=draw(rng);P.append((chi(q,TT,YY,TI,o),q))
        if len(P)>20000: P.sort(key=lambda z:z[0]);P=P[:150]
    P.sort(key=lambda z:z[0]);P=P[:120];n=len(P);k=0
    while time.time()-t0<secs:   # anneal each
        k+=1
        for i in range(n):
            c,q=P[i]
            for _ in range(20):
                z=q+rng.normal(0,1,19)*ST*rng.choice([.1,.4,1.5])*(rng.random(19)<rng.choice([.25,.8]))
                if abs(z[17])>.6 or abs(z[18])>.6 or z[:6].min()<.1 or not 0<=z[9]<.6 or not .05<z[11]<.25: continue
                L=10**(-.4*np.interp(z[:3],MM,MT))*np.array([1,1,(z[5]/R_(z[2])/1.1)**1.5]);z[6:9]=L/L.sum()
                d=chi(z,TT,YY,TI,o)
                if d<c: c,q=d,z
            P[i]=(c,q)
        if k%6==0: P.sort(key=lambda z:z[0]);P=P[:max(12,int(n*.7))];n=len(P)
    P.sort(key=lambda z:z[0]);return [(float(c),[float(v) for v in q]) for c,q in P[:4]]
def main(secs):
    with Pool(4) as p: R=sorted((z for q in p.map(go,[(i+31,secs) for i in range(4)]) for z in q),key=lambda z:z[0])
    print('crossings unmodelled: chi2 %.0f; best geometries:'%chi(np.array([1,1,1,.001,.001,.001,.3,.3,.3,0,0,.1,0,4380.,.1,.1,1.,0.,0.]),TT,YY,TI,np.empty(len(TT))))
    for c,q in R[:6]: print('%.0f '%c,np.round(q,3).tolist())
