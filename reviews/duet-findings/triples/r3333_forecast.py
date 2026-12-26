"""R3333's eclipses run back and forward in every three-body solution kept in r3333-solutions.json (switch_photodyn.py's parameters): when they began, their depth by year, and the primaries of TESS sectors 112-114.
Run from the repository root:  python3 reviews/duet-findings/triples/r3333_forecast.py > reviews/duet-findings/triples/r3333-forecast-output.txt"""
import os,sys,json,warnings,numpy as np;warnings.filterwarnings('ignore')
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import switch_photodyn as S
S.setup('R3333');yr=lambda t:2000+(t+2457000-2451544.5)/365.25
for c,x in json.load(open(H+'/r3333-solutions.json')):
    O=S.seasons(np.array(x),-14000,12000);P=[o for o in O if o[0]>0];on=[o for o in P if o[3]>.002];Y=np.array([yr(o[1]) for o in P]);D=np.array([1e3*o[3] for o in P])
    print('chi2 %.0f  outer %.1f d  tilt %.0f deg  %.2f + %.2f + %.2f Msun  eclipses over 2 ppt from %.0f to %.0f%s'%(c,x[5],S.tilt(x),x[12],x[13],x[11],min(yr(o[1]) for o in on),max(yr(o[1]) for o in on),' (or later)' if max(yr(o[1]) for o in on)>2047 else ''))
    print('   primary depth, ppt:',' '.join('%d %.0f'%(y,D[(Y>=y)&(Y<y+1)].mean()) for y in (1985,1990,1995,2000,2005,2010,2015,2019,2021,2023,2026,2027,2030,2035,2040,2045) if ((Y>=y)&(Y<y+1)).any()))
    print('   next primaries (BTJD, ppt):',' '.join('%.3f %.0f'%(o[1],1e3*o[3]) for o in P if 4390<o[1]<4480))
