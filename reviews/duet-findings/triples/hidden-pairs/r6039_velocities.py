"""HD 18220 (R6039): Gaia DR4's 86 velocities of the giant.  Does its 209-d orbit turn, as the crossing dates ask (1.0 deg a year), and does the 7.409-d pair show in the giant's speed?
python3 reviews/duet-findings/triples/hidden-pairs/r6039_velocities.py > .../r6039-velocities-output.txt"""
import os,numpy as np,pandas as pd;from scipy.optimize import least_squares
H=os.path.dirname(os.path.abspath(__file__))+'/';d=pd.read_csv(H+'r6039-velocities.csv');d=d[d.radial_velocity.notna()&(d.radial_velocity_error<5)];t=d.obs_time_rv.values-1802.5;v=d.radial_velocity.values;e=d.radial_velocity_error.values
print(len(t),'velocities, BTJD %.0f to %.0f'%(t.min(),t.max()),'median error %.2f km/s'%np.median(e))
def kep(t,P,T,ec,w,wd):
    M=2*np.pi*((t-T)/P);E=M+ec*np.sin(M)
    for _ in range(20): E=E-(E-ec*np.sin(E)-M)/(1-ec*np.cos(E))
    f=2*np.arctan2(np.sqrt(1+ec)*np.sin(E/2),np.sqrt(1-ec)*np.cos(E/2));W=w+wd*(t-900)/365.25;return np.cos(f+W)+ec*np.cos(W)
def fit(wdot,jit=0.):
    s=np.hypot(e,jit);b=None
    def r(p,full=False):
        y=kep(t,p[0],p[1],np.clip(p[2],0,.9),p[3],p[4] if wdot is None else np.radians(wdot));X=np.c_[np.ones(len(t)),y];c=np.linalg.lstsq(X/s[:,None],v/s,rcond=None)[0];q=(v-X@c)/s;return (q,c) if full else q
    for T0 in np.arange(850,1060,30):
        for w0 in(0,1.5,3.,4.5):
            z=least_squares(r,[209.5,T0,.15,w0]+([0.] if wdot is None else []),x_scale=[.2,5,.05,.3]+([.02] if wdot is None else []),max_nfev=200)
            if b is None or z.cost<b.cost: b=z
    return b,r(b.x,True)
b,(q,c)=fit(0);k=len(t);j=0.
for _ in range(20): j=np.sqrt(max(j*j+(np.mean(q**2)*k/(k-6)-1)*np.median(e)**2,0));b,(q,c)=fit(0,j)
print('extra scatter needed %.2f km/s'%j)
for w in(0,.5,1.,1.5,2.,3.,-1.,None):
    b,(q,c)=fit(w,j);s=np.sqrt(np.diag(np.linalg.inv(b.jac.T@b.jac)));print('turning',('%.1f'%w if w is not None else 'free %.2f +- %.2f'%(np.degrees(b.x[4]),np.degrees(s[4]))),'deg/yr: chi2 %.1f, P %.3f +- %.3f, e %.3f +- %.3f, K %.2f'%((q**2).sum(),b.x[0],s[0],b.x[2],s[2],c[1]))
b,(q,c)=fit(0,j);P=7.4090;s_=np.hypot(e,j);O=[]
for p in(P/2,P,7.1487,7.6846):       # the pair's beat with the wide orbit reaches the giant at P/2 and sidebands
    X=np.c_[np.cos(2*np.pi*t/p),np.sin(2*np.pi*t/p)];a=np.linalg.lstsq(X/s_[:,None],q,rcond=None)[0];O.append('%.3f d: %.2f'%(p,np.hypot(*a)))
print('wave left at the pair\'s periods (km/s):',', '.join(O),'; error of each about %.2f'%(np.median(s_)*np.sqrt(2/k)))
