"""R4162's eclipse seasons in the three-body solutions kept in r4162-solutions.json, and its next eclipses with their depths.
Run from the repository root:  python3 reviews/duet-findings/triples/r4162_forecast.py > reviews/duet-findings/triples/r4162-forecast-output.txt"""
import os,sys,json,warnings,numpy as np;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import switch_photodyn as S
from astropy.time import Time
S.setup('R4162');iso=lambda t:Time(t+2457000,format='jd').iso[:16];yr=lambda t:2000+(t+2457000-2451544.5)/365.25
for c,x in json.load(open(H+'/r4162-solutions.json')):
    O=S.seasons(np.array(x),-3000,8000);E=[o[1] for o in O if o[3]>.002];b=np.where(np.diff(E)>60)[0]
    print('chi2 %.0f  outer %.1f d  tilt %.1f deg  %.2f + %.2f + %.2f Msun  seasons over 2 ppt: '%(c,x[5],S.tilt(x),x[12],x[13],x[11])+', '.join('%.1f to %.1f'%(yr(a),yr(z)) for a,z in zip(np.r_[E[0],np.array(E)[b+1]],np.r_[np.array(E)[b],E[-1]])))
    print('   deepest eclipse by half year, ppt: '+' '.join('%.1f %.0f'%(y,1e3*max([o[3] for o in O if y<=yr(o[1])<y+.5]+[0])) for y in np.arange(2025.5,2031,.5)))
    print('   next: '+'; '.join('%s UTC %.0f'%(iso(o[1]),1e3*o[3]) for o in O if 4400<o[1]<4500))
