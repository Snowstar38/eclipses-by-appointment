"""Sets the two free numbers of scanlaw.py on dates when Gaia took velocities of 43 stars (visit-dates.csv, from the house's DR4 epoch velocities) and shows how well the law then dates every visit.
python3 reviews/duet-findings/orientations/dates.py   (20 s; needs healpy)"""
import os,numpy as np,pandas as pd,healpy as hp,scanlaw as S
from holes import eclip
H=os.path.dirname(os.path.abspath(__file__))+'/';v=pd.read_csv(H+'visit-dates.csv');T=v.btjd.values+2457000-S.T0;v=v[T>1];T=T[T>1];ids,j=np.unique(v.source_id.values,return_inverse=True)
def eclipfine(i):
    from astropy.coordinates import SkyCoord;import astropy.units as u
    th,ph=hp.pix2ang(4096,i//2**35,nest=True);c=SkyCoord(ph*u.rad,(np.pi/2-th)*u.rad).barycentrictrueecliptic;return np.c_[np.cos(c.lat.rad)*np.cos(c.lon.rad),np.cos(c.lat.rad)*np.sin(c.lon.rad),np.sin(c.lat.rad)]
X=eclipfine(ids);rev0=S.REV
def off(nu,rev):
    S.REV=rev;t,z,L=S.axis(nu);q=np.array([np.interp(T,t,z[:,k]) for k in range(3)]).T;return np.degrees(np.arcsin((q*X[j]).sum(1)/np.linalg.norm(q,axis=1)))
e=T<1690;R=sorted((np.median(abs(off(n,rev0)[e])),round(n,3)) for n in np.r_[np.arange(0,6.28,.2),np.arange(3.78,3.87,.005)]);print('median angle between star and scanned circle, best starts:',R[:2],'typical start',round(np.median([r[0] for r in R[-30:]]),1))
R=sorted((np.median(abs(off(S.NU0,r)[~e])),r) for r in np.arange(1717,1730,1.));print('best days of reversal:',R[:2])
S.REV=rev0;law=S.axis();P=[S.visits(x,*law)[0] for x in X];d=np.array([P[a][abs(P[a]-b).argmin()]-b for a,b in zip(j,T)]);print(len(d),'visits; forecast minus seen in days, 5 16 50 84 95%:',np.percentile(d,[5,16,50,84,95]).round(2),'; within half a day',(abs(d)<.5).mean().round(3))
g=np.random.default_rng(0);r=g.uniform(1,S.SPAN,len(T));print('random dates within half a day:',np.mean([abs(P[a]-b).min()<.5 for a,b in zip(j,r)]).round(3))
