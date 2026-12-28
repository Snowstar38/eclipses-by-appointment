"""Gaps in DR4's velocity-only orbits (SB1) against the scanning law.  Low ecliptic latitudes over high ones, by period: what the giants of reviews/2026-12-10-fable51-run107-giants show and what the dates of Gaia's visits foretell.
Forecast: sigma(K) of a nearly round orbit from its visits, with the mean velocity, phase, period and eccentricity free; the number kept goes as sigma^-1.5.  python3 reviews/duet-findings/orientations/velocity_gaps.py (15 s; needs healpy)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import numpy as np,pandas as pd,healpy as hp
from scanlaw import *
from astropy.coordinates import SkyCoord;import astropy.units as u
from concurrent.futures import ProcessPoolExecutor
H=os.path.dirname(os.path.abspath(__file__))+'/';ST=.035;pc=np.exp(np.arange(np.log(30),np.log(620),ST));x=np.array(hp.pix2vec(4,np.arange(192))).T;el=abs(np.degrees(np.arcsin(x[:,2])));BL=((0,15),(15,30),(30,45),(45,90));LAW=axis()
def job(i):
    tc,sn,cs,w,D=visits(x[i],*LAW);rng=np.random.default_rng(i);o=np.zeros(len(pc));r=np.sqrt(w)[:,None]
    for j,p in enumerate(pc):
        for q in rng.uniform(p*np.exp(-ST/2),p*np.exp(ST/2),24):
            a=2*np.pi*tc/q+rng.uniform(0,6.28);B=np.c_[np.cos(a),np.ones(len(tc)),np.sin(a),(tc-SPAN/2)/SPAN*np.sin(a),np.cos(2*a),np.sin(2*a)]*r;o[j]+=(np.linalg.pinv(B.T@B,rcond=1e-10)[0,0]*w.sum()/2)**-.75/24
    return o
if __name__=='__main__':
    with ProcessPoolExecutor(4) as p: M=np.array(list(p.map(job,range(192),chunksize=8)))
    g=pd.read_csv(H+'../../2026-12-10-fable51-run107-giants/giants_dr4.csv',low_memory=False,usecols=['ra','dec','solution_type','period']);g=g[g.solution_type=='SB1'];g['el']=abs(SkyCoord(g.ra.values*u.deg,g.dec.values*u.deg).barycentrictrueecliptic.lat.deg)
    e=np.r_[pc*np.exp(-ST/2),pc[-1]*np.exp(ST/2)];N=[np.histogram(g.period[g.el.between(*b)],e)[0] for b in BL];m=[M[(el>=b[0])&(el<b[1])].mean(0) for b in BL];c=pc<330;O=[]
    for b in (0,1,2):
        s=N[b][c].sum()/N[3][c].sum();r=N[b]/np.maximum(N[3],1)/s;f=m[b]/m[3];O.append(pd.DataFrame(dict(lat_low=BL[b][0],lat_high=BL[b][1],period=pc,n=N[b],n_above_45=N[3],seen=r,err=r*(1/np.maximum(N[b],1)+1/np.maximum(N[3],1))**.5,forecast=f/f[c].mean())))
    O=pd.concat(O);O.round(4).to_csv(H+'velocity-gaps.csv',index=False)
    for b in BL[:3]:
        q=O[(O.lat_low==b[0])&(O.period<330)];print(f'{b[0]}-{b[1]} deg from the ecliptic over 45-90: chi2 of {len(q)} period bins to 330 d, against no gap {(((q.seen-1)/q.err)**2).sum():.0f}, against the forecast {(((q.seen-q.forecast)/q.err)**2).sum():.0f}')
        for lo,hi in((46,48.5),(90,98),(176,190),(190,200),(200,325),(345,390)): w=q=O[(O.lat_low==b[0])&O.period.between(lo,hi)];print(f'   {lo}-{hi} d: seen {np.average(q.seen,weights=1/q.err**2):.2f}+-{(1/q.err**2).sum()**-.5:.2f}, forecast {q.forecast.mean():.2f}, {q.n.sum()} orbits') if len(q) else None
    S=lambda a,b,k: g.period[k].between(a,b).sum()/np.log(b/a)
    print('the year itself, 350-380 d over the mean of 270-320 and 420-480 d, seen and forecast:')
    for b in((0,15),(15,30),(30,45),(45,60),(60,75),(75,90)):
        k=g.el.between(*b);f=M[(el>=b[0])&(el<b[1])].mean(0);w=lambda a,c:f[(pc>a)&(pc<c)].mean();print(f'   {b[0]}-{b[1]} deg: {S(350,380,k)/((S(270,320,k)+S(420,480,k))/2):.2f}, {w(350,380)/((w(270,320)+w(420,480))/2):.2f}')
