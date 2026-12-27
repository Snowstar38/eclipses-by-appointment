"""How a giant's light in a band follows its temperature and gravity: giant-response.csv, d ln F / d ln T (dT_) and d ln F / d ln g (dg_) in PanSTARRS g and r and JWST F335M and F444W, for infrared_tides.py.
From the MARCS bolometric corrections of Casagrande & VandenBerg (2014, 2018), github.com/casaluca/bolometric-corrections: unpack BCtables2/al2fe_std/r00 of BCtables2.tar.gz and give its path.
Run from the repository root:  python3 reviews/duet-findings/faint-giants/giant_response.py <path>/BCtables2/al2fe_std/r00"""
import os,sys
import re,numpy as np
from scipy.interpolate import RegularGridInterpolator as RG
B=sys.argv[1].rstrip('/')+'/'
T=np.array([2600,2700,2800,2900,3000,3100,3200,3300,3400,3500,3600,3700,3800,3900,4000,4250,4500,4750,5000,5250,5500,5750,6000,6250,6500,6750,7000,7250,7500,7750,8000.]);G=np.arange(-.5,5.51,.5);N=[16,19,21,23,25,26,30,31,31,31,31,31,19]
def load(p):
    s=open(B+p).read();P=re.split(r'\[Fe/H\] =\s*(-?[\d.]+)[^\n]*\n',s)[1:];F=[];C=[]
    for f,b in zip(P[::2],P[1::2]):
        v=np.array(re.findall(r'-?\d+\.\d{4}',b),float);a=np.full((13,31),np.nan);k=0
        for i,n in enumerate(N):
            a[i,:n]=v[k:k+n];k+=n
        assert k==len(v),(k,len(v));F.append(float(f));C.append(a)
    return np.array(F),np.array(C)
class Band:
    def __init__(s,p): s.F,s.C=load(p);s.I=RG((s.F,G,np.log(T)),s.C,bounds_error=False,fill_value=np.nan)
    def bc(s,t,g,f): return s.I(np.stack(np.broadcast_arrays(f,g,np.log(t)),-1))
    def dT(s,t,g,f,h=.04): return np.squeeze(4+.4*np.log(10)*(s.bc(t*np.exp(h),g,f)-s.bc(t*np.exp(-h),g,f))/(2*h))
    def dg(s,t,g,f,h=.25): return np.squeeze(.4*np.log(10)*(s.bc(t,g+h,f)-s.bc(t,g-h,f))/(2*h*np.log(10)))
g,r,w1,w2=[Band(x) for x in('PanSTARR/PanS_g.data','PanSTARR/PanS_r.data','MODBvega/jwst_f335m.data','MODBvega/jwst_f444w.data')]
import pandas as pd
O=[[f,x,t]+[round(float(v),4) for b in(g,r,w1,w2) for v in(b.dT(t,x,f),b.dg(t,x,f))] for f in(-1.,-.5,-.25,0.,.25) for x in(1.,1.5,2.,2.5,3.) for t in range(3400,6001,50)]
pd.DataFrame(O,columns='feh logg teff'.split()+[n+b for b in('g','r','w1','w2') for n in('dT_','dg_')]).to_csv(os.path.dirname(os.path.abspath(__file__))+'/giant-response.csv',index=False,lineterminator='\n')
