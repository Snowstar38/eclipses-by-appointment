"""R3024 (TIC 155030493): are its two extra dips one planet circling both stars?
Pair: 1.04 +- 0.07 and 0.19 Msun on 16.32084 d, e and omega from its eclipse and Gaia DR4 (masses/companions), star 1 moving at K1 = 14.34 km/s.  The body: a dark disc on a circular orbit round the pair's centre, period P, with its own impact parameter at each dip (orbits round binaries precess), crossing star 1 only (star 2 gives under 1% of the light).
QLP SAP flux at native cadence, +-1.1 d round each dip, each on its own straight line; error from the scatter outside the dip in 30-min means.  Every P = 85-800 d is scanned, the two epochs tied by a whole number of orbits; then each allowed period's other passages are looked for in covered light.
Run from the repository root:  python3 reviews/duet-findings/circumbinary/r3024_planet.py"""
import os,sys,math,numpy as np
from scipy.optimize import least_squares
from astropy.io import fits
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','long-orbits'));import qlp
TIC=155030493;PB,T0=16.320837,2994.951679;K1,E,ESW=14.34,.225,-.1678;M1,M2=1.0375,.191;C=(2827.191,3570.906);RSUN=695700.;NQ=60
_x,_w=np.polynomial.legendre.leggauss(NQ);QR=np.sqrt(.5*(_x+1));_m=np.sqrt(1-QR**2);QI=(1-.33*(1-_m)-.22*(1-_m)**2)*_w;QI/=QI.sum()
def lost(d,k):
    d=np.atleast_1d(np.abs(d))[:,None];r=QR[None];c=np.clip((r*r+d*d-k*k)/(2*r*np.maximum(d,1e-9)),-1,1);return (QI*np.where(r+d<=k,1,np.where((r>=d+k)|(d>=r+k),0,np.arccos(c)/np.pi))).sum(1)
def star1(t,w):
    """Star 1's place across the line of sight (km), positive the way a body in front moves; star 2 is in front of star 1 at T0."""
    nu0=1.5*math.pi-w;f=lambda nu:2*np.arctan2(np.sqrt(1-E)*np.sin(nu/2),np.sqrt(1+E)*np.cos(nu/2));E0=f(nu0);M=E0-E*math.sin(E0)+2*np.pi*(np.asarray(t)-T0)/PB;u=M.copy()
    for _ in range(30): u=u-(u-E*np.sin(u)-M)/(1-E*np.cos(u))
    nu=2*np.arctan2(np.sqrt(1+E)*np.sin(u/2),np.sqrt(1-E)*np.cos(u/2));a=K1*math.sqrt(1-E*E)*PB*86400/2/math.pi;r=a*(1-E*np.cos(u));return -r*np.sin(nu-nu0)  # star 2 at +sin after T0, star 1 opposite
def light(s,raw=False):
    d=fits.open(qlp.get(TIC,s))[1].data;t,f=d['TIME'].astype(float),d['SAP_FLUX'].astype(float);k=np.isfinite(t)&np.isfinite(f)&((d['QUALITY']&~4096)==0);return t[k],f[k]/np.median(f[k])
L={s:light(s) for s in(16,56,57,83,84)};W=[]
for s,c in zip((56,83),C):
    t,f=L[s];k=np.abs(t-c)<1.1;t,f=t[k],f[k];o=np.abs(t-c)>.3;p=np.polyfit(t[o]-c,f[o],1);r=f-np.polyval(p,t-c);b=np.floor(t*48);m=np.array([r[(b==x)&o].mean() for x in np.unique(b[o])]);n=np.median(np.unique(b,return_counts=True)[1]);W.append((t,f,max(np.std(r[o]),np.std(m)*math.sqrt(n))))
