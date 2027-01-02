"""TIC 307257111: the steps of sector 11, where the giant covers its two partners one after the other and uncovers them again, fitted with the pair's own eclipses.  Lengths in units of the pair's separation.
The giant's speed in those units gives the pair's share of all the weight; Gaia's speed of the giant (K1) then gives every weight.
python3 weigh.py > output.txt     (90 s; draws.csv, model.csv)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import numpy as np
from multiprocessing import Pool
d=np.genfromtxt('light.csv',delimiter=',',names=True);P3,eP3=196.0802,.0523;K1,eK=37.7603,.7003;I3,eI=87.0131,1.6847
# the pair's clock, all sectors: every eclipse alike, so twins that hide each other twice in 3.7126 d
def dips():
    O=[]
    for s in np.unique(d['sector']):
        k=d['sector']==s;t,y=d['btjd'][k],d['light'][k]
        for n in range(-10,1500):
            c=1598.50+1.85630*n
            if not t[0]+.4<c<t[-1]-.4 or 1613.5<c<1620.5: continue
            b=None
            for c1 in np.arange(c-.12,c+.12,.004):
                i=abs(t-c1)<.32;o=i&(abs(t-c1)>.17);e=abs(t-c1)<.045
                if o.sum()<15 or e.sum()<4: continue
                q=np.polyfit(t[o]-c1,y[o],1);z=(np.polyval(q,t[e]-c1)-y[e]).mean();
                if b is None or z>b[0]: b=(z,c1)
            if b and b[0]>.004: O.append((n,b[1],b[0],s))
    return np.array(O)
def frac(u):    # share of a darkened disc beyond a straight edge at u radii from its centre
    u=np.clip(u,-1,1);s=np.linspace(-1,1,401);h=np.sqrt(1-s*s)*(1-.3*(1-np.pi/4*np.sqrt(1-s*s)));c=np.cumsum(h);return np.interp(u,s,c/c[-1])
def lap(D,a,b):  # overlap of two discs over the area of the first
    D=np.maximum(D,1e-6);f=np.zeros_like(D);t=D<=abs(a-b);f[t]=min(1,(b/a)**2);p=(D<a+b)&~t;x=D[p];c1=np.arccos(np.clip((x*x+a*a-b*b)/(2*x*a),-1,1));c2=np.arccos(np.clip((x*x+b*b-a*a)/(2*x*b),-1,1));f[p]=(a*a*c1+b*b*c2-.5*np.sqrt(np.maximum(0,(-x+a+b)*(x+a-b)*(x-a+b)*(x+a+b))))/np.pi/a/a;return f
k=(d['sector']==11)&(d['btjd']>1610.2)&(d['btjd']<1622.5)&~((d['btjd']>1609)&(d['btjd']<1612.3));t,y=d['btjd'][k],d['light'][k];PI=[3.71257]
u_=(t-1617.05)/5;B=np.c_[np.ones(len(t)),u_,u_**2,u_**3];sg=.0004
# T0 v R1 b | phase cosi r2 r3 | share of star 2 in the pair's weight, light 2, light 3, lean on the sky, way round
def parts(p):
    T0,v,R1,b,Ti,ci,r2,r3,f2,L2,L3,ps=p[:12];w=p[12];X=v*(t-T0);a=2*np.pi*(t-Ti)/PI[0];sx=np.sin(a)*w;sy=np.cos(a)*ci;cz=np.cos(a);c,s=np.cos(ps),np.sin(ps);x,yy=c*sx-s*sy,s*sx+c*sy
    x2,y2=X+(1-f2)*x,b+(1-f2)*yy;x3,y3=X-f2*x,b-f2*yy;h2=frac((R1-np.hypot(x2,y2))/r2);h3=frac((R1-np.hypot(x3,y3))/r3);D=np.hypot(sx,sy);o2=np.where(cz<0,lap(D,r2,r3),0);o3=np.where(cz>0,lap(D,r3,r2),0);return L2*(1-h2)*(1-o2)+L3*(1-h3)*(1-o3)
def chi(p,full=False):
    T0,v,R1,b,Ti,ci,r2,r3,f2,L2,L3,ps,w=p
    if not(0<=b<R1 and .02<r2<.45 and .02<r3<.45 and 0<=ci<.5 and .35<f2<.65 and 0<L2<.06 and 0<L3<.06 and abs(ps)<1.2 and v>0): return 1e12
    m=1+parts(p)-L2-L3;A=B*m[:,None];c=np.linalg.lstsq(A,y,rcond=None)[0];r=y-A@c
    if full: return r,A@c,c
    return (r*r).sum()/sg**2/3+((f2-.5)/.04)**2+(np.log(r2/r3)/.15)**2     # a third: neighbouring points share the giant's own flicker; twins by their like eclipses
ST=np.array([.01,.03,.05,.1,.004,.01,.005,.005,.01,.0002,.0002,.03,0])
def walk(seed):
    g=np.random.default_rng(seed);w=[1,-1][seed%2];b=None
    for _ in range(300):
        v=g.uniform(1.,3.);p=np.array([1617.05,v,v*2.1*g.uniform(1,1.6),0,TI+g.normal()*.02+(3.71257/2)*g.integers(2),g.uniform(0,.2),.17,.17,.5,.02,.02,g.normal()*.1,w]);p[3]=np.sqrt(max(0,p[2]**2-(2.08*v)**2));c=chi(p)
        if b is None or c<b[0]: b=(c,p)
    c,p=b
    for i in range(9000):
        q=p+g.normal(size=13)*ST*g.choice([.03,.2,1.5])*(g.random(13)<.4);k=chi(q)
        if k<c: p,c=q,k
    H=[];S=ST.copy();acc=0
    for i in range(26000):
        if i>=4000 and i%2000==0 and len(H)>200: C=np.cov(np.array(H[-1500:]).T)+np.diag(1e-14+0*ST);Lc=np.linalg.cholesky(C+np.diag(1e-12*np.ones(13)))
        q=p+((Lc@g.normal(size=13))*.5 if i>=6000 and g.random()<.8 else g.normal(size=13)*ST*.15*(g.random(13)<.4));q[12]=w;k=chi(q)
        if np.log(g.random())<(c-k)/2: p,c=q,k
        if i%4==0: H.append(p.copy())
    return c,w,np.array(H[3500:])
E_=dips();n,tc=E_[:,0],E_[:,1];g_=np.polyfit(n,tc,1)
for _ in range(5): r=tc-np.polyval(g_,n);i=abs(r)<4*1.48*np.median(abs(r));g_=np.polyfit(n[i],tc[i],1)
TI=np.polyval(g_,round((1617-g_[1])/g_[0]));PI[0]=2*g_[0]
if __name__=='__main__':
    from datetime import datetime,timedelta
    sd=lambda v:'%.4g +- %.2g'%(np.median(v),(np.percentile(v,84)-np.percentile(v,16))/2);r=tc-np.polyval(g_,n)
    print(len(tc),'eclipses of the pair; every',round(g_[0],6),'d, so it turns in',round(2*g_[0],6),'d; a steady clock leaves',round(1440*1.48*np.median(abs(r)),1),'min');od=n%2==0;print('depths of odd and even eclipses (%%): %.3f +- %.3f and %.3f +- %.3f'%(100*E_[od,2].mean(),100*E_[od,2].std()/od.sum()**.5,100*E_[~od,2].mean(),100*E_[~od,2].std()/(~od).sum()**.5))
    with Pool(4) as pool: R=pool.map(walk,range(12))
    R.sort(key=lambda x:x[0]);print('best chi2 of the walks (way round):',[(round(c,1),int(w)) for c,w,_ in R],'points',len(t));c0=R[0][0];H=np.concatenate([h for c,w,h in R if c<c0+12]);g=np.random.default_rng(1);H=H[g.integers(0,len(H),6000)]
    T0,v,R1,b,Ti,ci,r2,r3,f2,L2,L3,ps,w=H.T
    print('middle',sd(T0),' speed (separations a day)',sd(v),' giant',sd(R1),'impact',sd(b),' the two stars',sd(r2),sd(r3),' pair tilted',sd(np.degrees(np.arccos(ci))),' lean on the sky',sd(np.degrees(ps)),' light of the two (%)',sd(100*L2),sd(100*L3))
    A=v*g.normal(P3,eP3,len(v))/2/np.pi;share=(P3/PI[0])**2/A**3;K=g.normal(K1,eK,len(v));a1=K*P3*86400/2/np.pi/695700.;inc=np.arccos(b/A);a1=a1/np.sin(inc);a3=a1/share;M=a3**3/P3**2/74.53;   # a^3/P^2=74.53 M, in Rsun and d
    ok=share<1;f=lambda x:sd(x[ok]);print('draws used',ok.mean());print('the pair holds',f(share),'of the weight; outer orbit',f(a3),'Rsun tilted',f(np.degrees(inc)));ain=a3/A;print('giant',f(M*(1-share)),'Msun,',f(R1*ain),'Rsun; pair',f(M*share),'Msun together:',f(M*share*f2),'and',f(M*share*(1-f2)),'Msun,',f(r2*ain),'and',f(r3*ain),'Rsun,',f(ain),'Rsun apart')
    np.savetxt('draws.csv',np.c_[H[:2000,:12],M[:2000]*(1-share[:2000]),M[:2000]*share[:2000]],delimiter=',',fmt='%.6g',header='T0,v,R1,b,Ti,cosi,r2,r3,f2,L2,L3,lean,giant_msun,pair_msun',comments='')
    p=R[0][2][-1];r,m,c=chi(p,True);print('left over %.0f ppm'%(1e6*r.std()));bl=B@c;np.savetxt('model.csv',np.c_[t,y/bl,m/bl],delimiter=',',fmt='%.5f',header='btjd,light,model',comments='')
    U_=lambda x:(datetime(2000,1,1,12)+timedelta(days=x+5455)).strftime('%Y-%m-%d %Hh')
    print('behind the giant next:',[U_(1617.05+k_*P3)+' +- %.1f d'%(k_*eP3) for k_ in(15,16,17)],' in front:',[U_(1617.05+(k_+.5)*P3) for k_ in(14,15,16)])
