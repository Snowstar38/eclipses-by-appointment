"""R2937 from both sides at once: the light of its eclipses in TESS (tilt.py) and Gaia DR4's velocities of its two stars (r2937-gaia-velocities.csv; BTJD, km/s).
Used by joint.py.
W: the pair's weight, 2.82 Msun (the fits of joint.py at 2.7 to 3.1 have their best there, +- 0.06); their errors are put at 2 km/s each at least, the scatter of Gaia's own two-star fit."""
import os;os.environ['OMP_NUM_THREADS']='1'
import ctypes,numpy as np,pandas as pd,tilt as T,pull as U
ROW='R2937'
v=pd.read_csv(T.H+'r2937-gaia-velocities.csv').sort_values('btjd',ascending=False);VT,V1,V2=[np.ascontiguousarray(v[k].values,float) for k in('btjd','v1','v2')];VE=np.full(len(v),2.);T.Lb.weight.argtypes=[ctypes.c_double]
def set_(w,flip): T.Lb.weight(w);T.Lb.velocities(len(v),T.p_(VT),T.p_(V1),T.p_(V2),T.p_(VE),int(flip))
W,FL=float(os.environ.get('W',2.82)),int(os.environ.get('FLIP',1))
def lean(x): i1,i3=np.arccos(x[11]),np.arccos(x[9]);return np.degrees(np.arccos(np.clip(np.cos(i1)*np.cos(i3)+np.sin(i1)*np.sin(i3)*np.cos(x[10]),-1,1)))
def say(s,x): c,q,m=s.chi(x);return T.say(s,c,x).split('| windows')[0]+'| velocities %.1f of %d'%(q[-1],2*len(v)-1)
