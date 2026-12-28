"""Is a Gaia period that disagrees with the eclipses an echo of the eclipse period?  For every catalogue row with both (ratio not a simple one), an orbit of the eclipse period and Gaia's eccentricity, facing 150 ways, is sampled on the dates and scan angles that scanlaw.py gives for the star's place, and searched as Gaia would: velocities by a sine, sky motion by a circular orbit beside the five astrometric terms.
echo = share of the motion explained at Gaia's period (within 0.35 of a frequency step) over the share explained at the true one; chance = how often a random period within 3 cycles a year of Gaia's gives as strong an echo (300 tries).
python3 reviews/duet-findings/orientations/echoes.py   (15 s; needs astropy)"""
import os,sys;os.environ['OMP_NUM_THREADS']='1'
import numpy as np,pandas as pd
from scanlaw import *
from astropy.coordinates import SkyCoord;import astropy.units as u
from concurrent.futures import ProcessPoolExecutor
H=os.path.dirname(os.path.abspath(__file__))+'/';t=pd.read_csv(H+'../../../catalogue/systems-table.csv',low_memory=False);t=t[t.eclipse_period_d.notna()&t.gaia_orbit_period_d.notna()&t.ra_deg.notna()].copy();t['ratio']=(t.gaia_orbit_period_d/t.eclipse_period_d).astype(float)
t=t[np.all([abs(t.ratio/k-1)>.02 for k in(1,2,3,.5,1/3,1.5,2/3)],0)].reset_index(drop=True);c=SkyCoord(t.ra_deg.values.astype(float)*u.deg,t.dec_deg.values.astype(float)*u.deg).barycentrictrueecliptic;X=np.c_[np.cos(c.lat.rad)*np.cos(c.lon.rad),np.cos(c.lat.rad)*np.sin(c.lon.rad),np.sin(c.lat.rad)];t['ecl_lat']=c.lat.deg.round(1);LAW=axis()
def job(i,no=150,nc=300):
    a=t.iloc[i];rng=np.random.default_rng(i);sky='rbital' in a.gaia_orbit_type or 'Astro' in a.gaia_orbit_type;pe,pg=float(a.eclipse_period_d),float(a.gaia_orbit_period_d);e=min(a.gaia_eccentricity if a.gaia_eccentricity==a.gaia_eccentricity else .2,.6)
    f=1/pg;near=np.linspace(-.35,.35,7)/SPAN;fc=abs(f+rng.uniform(-3,3,nc)/365.25);fc=fc[fc>1/3000]
    tc,sn,cs,w,D=visits(X[i],*LAW);r=np.sqrt(w);M=2*np.pi*tc[None]/pe+rng.uniform(0,2*np.pi,(no,1));E=M+e*np.sin(M)
    for _ in range(8): E=E-(E-e*np.sin(E)-M)/(1-e*np.cos(E))
    if sky: T=thiele(rng.uniform(-1,1,no),*rng.uniform(0,2*np.pi,(2,no)));x,y=np.cos(E)-e,np.sqrt(1-e*e)*np.sin(E);s=(T[:,0,None]*x+T[:,2,None]*y)*cs+(T[:,1,None]*x+T[:,3,None]*y)*sn;B0=D
    else: s=np.cos(2*np.arctan2(np.sqrt(1+e)*np.sin(E/2),np.sqrt(1-e)*np.cos(E/2))+rng.uniform(0,2*np.pi,(no,1)));B0=np.ones((len(tc),1))
    Q,_=np.linalg.qr(B0*r[:,None]);s=s*r;s=s-(s@Q)@Q.T;n0=(s*s).sum(1)
    def share(q):
        a=2*np.pi*q*tc;B=(np.c_[np.cos(a)*cs,np.cos(a)*sn,np.sin(a)*cs,np.sin(a)*sn] if sky else np.c_[np.cos(a),np.sin(a)])*r[:,None];q_,_=np.linalg.qr(B-Q@(Q.T@B));return (((s@q_)**2).sum(1)/n0).mean()
    s0=share(1/pe);g=max(share(f+d) for d in near)/s0;C=np.array([max(share(q+d) for d in near[::3]) for q in fc])/s0;return g,(C>=g).mean(),(C>.25).mean(),len(tc)
if __name__=='__main__':
    with ProcessPoolExecutor(4) as p: R=np.array(list(p.map(job,range(len(t)),chunksize=8)))
    t['echo'],t['chance'],t['strong_by_chance'],t['visits']=R[:,0].round(3),R[:,1].round(3),R[:,2].round(3),R[:,3].astype(int);C=['row_id','tic','confidence','eclipse_period_d','gaia_orbit_period_d','gaia_orbit_type','gaia_eccentricity','ecl_lat','visits','echo','chance']
    print('Rows whose Gaia period is not the eclipse period nor a simple multiple:',len(t));print('Gaia period over eclipse period; rows; echo over 0.25; as many expected by chance; chance under 0.02')
    for lo,hi in((0,4),(4,10),(10,30),(30,1e9)): k=t.ratio.between(lo,hi);print(f'  {lo}-{hi:.0f}: {k.sum()}  {(t.echo[k]>.25).sum()}  {t.strong_by_chance[k].sum():.1f}  {(t.chance[k]<.02).sum()}')
    q=t[t.ratio.between(.25,4)].sort_values('echo',ascending=False);print('\nToo close for a stable triple:');print(q[C].to_string(index=False));q[C].to_csv(H+'echoes.csv',index=False)
