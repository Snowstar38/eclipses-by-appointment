"""Which star loses the light in the crossings of stars.py, and of R5349: extra-dips/pixels.py's difference images from full-frame cutouts, against the row's own eclipses in the same sector (off_own_px, 21 arcsec a pixel).  Writes placement.csv.
Run from the repository root:  python3 reviews/duet-findings/triples/hidden-pairs/place.py   (needs tess-point; 1 min)"""
import os;os.environ['OMP_NUM_THREADS']='1'
import sys,numpy as np;D=os.path.dirname(os.path.abspath(__file__));H=D+'/../extra-dips';sys.path.insert(0,H);import importlib.util
sp=importlib.util.spec_from_file_location('pixels',H+'/pixels.py');PX=importlib.util.module_from_spec(sp);sp.loader.exec_module(PX)
import pandas as pd;from multiprocessing import Pool
def one(a): return PX.one(a)
EV=[('R5349',37,2309.67,.3),('R5349',64,3052.65,.3),('R5554',71,3257.6,3.4),('R5554',87,3670.9,1.4),('R5563',75,3363.93,.3),('R5563',75,3366.27,.35),('R5074',58,2890.,1.2),('R5143',33,2224.35,1.)]
if __name__=='__main__':
    with Pool(4) as p: d=pd.DataFrame(p.map(one,EV,chunksize=1)).round(3)
    d.to_csv(D+'/placement.csv',index=False);print(d.to_string())
