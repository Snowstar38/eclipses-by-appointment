"""The census's three faint third stars (clock_census.py: R2022, R2311, R962) with the third body's pull on the pair as well as its light travel: clock_nbody.py's runs at the dark mass and at the near-twin's, over four outer nodes and both omega branches.
Pair masses are census.csv's main-sequence total, split 0.72/0.28.  Run from the repository root:  python3 reviews/duet-findings/triples/substellar/faint_check.py > reviews/duet-findings/triples/substellar/faint-check-output.txt   (offline, about four minutes on four cores)"""
import os,sys;os.environ['OMP_NUM_THREADS']='1'
import numpy as np
from multiprocessing import Pool
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import clock_nbody as N
RS=('R2022','R2311','R962')
for r in RS: x=N.S.c.loc[r];N.ROWS[r]=(.72*x.M12,.28*x.M12,(x.m3_dark,x.m3_twin))
if __name__=='__main__':
    J=[(r,m,b,np.radians(o),(0,0,0,0)) for r in RS for m in N.ROWS[r][2] for b in(0,180) for o in(0,90,180,270)]
    with Pool(4) as p: R=p.map(N.job,J,chunksize=1)
    for r in RS:
        for m in N.ROWS[r][2]: b=min((q for q in R if q[0][:2]==(r,m)),key=lambda q:q[1]);print(f'{r} m3 {m:.2f} Msun: chi2 {b[1]:.1f} for {b[3]}; pulls {b[2]}; node {np.degrees(b[0][3]):.0f}, omega +{b[0][2]}')
