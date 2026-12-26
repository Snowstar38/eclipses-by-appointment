"""R4152 (TIC 81613361): the eclipse seasons of the three-body solutions kept in r4152-solutions.json, against the four eclipses of 2021 and the empty windows of 2019, 2023 and 2025.
Solutions come from switch_photodyn.py R4152: `data`; GAIA=1 ND=300 ST=12 `scan 87 88 16 1`; GAIA=1 ST=12 NH=12 `hop 3 7`.
Run from the repository root:  python3 reviews/duet-findings/triples/r4152_forecast.py > reviews/duet-findings/triples/r4152-output.txt"""
import os,sys,json,warnings,numpy as np;warnings.filterwarnings('ignore');os.environ['ST']='12'
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import switch_photodyn as S
S.GAIA=True;S.setup('R4152');yr=lambda t:2000+(t+2457000-2451544.5)/365.25
for c,x in json.load(open(H+'/r4152-solutions.json')):
    x=np.array(x);O=S.seasons(x,0,9000);E=np.array([o[1] for o in O if o[3]>.005]);b=np.where(np.diff(E)>200)[0]
    print('cost %.0f  outer %.1f d, e2 %.2f  tilt %.1f deg  %.2f + %.2f + %.2f Msun'%(c,x[5],np.hypot(x[7],x[8]),S.tilt(x),x[12],x[13],x[11]));print('   seasons over 5 ppt: '+', '.join('%.1f to %.1f'%(yr(p),yr(q)) for p,q in zip(np.r_[E[0],E[b+1]],np.r_[E[b],E[-1]])))
    print('   '+'; '.join('%.2f O-C %+.0f min, depth %.0f, model %.0f'%(o[1],o[2]*1440,1e3*o[3],1e3*o[4]) for o in S.times(x,full=True) if o[0]))
