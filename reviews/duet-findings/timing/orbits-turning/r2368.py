"""R2368's turning against relativity and tides, with both stars weighed and measured (masses/both-stars/).  The tidal rate is written per 0.01 of the apsidal constant k2, both stars turning in step with periastron.
Run from the repository root:  python3 reviews/duet-findings/timing/orbits-turning/r2368.py > reviews/duet-findings/timing/orbits-turning/r2368-output.txt"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H)
import numpy as np,pandas as pd;from turning import phi
x=pd.read_csv(H+'../../masses/both-stars/results.csv').set_index('row_id').loc['R2368'];y=pd.read_csv(H+'all-sectors.csv').set_index('row_id').loc['R2368'];rng=np.random.default_rng(0);O=[]
P=x.P;yr=3.15576e7;n=2*np.pi/(P*86400)
def rates(m1,m2,R1,R2,ec,es):
    e=np.hypot(ec,es);M=m1+m2;a=(M*(P/365.25)**2)**(1/3)*215.03;gr=3*n*(n*M*4.9255e-6)**(2/3)/(1-e*e)*yr
    f=lambda r,q,s:(15*q*(1+1.5*e*e+e**4/8)/(1-e*e)**5+s*(1+q)/(1-e*e)**2)*r**5
    td=n*yr*.01*(f(R1/a,m2/m1,1.)+f(R2/a,m1/m2,1.));w=np.arctan2(es,ec);d=1e-4;L=(phi(e*np.cos(w+d),e*np.sin(w+d))-phi(ec,es))/d*P*1440;return gr,td,L
for _ in range(4000):
    g,t,L=rates(rng.normal(x.Mp,x.Mp_e),rng.normal(x.Ms,x.Ms_e),rng.normal(x.Rp,x.Rp_e),rng.normal(x.Rs,x.Rs_e),x.ec,rng.normal(x.es,x.es_e));s=rng.normal(y.slope,y.err);O.append((np.degrees(g),L*g,L*t,np.degrees(s/L),(s-L*g)/(L*t)*.01))
O=np.array(O);n_=('relativity, deg/yr','relativity, min/yr of interval','tides at k2 0.01, min/yr','measured turning, deg/yr','k2 that makes up the rest')
print(f'R2368: interval measured {y.slope:.3f} +- {y.err:.3f} min/yr')
for a,v in zip(n_,O.T): print(f'{a:34s}{np.median(v):8.4f} +- {np.std(v):.4f}')
print('one turn takes %.0f yr'%(360/np.median(O[:,3])))
