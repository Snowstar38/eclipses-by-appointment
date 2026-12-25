"""Galactic orbits of the old rows and of TIC 313323494 in galpy's MWPotential2014 (Sun at 8.2 kpc, 20.8 pc up; circular speed 233 km/s), and what the halo star's age says about the gas its companion kept.
Run from the repository root:  python3 reviews/duet-findings/old-stars/orbits.py > reviews/duet-findings/old-stars/orbits-output.txt   (pip install galpy; writes orbits.csv; 1 min)"""
import os,warnings,numpy as np,pandas as pd;warnings.filterwarnings('ignore')
from galpy.orbit import Orbit;from galpy.potential import MWPotential2014 as MW;import astropy.units as u
H=os.path.dirname(os.path.abspath(__file__));k=pd.read_csv(os.path.join(H,'kinematics.csv')).set_index('source_id');g=pd.read_csv(os.path.expanduser('~/.cache/duet-old/gaia.csv')).drop_duplicates('source_id').set_index('source_id');o=pd.read_csv(os.path.join(H,'old-rows.csv')).row_id.tolist()
I=[1508231646356731392]+[k.index[k.row_id==r][0] for r in o];t=np.linspace(0,8,8001)*u.Gyr;R=[]
for s in I:
    q=g.loc[s];O=Orbit([q.ra,q.dec,1/q.parallax,q.pmra,q.pmdec,k.rv[s]],radec=True,ro=8.2,vo=233.,zo=.0208,solarmotion='schoenrich');O.integrate(t,MW)
    R.append(dict(star=k.row_id[s] if isinstance(k.row_id[s],str) else 'TIC 313323494',v_radial=float(O.vR(use_physical=True)),v_around=float(O.vT(use_physical=True)),v_up=float(O.vz(use_physical=True)),nearest_kpc=float(O.rperi()),farthest_kpc=float(O.rap()),height_kpc=float(O.zmax()),e=float(O.e()),feh=k.rv_template_fe_h[s],mh=k.mh_gspphot[s]))
R=pd.DataFrame(R);R.round(2).to_csv(os.path.join(H,'orbits.csv'),index=False,lineterminator='\n');print(R.head(14).round(2).to_string(index=False));print('e over 0.7:',R[R.e>.7].star.tolist())
O=np.load(os.path.expanduser('~/.cache/duet-old/tracks.npz'))['O'];import tracks as T
print('\nTIC 313323494: donor 0.28 (0.24-0.30), gainer 1.29 (1.24-1.32) Msun now. The donor began as the heavier star, and it left the main sequence within the age of the halo')
for mh in(-1.3,-.9):
    i=np.argmin(abs(np.log10(T.ZG)-np.log10(.014)-mh))
    for age in(8,10,12,13.5):
        r=10**O[0,i,:,:int(age*20)+1];m=min(T.MG[j] for j in range(len(T.MG)) if np.isfinite(r[j]).any() and (np.nanmax(r[j])>5 or not np.isfinite(r[j][-1])));f=lambda a,d:(a-m)/(m-d);print(f'  [M/H] {mh}, {age} Gyr old: donor at first {m:.3f} Msun, so the gainer began at that or less and kept at least {100*f(1.29,.28):.0f}% of what the donor lost ({100*f(1.24,.24):.0f}-{100*f(1.32,.30):.0f}%)')