def curve(t,c,b,k,R,v,w): x=v*(t-c)*86400-(star1(t,w)-star1(c,w));return 1-lost(np.hypot(x/(R*RSUN),b),k)
def vp(P): return (2*math.pi*6.674e-11*(M1+M2)*1.989e30/(P*86400))**(1/3)/1e3
def fit(P,free=False,w=None,circ=True):
    """Best fit at outer period P; mid-times free (their difference is checked against n P + star 1's shift)."""
    v=vp(P);best=None;w=math.radians(228.)
    def F(q):
        c1,c2,b1,b2,k,R=q[:6];r=[(R-1.12)/.08]
        for (t,f,s),c,b in zip(W,(c1,c2),(b1,b2)):
            m=curve(t,c,b,k,R,v,w);A=np.c_[m,m*(t-c)];z,*_=np.linalg.lstsq(A,f,rcond=None);r.extend((f-A@z)/s)
        n=round((c2-c1)/P);pred=n*P+(star1(np.array([c2]),w)-star1(np.array([c1]),w))[0]/(v*86400)
        if not free: r.append((c2-c1-pred)/.005)
        return np.array(r)
    for b in((.2,.7),(.6,.2),(.8,.85),(.1,.1),(.5,.5)):
        q=least_squares(F,[*C,*b,.08,1.12],bounds=([C[0]-.15,C[1]-.15,0,0,.02,.7],[C[0]+.15,C[1]+.15,1.1,1.1,.3,1.8]),x_scale=[.01,.01,.1,.1,.01,.05])
        if best is None or q.cost<best.cost: best=q
    return best
if __name__=='__main__':
    n=sum(len(x[0]) for x in W);print('points',n,'errors ppt',[round(1e3*x[2],2) for x in W],' star 1 crossing speed at the dips (km/s):',[round(float((star1(np.array([c+.01]),math.radians(228.))-star1(np.array([c-.01]),math.radians(228.)))[0]/1728),1) for c in C])
    flat=sum((( f-np.polyval(np.polyfit(t-c,f,1),t-c))/s)@((f-np.polyval(np.polyfit(t-c,f,1),t-c))/s) for (t,f,s),c in zip(W,C));print('no dips: chi2 %.1f'%flat)
    print('free mid-times, any period:')
    for P in(30,45,60,70,80,90,100,125,150,186,248,372,744): q=fit(P,True);print('  P %4d d  v %.1f km/s  chi2 %.1f  b %.2f %.2f  k %.4f  R1 %.2f  body %.2f RJ  mids %.3f %.3f'%(P,vp(P),2*q.cost,*q.x[2:4],q.x[4],q.x[5],q.x[4]*q.x[5]*9.731,*q.x[:2]))
    J=np.linalg.pinv(q.jac.T@q.jac);print('  mid-time errors (min)',np.round(1440*np.sqrt(np.diag(J))[:2],0),'k error',round(float(np.sqrt(J[4,4])),4))
    print('periods that join the dips, and whether another passage falls in covered light:')
    c1,c2=q.x[:2];al=np.concatenate([L[s][0] for s in L]);w=math.radians(228.)
    for m in range(1,25):
        P=(c2-c1)/m
        for _ in range(5): P=(c2-c1-(star1(np.array([c2]),w)-star1(np.array([c1]),w))[0]/(vp(P)*86400))/m
        g=fit(P,True);v=vp(P);tm=c1-star1(np.array([c1]),w)[0]/(v*86400);hit=[]
        for j in range(-40,41):
            t=tm+j*P
            for _ in range(20): t=tm+j*P+star1(np.array([t]),w)[0]/(v*86400)
            if min(abs(t-c1),abs(t-c2))<.5 or not 1735<t<3615: continue
            cov=np.mean([np.min(np.abs(al-z))<.02 for z in np.arange(t-.12,t+.121,.02)])
            if cov>.6:
                s=[s for s in L if L[s][0][0]<t<L[s][0][-1]][0];x,y=L[s];i=np.abs(x-t)<.1;o=(np.abs(x-t)>.25)&(np.abs(x-t)<.7);nb=((x-T0+.4)%PB)>.8;hit.append((round(float(t),2),round(1e3*float(y[o&nb].mean()-y[i].mean()),1) if (i&nb).sum()>5 else 'at an eclipse'))
        print('  /%d: %.2f d (%.2f times the pair), chi2 %.1f, b %.2f %.2f, %.2f RJ; other passages covered (time, depth ppt): %s'%(m,P,P/PB,2*g.cost,*g.x[2:4],g.x[4]*g.x[5]*9.731,hit))
