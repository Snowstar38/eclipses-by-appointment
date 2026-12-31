"""Light of TIC 408342294 from the cutouts: background off, eclipses of the known 7.6267-d pair cut, slow drifts out.  light(s, cad, r) -> time, light/median, sky, cube, place, distance"""
import os;os.environ["OMP_NUM_THREADS"]="1"
import sys,numpy as np
from concurrent.futures import ProcessPoolExecutor
H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path[:0]=[H,H+'../../triples/tipping',H+'../../ffi-pixels',H+'../../novelty',H+'../edge-on-stars'];import cut as lk
TIC,RA,DE=408342294,68.8977,32.57979;S=(19,43,44,59,70,71,86);P,T0,PS=7.626741,2003.9765,.5354
def light(s,cad=10.,r=2.6): return lk.lc(f'{lk.O}{TIC}-{s}.npz',RA,DE,r=r,cad=cad)
fo=lambda t,p=0.:(((t-T0)/P-p+.5)%1-.5)*P
def flat(t,y,win=1.6,h=.17):
    ok=(abs(fo(t))>h)&(abs(fo(t,PS))>h);b=np.full(len(t),np.nan)
    for i in range(len(t)):
        k=ok&(abs(t-t[i])<win/2)
        if k.sum()>20: b[i]=np.median(y[k])
    return ok&np.isfinite(b),y/b
