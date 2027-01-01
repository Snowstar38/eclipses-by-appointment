"""TIC 86252824 (Gaia DR4's diary star GD861; Fable 5.1's numbers): what third star fades a 7.3% eclipse by an eighth in one turn and ends it inside two years?
Sector 13 (2019): main eclipses of 72.7 and 63.9 ppt at BTJD 1659.878 and 1672.427, second ones of 31.9 and 28.3 at 1666.641 and 1679.189; sectors 39, 66, 93 and 104: nothing over 0.6 ppt.
Random third stars round a pair of such stars, moved by gravity (../../tipping/gravity.c), kept if both fade as seen and nothing is left in those sectors.
python3 who.py > output.txt      (needs gcc; 2 min; kept.csv)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,ctypes,numpy as np,csv
from multiprocessing import Pool
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-tipping/');os.makedirs(C,exist_ok=True);so=C+'gravity.so'
if not os.path.exists(so): os.system(f'gcc -O3 -march=native -ffast-math -shared -fPIC -o {so} {H}../../tipping/gravity.c -lm')
Lb=ctypes.CDLL(so);dp=ctypes.POINTER(ctypes.c_double);p_=lambda a:a.ctypes.data_as(dp);G=2.959122082855911e-4;P1=12.549;T0=1659.878;RS=215.032
X,W=np.polynomial.legendre.leggauss(24)
def hid(d,k,u=.35):
    if d>=1+k: return 0.
    lo=max(d-k,0);mh=np.sqrt(1-lo*lo);mu=.5*mh*(X+1);w=.5*mh*W;r=np.sqrt(1-mu*mu);I=(1-u*(1-mu))*mu;c=np.clip((r*r+d*d-k*k)/(2*r*max(d,1e-9)),-1,1);f=np.where(r+d<=k,np.pi,np.where((r>=d+k)|(d>=r+k),0,np.arccos(c)));return (w*I*f).sum()/np.pi/(.5-u/6)
def kep(M,e):
    E=M+e*np.sin(M)
    for _ in range(30): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    return 2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2))
def body(P,M,e,w,i,Om,mt):   # place and speed of star 1 relative to its partner, z towards us
    a=(G*mt*P*P/4/np.pi**2)**(1/3);nu=kep(M,e);r=a*(1-e*e)/(1+e*np.cos(nu));q=2*np.pi/P*a/np.sqrt(1-e*e);u=nu+w;vr=q*e*np.sin(nu);vt=q*(1+e*np.cos(nu));cO,sO,ci,si=np.cos(Om),np.sin(Om),np.cos(i),np.sin(i)
    A=np.array([cO*np.cos(u)-sO*np.sin(u)*ci,sO*np.cos(u)+cO*np.sin(u)*ci,-np.sin(u)*si]);B=np.array([-cO*np.sin(u)-sO*np.cos(u)*ci,-sO*np.sin(u)+cO*np.cos(u)*ci,-np.cos(u)*si]);return r*A,vr*A+vt*B
SEC=[(2361,2390),(3097,3126),(3825,3854),(4125,4154)]   # sectors 39, 66, 93, 104, roughly
def run(seed,n=12000):
    g=np.random.default_rng(seed);K=[];tried=0
    for _ in range(n):
        m1,m2=g.normal(1.9,.12),g.normal(1.25,.12);R1,R2=g.normal(2.6,.15),g.normal(1.3,.15);P3=np.exp(g.uniform(np.log(45),np.log(3000)));m3=np.exp(g.uniform(np.log(.1),np.log(2.5)));e3=g.uniform(0,.6)
        L3=min((m3/1.9)**4*.8,1.5);a1=4.2083*((m1+m2)*P1**2)**(1/3)
        if P3/P1<4.7*(1+m3/(m1+m2))**.1*(1-e3)**-1.8*1.: continue      # would not last (roughly Mardling & Aarseth 2001)
        tried+=1;J=.44;k=R2/R1;Lt=1+J*k*k+L3;f1=lambda b:hid(b/R1,k)/Lt
        if f1(0)<.0727: continue
        lo,hi=0.,R1+R2
        for _ in range(30): b=(lo+hi)/2;lo,hi=(b,hi) if f1(b)>.0727 else (lo,b)
        lo2,hi2=0.,R1+R2
        for _ in range(30): bb=(lo2+hi2)/2;lo2,hi2=(bb,hi2) if f1(bb)>.0639 else (lo2,bb)
        need=bb-b;e=abs(g.normal(0,.06));w=g.uniform(-np.pi,np.pi);i=np.arccos(b/a1)*1.;i=i if g.random()<.5 else np.pi-i;nu=np.pi/2-w;E=2*np.arctan2(np.sqrt(1-e)*np.sin(nu/2),np.sqrt(1+e)*np.cos(nu/2));M=E-e*np.sin(E)-2*np.pi*.25/P1     # a quarter day before star 1 goes behind
        i3=np.arccos(g.uniform(-1,1));r,v=body(P1,M,e,w,i,g.uniform(-np.pi,np.pi),m1+m2);Om3=0.;RR,VV=body(P3,g.uniform(-np.pi,np.pi),e3,g.uniform(-np.pi,np.pi),i3,Om3,m1+m2+m3);mt=m1+m2+m3;mb=m1+m2
        m=np.array([m1,m2,m3]);st=np.concatenate([RR*m3/mt+r*m2/mb,RR*m3/mt-r*m1/mb,-RR*mb/mt,VV*m3/mt+v*m2/mb,VV*m3/mt-v*m1/mb,-VV*mb/mt]);o=np.empty((400,3));t0=T0-.25
        k_=Lb.passes(p_(m),p_(st),ctypes.c_double(t0),ctypes.c_double(P1/120),ctypes.c_double(t0+22),400,p_(o));q=o[:k_];A=q[q[:,2]<0];B=q[q[:,2]>0]
        if len(A)<2 or len(B)<2: continue
        d=A[1,1]-A[0,1]
        if abs(d-need)>.15*need or abs(A[0,1]-b)>.25*R1: continue
        dA=[f1(x) for x in A[:2,1]];dB=[hid(x/R2,1/k)*J*k*k/Lt for x in B[:2,1]]
        if abs(dA[1]/dA[0]-.879)>.03 or abs(dB[1]/max(dB[0],1e-9)-.887)>.04 or not .5<dB[0]/.0319<2: continue
        o=np.empty((900,3));k_=Lb.passes(p_(m),p_(st),ctypes.c_double(t0),ctypes.c_double(P1/100),ctypes.c_double(4160.),900,p_(o));q=o[:k_];dep=np.array([f1(x[1]) if x[2]<0 else hid(x[1]/R2,1/k)*J*k*k/Lt for x in q]);left=max([dep[(q[:,0]>a)&(q[:,0]<c)].max(initial=0) for a,c in SEC])
        h1=np.cross(r,v);h2=np.cross(RR,VV);lean=np.degrees(np.arccos(h1@h2/np.linalg.norm(h1)/np.linalg.norm(h2)));K3=212.9107*P3**(-1/3)*m3/mt**(2/3)*np.sin(i3)/np.sqrt(1-e3*e3);on=q[dep>.002,0]
        K.append((P3,m3,e3,lean,np.degrees(i3),K3,left*1e3,(on[on<2300].max(initial=0)-T0),100*np.mean(dep>.002)))
    return tried,K
if __name__=='__main__':
    with Pool(4) as p: R=p.map(run,range(int(sys.argv[1]) if len(sys.argv)>1 else 8))
    n=sum(r[0] for r in R);K=np.array([x for r in R for x in r[1]]);ok=K[K[:,6]<.6];print(n,'third stars tried;',len(K),'fade the eclipses as seen in sector 13;',len(ok),'of them leave nothing in sectors 39, 66, 93 and 104')
    q=lambda v:'%.3g (two thirds within %.3g to %.3g; 95%% under %.3g)'%(*np.percentile(v,[50,16,84,95]),)
    for nm,A in(('fade as seen',K),('and gone after',ok)):
        print(nm);[print('   %s: %s'%(l,q(A[:,j]))) for j,l in enumerate(('period of the third star (d)','its weight (Msun)','its e','lean between the orbits (deg)','its tilt','swing it gives the pair (km/s)'))]
    print('the eclipses last this long after the first one seen (d):',q(ok[:,7]));print('share of time since 2019 in eclipse (%):',q(ok[:,8]))
    with open(H+'kept.csv','w') as f: f.write('P3,m3,e3,lean,i3,K3,left_ppt,days_on,share\n');[f.write(','.join('%.4g'%v for v in x)+'\n') for x in ok]
