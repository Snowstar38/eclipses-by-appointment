"""How well the eclipses alone fix the outer period: all the light of a row of switch_photodyn.py refitted with the outer period held on a grid, Gaia left out, from the nearest solutions of the scan (and their mirror images).
Run from the repository root:  python3 reviews/duet-findings/triples/switch_profile.py R1857 170 350 10   (needs the scan's files; about a minute)"""
import os,sys,json,glob;os.environ.pop('GAIA',None)
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);import numpy as np,switch_photodyn as S
from multiprocessing import Pool
def go(a):
    r,P,x,s=a;st=S.setup;S.setup(r);S.LO[5],S.HI[5]=P-.3,P+.3;x=np.array(x);x[5]=P;x[6]=S.A.T0R+(x[6]-S.A.T0R)
    S.setup=lambda q:None
    try:
        S.TE,S.DE=.002,.05;y=x
        for t,d,n in((.004,.08,25),(.0006,.02,20)): S.TE,S.DE=t,d;y=S.lsq(y,n).x
        return P,*S.full((r,y,[(12,8),(4,12)]))
    finally: S.setup=st
if __name__=='__main__':
    r=sys.argv[1];G=np.arange(*(float(v) for v in sys.argv[2:5]));R=[q[:2] for f in glob.glob(f'{S.CDIR}/{r}-scan-*.json') for q in json.load(open(f))];R=[q for q in R if q[0]<400];J=[]
    for P in G:
        for q in sorted(R,key=lambda q:abs(q[1][5]/P-1))[:int(os.environ.get('NN',5))]: J.append((r,float(P),q[1],0))
    with Pool(4) as p: Q=p.map(go,J,chunksize=1)
    print(r,'outer period held (d): least chi2 of the light and priors; tilt, m3, e2')
    for P in G: b=min((q for q in Q if q[0]==P),key=lambda q:q[1]);print('  %.0f  %.1f  tilt %.0f  m3 %.2f  e2 %.2f'%(P,b[1],S.tilt(b[2]),b[2][11],np.hypot(b[2][7],b[2][8])))
