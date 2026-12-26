"""R288's switch-on read as a tilt: the impact parameter each sector's primary depth asks for, with star 1's mass and radius drawn around 1.13 +- 0.08 Msun and 1.30 +- 0.08 Rsun,
the companion's mass from Gaia's K1 (48.76 km/s) and a main-sequence radius (+-5%), circular orbit; then a straight line in cos i through the 2025-26 depths, held to no eclipse (< 0.7 ppt) in 2018.8 and 2020.8.
Run from the repository root:  python3 reviews/duet-findings/triples/r288_tilt.py > reviews/duet-findings/triples/r288-tilt-output.txt"""
import os,math,numpy as np,pandas as pd
from scipy.optimize import brentq
import a73_photodyn as A
H=os.path.dirname(os.path.abspath(__file__));q=pd.read_csv(os.path.join(H,'r288-shapes.csv'));P,K=6.9345,48.76;rng=np.random.default_rng(1)
g=q[(q.source=='cube')&(q.kind=='P')&q.sector.isin((97,105,106))];print(g[['sector','year','depth_ppt','depth_err','t14_h','t14_err']].to_string(index=False));O=[]
def m2(M1): return brentq(lambda m:212.9*(m/(M1+m)**(2/3))/P**(1/3)-K,.05,2)
for _ in range(4000):
    M1,R1=rng.normal(1.13,.08),rng.normal(1.30,.08);m=m2(M1);R2=m**.9*rng.normal(1.,.05);k=R2/R1;a=4.2084*((M1+m)*P*P)**(1/3);L=rng.uniform(.0,.05)
    f=lambda b:(1-L)*A.lost(b,k);d=[rng.normal(x,math.hypot(e,.04*x))/1e3 for x,e in zip(g.depth_ppt,g.depth_err)]
    try: b=[brentq(lambda z:f(z)-x,.2,1+k) for x in d]
    except ValueError: continue
    c=np.array(b)*R1/a;yr=g.year.to_numpy();s,c0=np.polyfit(yr-2026,c,1)
    if s>=0: continue
    off=lambda y:f((c0+s*(y-2026))*a/R1)*1e3
    if off(2018.8)>.7 or off(2020.76)>.7: continue
    w0=1/(1+k);dur=lambda z:24*P/math.pi*math.asin(R1/a*math.sqrt(max(0,(1+k)**2-z*z)))
    O.append((m,R2,k,math.degrees(math.acos(c[0])),math.degrees(math.asin(-s)),2026+((1+k)*R1/a-c0)/s,2026-c0/s,off(2027.),off(2030.),off(2035),dur(b[0]),dur(b[1])))
O=np.array(O);print(len(O),'of 4000 draws allowed')
for n,v in zip('companion mass (Msun)|its radius (Rsun)|radius ratio|inclination 2025.8 (deg)|turning rate (deg/yr)|first contact (year)|edge-on (year)|depth 2027 (ppt)|depth 2030|depth 2035|T14 2025.8 (h)|T14 2026.5'.split('|'),O.T): print('  %-26s %8.2f  (%.2f to %.2f)'%(n,*np.percentile(v,[50,16,84])))
