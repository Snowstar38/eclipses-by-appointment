"""What pairs at a given age have R1042's (R1+R2)/Mtot^(1/3) (1.8-2.4, r1042-output.txt), and how bright are they?   Run: python3 r1042_age.py <path to ysoisochrone/data>"""
import sys,numpy as np,scipy.io
from scipy.interpolate import RegularGridInterpolator as RG
D=sys.argv[1]
for n in ('Baraffe','PARSECv2p0','Feiden_B'):
    d=scipy.io.loadmat(f'{D}/{n}_AgeMassGrid_YSO_builtin_matrix.mat');A,M,X=d['log_age'].squeeze(),d['mass'].squeeze(),d['logt_logl'];T,L=(RG((A,M),X[...,i],bounds_error=False) for i in(0,1))
    for a in (3,5,7,10,15,30,300):
        o=[]
        for m in (.6,.8,1.,1.2,1.4):
            r=[];l=[];t=[]
            for q in (1,.9): y=np.log10(a*1e6);tt,ll=float(T((y,min(q*m,M.max())))),float(L((y,min(q*m,M.max()))));r.append(10**(ll/2)*(5772/10**tt)**2);l.append(10**ll);t.append(10**tt)
            o.append('%.1f: %.2f logL %+.2f T %.0f'%(m,sum(r)/(1.9*m)**(1/3),np.log10(sum(l)),t[0]))
        print('%-11s %3d Myr | '%(n,a)+' | '.join(o))
