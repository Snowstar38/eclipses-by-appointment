"""Do the lighter white dwarfs circle older stars?  Old stars move faster up and down through the Milky Way's disc.  DESI's velocities (against the Sun's own motion and the disc's turning) of the stars of barium-orbits.csv.gz, by the kind of partner; the orbit's own motion, some 5-10 km/s, is in all alike.
python3 reviews/duet-findings/white-dwarfs/ages.py > reviews/duet-findings/white-dwarfs/ages-output.txt   (5 s; column vd of barium-orbits.csv.gz)"""
import os;import numpy as np,pandas as pd;from astropy.coordinates import SkyCoord;from scipy.stats import mannwhitneyu
H=os.path.dirname(os.path.abspath(__file__))+'/';D=pd.read_csv(H+'barium-orbits.csv.gz');D=D[D.vd.notna()&(D.snr>12)&D.period.between(150,2500)].copy()
g=SkyCoord(D.ra.values,D.dec.values,unit='deg').galactic;l,b=g.l.rad,g.b.rad;d=1/D.parallax*np.cos(b);R=8.2;x=np.array([np.ones(len(D))*0-np.cos(l)*np.cos(b),-np.sin(l)*np.cos(b),-np.sin(b),d*np.sin(2*l)*np.cos(b)]).T
y=D.vd.values;k=np.ones(len(D),bool)
for _ in range(8): c=np.linalg.lstsq(x[k],y[k],rcond=None)[0];r=y-x@c;k=abs(r)<3*1.4826*np.median(abs(r))
print('Sun\'s motion U V W, Oort A:',c.round(1));D['v']=y-x@c;D['b']=np.degrees(b);D['w']=abs(D.v)
K=dict(light=(D.eccentricity<.1)&D.m2_dark.between(.38,.49)&D.period.between(380,1150),middle=(D.eccentricity<.1)&D.m2_dark.between(.52,.585),heavy=(D.eccentricity<.1)&D.m2_dark.between(.6,.75),stretched=(D.eccentricity>.3)&D.m2_dark.between(.38,.75))
sg=lambda z:1.4826*np.median(abs(z))
for n,cut in(('all latitudes',D.b.abs()>0),('over 45 deg from the plane, where the line of sight runs up and down',D.b.abs()>45)):
    print(n)
    for k,q in K.items(): z=D[q&cut];e=[sg(z.v.sample(frac=1,replace=True,random_state=i)) for i in range(300)];print(f'   {k:10s}{len(z):5d}  spread {sg(z.v):.1f} +- {np.std(e):.1f} km/s; over 60 km/s {100*(z.w>60).mean():.0f}%; median [Fe/H] {z.feh.median():.2f}, star {z.m1.median():.2f} Msun, {z.teff.median():.0f} K')
    for a,c in(('light','heavy'),('light','stretched'),('heavy','stretched'),('middle','heavy')): print(f'   {a} against {c}: rank p {mannwhitneyu(D.w[K[a]&cut],D.w[K[c]&cut])[1]:.2g}')
# like for like: heavy ones and stretched ones weighted to the light ones' metals and weights
from numpy.random import default_rng
rng=default_rng(0);L=D[K['light']]
for n in('heavy','stretched'):
    P=D[K[n]];o=[]
    for _ in range(100):
        i=[rng.choice(np.argsort(((P.feh.values-f)/.12)**2+((P.m1.values-m)/.06)**2)[:5]) for f,m in L[['feh','m1']].sample(120,random_state=int(rng.integers(1e9))).values];o.append(sg(P.v.values[i]))
    print(f'{n} ones matched to the lighter kind\'s metals and weights: spread {np.mean(o):.1f} +- {np.std(o):.1f} km/s')
