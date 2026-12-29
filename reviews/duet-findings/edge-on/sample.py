"""Orbits of DR4 that carry velocities or a second reading (AstroSpectroSB1, AstroSpectroSB2, OrbitalAlternative), G < 15, 5,200-6,700 K, with over 1 chance in 20 of eclipsing by their tilt and its error (pe) -> sample.parquet in the cache.
Needs the house's yardstick.part*of10.csv.gz and yardstick-nodes.part*of4.csv.gz in $YARD.  python3 reviews/duet-findings/edge-on/sample.py   (30 s)"""
import os
from scipy.stats import norm
W=os.path.expanduser(os.environ.get('EDGE','~/.cache/duet-edge/'));os.makedirs(W,exist_ok=True)
import glob,pandas as pd,numpy as np,gzip,os
Y=[];N=[]
for f in glob.glob(os.path.expanduser(os.environ['YARD'])+'/*.csv.gz'):
    d=pd.read_csv(f,dtype={'source_id':str});(Y if 'period' in d else N).append(d)
y=pd.concat(Y);n=pd.concat(N);print(len(y),len(n),n.columns.tolist());y=y.merge(n,on=['source_id','solution_type']);print(y.columns.tolist(),len(y));g=10**y.logg/2.74e4;y['R1']=np.sqrt(y.m1/g);y['R2']=np.minimum(y.m2_dark.clip(.1)**.9,y.R1)
y['a']=4.208*y.period**(2/3)*(y.m1+y.m2_dark)**(1/3)
ci=np.cos(np.radians(y.inclination)).abs();s=np.sin(np.radians(y.inclination))*np.radians(y.inclination_error.clip(lower=.05))
lim=(y.R1+y.R2)/y.a*1/(1-y.eccentricity**2)
y['pe']=norm.cdf((lim-ci)/s)-norm.cdf((-lim-ci)/s);y['dur']=y.period/np.pi*(y.R1+y.R2)/y.a*24;y['dep']=(y.R2/y.R1)**2
c=pd.read_csv('catalogue/systems-table.csv',dtype=str);known=set(c.gaia_dr3_source_id.dropna())
y['cat']=y.source_id.isin(known)
d=y[y.solution_type.isin(['AstroSpectroSB1','OrbitalAlternative','AstroSpectroSB2'])&(y.pe>.05)&(y.period<1500)];d.to_parquet(W+'sample.parquet');print(len(d),'solutions',d.source_id.nunique(),'stars')
# the control: y.pe <= .05 with periods under 60 d and G < 13, 5,000 drawn blind, through the same tic, fetch and search steps in another $EDGE
