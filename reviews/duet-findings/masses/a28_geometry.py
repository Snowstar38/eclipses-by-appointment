"""A28 (TIC 145034339): which eclipse geometries reproduce the fitted trapezoids, and what mass sum each implies.

Earthshine's trapezoid fits (T14, ingress fraction, depth) to the QLP eclipses are reproduced by simulating
limb-darkened two-disc eclipses on a near-circular 51.31-d orbit and fitting them with the same trapezoid.
Shape depends only on r_big = R_big/a, r_small = R_small/a and the impact parameter b = cos i; depths add the
TESS light split. For every geometry that fits, Gaia's parallax, G and BP-RP fix the temperatures and the
physical radii (a28_scale photometry), hence a, hence the mass sum; this is compared with Gaia's SB2 mass sum.
Usage: python3 a28_geometry.py [u1 u2]   (quadratic TESS limb darkening; default 0.40 0.20)
"""
import numpy as np, csv, os, sys
from scipy.optimize import least_squares, brentq
here=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,here)
P=51.3106
OBS=dict(TA=1.4088,eTA=0.006,fA=0.388,efA=0.012,dA=0.203,edA=0.008,   # deeper eclipse (s7, s34)
         TB=1.391,eTB=0.012,fB=0.39,efB=0.012,dB=0.052,edB=0.004)     # shallower (s8, s35, s88)
U=tuple(float(x) for x in sys.argv[1:3]) if len(sys.argv)>2 else (0.40,0.20)
TAG='' if len(sys.argv)<=2 else '-u%s-%s'%tuple(sys.argv[1:3])
rho=np.linspace(0,1,161)[1:]-1/320; I=1-U[0]*(1-np.sqrt(1-rho**2))-U[1]*(1-np.sqrt(1-rho**2))**2
W=I*rho; W/=W.sum()
def blocked(d,Rb,Rf):
    """fraction of the back star's (radius Rb) LD flux hidden by a front disc Rf at separation d"""
    r=rho[None,:]*Rb; d=d[:,None]
    with np.errstate(invalid='ignore',divide='ignore'):
        cosv=(r**2+d**2-Rf**2)/(2*r*d)
    frac=np.where(cosv<=-1,1.0,np.where(cosv>=1,0.0,np.arccos(np.clip(cosv,-1,1))/np.pi))
    frac=np.where(d+r<=Rf,1.0,frac)
    return (frac*W[None,:]).sum(1)
t=np.linspace(-1.3,1.3,521)
def sep(b): ph=2*np.pi*t/P; return np.sqrt(np.sin(ph)**2+(b*np.cos(ph))**2)
def trap(t,dep,T,f):
    x=np.abs(t); h=T/2; ti=f*T; y=np.where(x<=h-ti,dep,np.where(x<h,dep*(h-x)/ti,0)); return y
def fit_trap(y):
    r=least_squares(lambda p: trap(t,*p)-y,[y.max(),1.4,0.3],bounds=([0,0.3,0.02],[1,2.6,0.5]))
    return r.x
rows=[]
for rbig in np.arange(0.050,0.1401,0.0025):
  for k in np.arange(0.15,1.0001,0.025):
    rs=k*rbig; S=rbig+rs
    for b in np.arange(0,S,S/40):
      d=sep(b)
      if d.min()>=S: continue
      yb=blocked(d,rbig,rs)     # small star in front of big
      ys=blocked(d,rs,rbig)     # big star in front of small
      pb=fit_trap(yb); ps=fit_trap(ys)
      # the two eclipses share T14 and ingress fraction to within errors? (cheap pre-cut on shape)
      for lab,(pA,yA),(pB,yB) in (('big_behind_in_A',(pb,yb),(ps,ys)),('small_behind_in_A',(ps,ys),(pb,yb))):
        chi=((pA[1]-OBS['TA'])/OBS['eTA'])**2+((pA[2]-OBS['fA'])/OBS['efA'])**2 \
           +((pB[1]-OBS['TB'])/OBS['eTB'])**2+((pB[2]-OBS['fB'])/OBS['efB'])**2
        if chi>40: continue
        # light split: depth_A = f_A_star * dA_unit, depth_B = (1-f_A_star) * dB_unit
        fa_list=np.linspace(0.02,0.98,97)
        cd=((fa_list*pA[0]-OBS['dA'])/OBS['edA'])**2+(((1-fa_list)*pB[0]-OBS['dB'])/OBS['edB'])**2
        j=cd.argmin(); chi_tot=chi+cd[j]
        fbig=fa_list[j] if lab=='big_behind_in_A' else 1-fa_list[j]
        rows.append((lab,rbig,rs,b,b/S,pA[1],pA[2],pA[0],pB[1],pB[2],pB[0],fbig,chi_tot))
rows.sort(key=lambda r:r[-1])
hdr=['case','r_big','r_small','b','b_over_rsum','TA','fA','unitdepthA','TB','fB','unitdepthB','f_big_tess','chi2']
with open(os.path.join(here,'a28-geometry-grid%s.csv'%TAG),'w',newline='') as f:
    w=csv.writer(f,lineterminator='\n'); w.writerow(hdr); [w.writerow([r[0]]+[f"{x:.4g}" for x in r[1:]]) for r in rows]
print(len(rows),"geometries kept; best 15:")
for r in rows[:15]: print(r[0],' '.join(f"{x:.4g}" for x in r[1:]))
