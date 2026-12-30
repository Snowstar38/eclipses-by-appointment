"""What a blended companion does to a one-line velocity curve taken at Gaia's RVS resolution (11,500, 846-870 nm)"""
import numpy as np
from scipy.optimize import least_squares
C=299792.458;v0=np.arange(np.log(846.),np.log(870.),2.5/C);px=2.5
CA=[(849.802,.55),(854.209,.72),(866.214,.68)]
rng=np.random.default_rng(7);FE=[(846.84,.25),(847.17,.10),(849.33,.12),(851.41,.25),(851.51,.18),(852.67,.15),(853.80,.1),(855.67,.14),(858.23,.15),(859.80,.1),(861.18,.17),(862.16,.15),(863.7,.08),(864.85,.13),(867.47,.2),(868.86,.32),(869.95,.12)]
SR=26.1/2.355
def spec(vb=10.,cool=0.):
    """normalised spectrum on the log grid; vb the star's own broadening (km/s, sigma)"""
    f=np.ones(len(v0));s=np.hypot(SR,vb)
    for l,d in CA: x=(v0-np.log(l))*C;f-=.55*d*np.exp(-x*x/2/(s*s+15**2))*1.0+.45*d/(1+(x/(75.*(1-.2*cool)))**2)
    for l,d in FE: x=(v0-np.log(l))*C;f-=d*(1+.5*cool)*.8*np.exp(-x*x/2/s/s)
    return f
def shift(f,v): return np.interp(v0,v0+v/C,f)
def measure(T,A,B,b,v1,v2,lag=np.arange(-250,251)*1.0):
    """velocity of the highest correlation peak of the template with (1-b) A at v1 + b B at v2"""
    y=(1-b)*shift(A,v1)+b*shift(B,v2);y=y-y.mean();n=100;k=slice(n,-n);t=T-T.mean();lags=np.arange(-n,n+1);c=np.array([np.dot(y[k],t[n-j:len(t)-n-j]) for j in lags]);i=c.argmax();i=min(max(i,1),2*n-1);d=.5*(c[i-1]-c[i+1])/(c[i-1]-2*c[i]+c[i+1]);return (lags[i]+d)*px
def kep(t,K,e,w,M0,g):
    M=t+M0;E=M+e*np.sin(M)
    for _ in range(30): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    nu=2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2));return K*(np.cos(nu+w)+e*np.cos(w))+g
def orbit(K1,K2,b,e=0.,w=0.,vb1=8.,vb2=8.,n=40,cool=0.):
    t=np.arange(n)*2*np.pi/n+.05;A,B=spec(vb1),spec(vb2,cool);v1=kep(t,K1,e,w,0,0);v2=-v1*K2/K1;V=np.array([measure(A,A,B,b,x,y) for x,y in zip(v1,v2)]);best=None
    for h,k in((0,0),(.3,0),(-.3,0),(0,.3),(0,-.3)):
        f=lambda p:kep(t,p[0],min(np.hypot(p[1],p[2]),.95),np.arctan2(p[2],p[1]),p[3],p[4])-V
        z=least_squares(f,[K1,h+e*np.cos(w)+1e-3,k+e*np.sin(w),-np.arctan2(k,h+1e-9) if e==0 else 0,0],loss='soft_l1',f_scale=2.);best=z if best is None or z.cost<best.cost else best
    p=best.x;return p[0]/K1,np.hypot(p[1],p[2]),V,v1
if __name__=='__main__':
    print('circular pairs, companion moving 1.15 times as fast: Gaia/true K (false e)');print('share   '+' '.join(f'S={s:<9d}' for s in(50,70,90,110,130,160,200)))
    for b in(.03,.05,.1,.15,.2,.25,.3,.35,.4,.45):
        o=[]
        for S in(50,70,90,110,130,160,200): K=S/2.15;r=orbit(K,1.15*K,b);o.append(f'{r[0]:.2f} ({r[1]:.2f})')
        print(f'{b:.2f}   ','  '.join(o))
