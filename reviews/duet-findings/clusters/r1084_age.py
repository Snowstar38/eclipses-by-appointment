"""R1084's age and masses from its eclipses and its light alone: on each model grid, the pairs whose radii sum matches the eclipse shape, against the pair's luminosity from K.
Models: the grids in the ysoisochrone 1.2.0 wheel (pip download ysoisochrone; unzip).   Run:  python3 r1084_age.py <path to ysoisochrone/data>"""
import sys,numpy as np,scipy.io
from scipy.interpolate import RegularGridInterpolator as RG
from scipy.optimize import brentq
D=sys.argv[1];S3=1.095                     # (R1+R2)/Mtot^(1/3), r1084-output.txt
K,PLX,EPLX=11.158,5.206,.05                # 2MASS Ks; the cluster's parallax with Gaia's zero point left out
def grid(n):
    d=scipy.io.loadmat(f'{D}/{n}_AgeMassGrid_YSO_builtin_matrix.mat');A,M,X=d['log_age'].squeeze(),d['mass'].squeeze(),d['logt_logl'];T,L=(RG((A,M),X[...,i],bounds_error=False) for i in(0,1))
    def f(m,a):
        t,l=float(T((np.log10(a*1e6),m))),float(L((np.log10(a*1e6),m)));return 10**(l/2)*(5772/10**t)**2,10**t,l
    return f
def pair(f,a,q):
    h=lambda m:(f(m,a)[0]+f(q*m,a)[0])/((1+q)*m)**(1/3)-S3;ms=np.arange(.13,.75,.01);v=np.array([h(m) for m in ms]);i=np.where(v[:-1]*v[1:]<0)[0]
    return None if len(i)==0 else (lambda m:(m,q*m,f(m,a),f(q*m,a),np.log10(10**f(m,a)[2]+10**f(q*m,a)[2])))(brentq(h,ms[i[0]],ms[i[0]+1]))
MK=K+5*np.log10(PLX/100)
for bc in (2.55,2.65,2.75): print('M_K %.2f, BC_K %.2f: log L %.2f'%(MK,bc,(4.74-MK-bc)/2.5))
obs=(4.74-MK-2.65)/2.5
for n in ('Baraffe','Feiden_noB','PARSECv2p0','SPOTS_Fspot_0000','SPOTS_Fspot_0169','SPOTS_Fspot_0339','Feiden_B'):
    f=grid(n);R=[]
    for a in np.arange(25,99.1,1.):
        x=pair(f,a,.87)
        if x: R.append((a,x[4],x))
    A=np.array([r[0] for r in R]);L=np.array([r[1] for r in R]);out=[]
    for o in (obs-.06,obs,obs+.06):
        i=np.argmin(np.abs(L-o));out.append((A[i],R[i][2]) if abs(L[i]-o)<.04 else None)
    print('%-17s'%n,' | '.join('--' if o is None else '%d Myr M %.2f+%.2f R %.2f+%.2f T %.0f/%.0f'%(o[0],o[1][0],o[1][1],o[1][2][0],o[1][3][0],o[1][2][1],o[1][3][1]) for o in out))
