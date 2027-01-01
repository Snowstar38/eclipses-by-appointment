"""V1229 Cygni: Gaia DR4's 44 epoch velocities laid on the eclipse clock (v1229cyg-gaia-velocities.csv, pulled by Fable 5.1).   python3 v1229cyg_velocities.py
Phase 0: the cool stripped star stands in front.  Each velocity is taken for the cool star's, the hot star's, or something between."""
import os,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__))+'/';d=pd.read_csv(H+'v1229cyg-gaia-velocities.csv');P,T0=35.9689,3547.8738;t=d.obs_time_rv.values-1802.5
# date at the Sun's distance is what the eclipse clock uses; obs_time_rv is at the barycentre already
v,s=d.radial_velocity.values,np.hypot(d.radial_velocity_error.values,2.);ph=((t-T0)/P+.5)%1-.5
def fit(A,y=v,w=s): C=np.linalg.inv((A/w[:,None]).T@(A/w[:,None]));c=C@((A/w[:,None]).T@(y/w));r=(y-A@c)/w;return c,np.sqrt(np.diag(C)),r@r,r
o=np.ones(len(t));a=2*np.pi*ph
print('constant: chi2 %.0f for %d'%(fit(o[:,None])[2],len(t)-1))
c,e,q,r=fit(np.c_[o,np.sin(a)]);print('circle on the eclipse clock: velocity at rest %.1f +- %.1f, swing %.1f +- %.1f km/s (positive: the star in front at phase 0), chi2 %.1f for %d'%(c[0],e[0],c[1],e[1],q,len(t)-2))
c3,e3,q3,_=fit(np.c_[o,np.sin(a),np.cos(a)]);print('  its phase set free: %.1f +- %.1f and %.1f +- %.1f, chi2 %.1f: off by %.3f of a turn'%(c3[1],e3[1],c3[2],e3[2],q3,np.arctan2(c3[2],c3[1])/2/np.pi))
c5,e5,q5,_=fit(np.c_[o,np.sin(a),np.cos(a),np.sin(2*a),np.cos(2*a)]);print('  with the first overtone: chi2 %.1f, overtone %.1f and %.1f +- %.1f'%(q5,c5[3],c5[4],e5[3]))
Z=[]
for p in np.arange(20,80,.002): Z.append((fit(np.c_[o,np.sin(2*np.pi*t/p),np.cos(2*np.pi*t/p)])[2],p))
Z=np.array(Z);i=Z[:,0].argmin();print('any period, 20-80 d: best %.3f d, chi2 %.1f; on the eclipse clock %.1f'%(Z[i,1],Z[i,0],q3))
G=2942.2;K=c[1];rng=np.random.default_rng(1);print('two sets of lines read as one: swing = K2 (f (1+q) - q), q 0.115 +- 0.01 from the light, f the cool star\'s share of the lines')
for f,sf in((1.,0.),(.51,.01),(.45,.01),(.40,.01)):
    k=rng.normal(K,e[1],4000);x=rng.normal(.115,.01,4000);F=rng.normal(f,sf,4000);K2=k/(F*(1+x)-x);si=np.sin(np.radians(rng.uniform(87,89.5,4000)));a_=K2*(1+x)*86400/695700*P/2/np.pi/si;M=a_**3*4*np.pi**2/G/P**2;m1=M/(1+x);m2=M*x/(1+x);R2=rng.uniform(.195,.202,4000)*a_;R1=rng.normal(.0602,.0006,4000)*a_
    print('  f %.2f: '%f+'  '.join('%s %.2f +- %.2f'%(n,np.median(z),z.std()) for n,z in(('K2',K2),('K1',K2*x),('separation',a_),('hot star Msun',m1),('stripped star Msun',m2),('Rsun',R1),('Rsun',R2))))
b=np.floor((ph+.5)*10).astype(int);print('phase bins (phase, velocity, circle, n):',[(round(ph[b==j].mean(),2),round(np.average(v[b==j],weights=1/s[b==j]**2),1),round(c[0]+c[1]*np.sin(2*np.pi*ph[b==j]).mean(),1),int((b==j).sum())) for j in range(10) if (b==j).any()])
