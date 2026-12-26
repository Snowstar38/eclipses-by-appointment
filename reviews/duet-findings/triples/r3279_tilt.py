"""R3279's switch-on read as a tilt: a straight line in cos i fitted to the light lost within 58 min of mid-eclipse in six epochs, 2019.2-2026.9.  Star 1 1.66 +- 0.12 Msun and 1.55 +- 0.15 Rsun
(an 8,000-K star), the companion from Gaia's K1 (29.78 km/s), Gaia's e 0.208 and omega 237.5 deg.  The first four epochs are QLP's; the full-frame cubes of sectors 99 and 111 are held out and scaled by sector 90, measured both ways.
Then the fastest turning that Gaia DR4's 654-d outer orbit can give at its dark mass (quadrupole).   python3 reviews/duet-findings/triples/r3279_tilt.py > reviews/duet-findings/triples/r3279-tilt-output.txt"""
import os,math,numpy as np,pandas as pd
from scipy.optimize import brentq,least_squares
import a73_photodyn as A
H=os.path.dirname(os.path.abspath(__file__));q=pd.read_csv(os.path.join(H,'r3279-shapes.csv'));q=q[q.kind=='P'];P,K,e,w=5.190019,29.78,.208,math.radians(237.5)
def mean(ss):
    g=q[(q.source=='QLP')&q.sector.isin(ss)];u=1/g.mean_err**2;return np.average(g.year,weights=u),(g.mean_ppt*u).sum()/u.sum(),math.hypot(u.sum()**-.5,.04*(g.mean_ppt*u).sum()/u.sum())
E=[mean(s) for s in((9,10),(36,37),(63,),(90,))];c=q[q.source=='cube'].set_index('sector');z=E[3][1]/c.mean_ppt[90];X=[(c.year[s],c.mean_ppt[s]*z,c.mean_ppt[s]*z*math.sqrt((c.mean_err[s]/c.mean_ppt[s])**2+(c.mean_err[90]/c.mean_ppt[90])**2+.08**2)) for s in(99,111)]
print('light lost near mid-eclipse, ppt:',' '.join('%.1f: %.1f+-%.1f'%v for v in E),'| held out',' '.join('%.1f: %.1f+-%.1f'%v for v in X));rng=np.random.default_rng(2);O=[];t=np.linspace(-.04,.04,9);C=[]
for _ in range(1500):
    M1,R1=rng.normal(1.66,.12),rng.normal(1.55,.15);m=brentq(lambda m:212.9*m/(M1+m)**(2/3)/P**(1/3)/math.sqrt(1-e*e)-K,.05,2);R2=m**.9*rng.normal(1,.05);k=R2/R1;ee,ww=max(0,rng.normal(e,.11)),w+rng.normal(0,.48);r=4.2084*((M1+m)*P*P)**(1/3)*(1-ee**2)/(1+ee*math.sin(ww));v=2*math.pi*4.2084*((M1+m)*P*P)**(1/3)/P*(1+ee*math.sin(ww))/math.sqrt(1-ee**2)
    f=lambda ci:1e3*np.mean([A.lost(math.hypot(r*ci,v*x)/R1,k) for x in t]);g=lambda p,y:f(abs(p[0]+p[1]*(y-2023)));b=(1+k)*R1/r
    s=min((least_squares(lambda p:[(g(p,y)-d)/s for y,d,s in E],[b*u,-b*h],x_scale=[.01,.001]) for u in(.85,.95) for h in(.01,.03)),key=lambda s:s.cost)
    if 2*s.cost>12 or s.x[1]>0: continue
    p=s.x;C.append(2*s.cost);O.append((m,k,math.degrees(math.acos(p[0]+p[1]*2.2)),math.degrees(-p[1]),2023+(b-p[0])/p[1],g(p,X[0][0]),g(p,X[1][0]),g(p,2027.2),2023-p[0]/p[1]))
O=np.array(O);print(len(O),'draws; chi2 of the four epochs, median %.1f for 2'%np.median(C))
for n,u in zip('companion mass (Msun)|radius ratio|inclination 2025.2 (deg)|turning rate (deg/yr)|first contact (year)|foretold 2026.0 (ppt)|foretold 2026.9|foretold 2027.2|edge-on (year)'.split('|'),O.T): print('  %-26s %8.2f  (%.2f to %.2f)'%(n,*np.percentile(u,[50,16,84])))
a0=.48486/1.23134;Mp=1.66+.38;m3=brentq(lambda m:m/(Mp+m)*((Mp+m)*(653.97/365.25)**2)**(1/3)-a0,.01,5);pn=4/3*(Mp+m3)/m3*(653.97**2/P/365.25)*(1-.3211**2)**1.5;print('DR4 third star, dark: %.2f Msun; node period / cos j %.0f yr; fastest turning %.3f deg/yr (tilt 45 deg)'%(m3,pn,180/pn))
