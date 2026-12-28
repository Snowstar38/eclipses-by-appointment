"""How the stars of round-orbits.csv.gz and stretched-orbits.csv.gz move through the Milky Way, from DR4's proper motions, parallaxes and velocities (the house's round-orbits-kinematics.csv.gz and stretched-orbits-kinematics.csv.gz in $KIN; for 98-99% the orbit's own barycentre).
U, V, W in km/s towards the centre, along the turning and up, less the Sun's motion (11.1, 12.24, 7.25; Schoenrich et al. 2010) and the disc's shear (Oort 15.3, -11.9; Bovy 2017); z in kpc from the plane, the Sun 21 pc over it.
KIN=<folder> python3 reviews/duet-findings/white-dwarfs/motions.py   (10 s; writes motions.csv.gz)"""
import os,numpy as np,pandas as pd,astropy.units as u;from astropy.coordinates import SkyCoord
H=os.path.dirname(os.path.abspath(__file__))+'/';K=os.path.expanduser(os.environ['KIN'])+'/';O=[]
for n in('round','stretched'):
    q=pd.read_csv(f'{K}{n}-orbits-kinematics.csv.gz');q=q[q.radial_velocity.notna()&q.pmra.notna()&q.source_id.isin(pd.read_csv(f'{H}{n}-orbits.csv.gz',usecols=['source_id']).source_id)]
    c=SkyCoord(q.ra.values*u.deg,q.dec.values*u.deg,distance=1/q.parallax.values*u.kpc,pm_ra_cosdec=q.pmra.values*u.mas/u.yr,pm_dec=q.pmdec.values*u.mas/u.yr,radial_velocity=q.radial_velocity.values*u.km/u.s).galactic
    U,V,W=c.velocity.d_xyz.to_value(u.km/u.s);x,y,z=c.cartesian.xyz.to_value(u.kpc)
    O.append(pd.DataFrame(dict(source_id=q.source_id.values,U=(U+11.1-27.2*y).round(1),V=(V+12.24-3.4*x).round(1),W=(W+7.25).round(1),x=x.round(3),y=y.round(3),z=(z+.021).round(3))))
t=pd.concat(O);t.to_csv(H+'motions.csv.gz',index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0));print([len(o) for o in O])
