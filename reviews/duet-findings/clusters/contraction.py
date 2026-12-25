"""(R1+R2)/Mtot^(1/3) of the cluster pairs, which the eclipses give without any mass, against the models for equal pairs at each cluster's age.   Run: python3 contraction.py <ysoisochrone/data>  (writes contraction.svg)"""
import sys,os,numpy as np,scipy.io,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from scipy.interpolate import RegularGridInterpolator as RG
D=sys.argv[1];H=os.path.dirname(os.path.abspath(__file__))
def grid(n):
    d=scipy.io.loadmat(f'{D}/{n}_AgeMassGrid_YSO_builtin_matrix.mat');A,M,X=d['log_age'].squeeze(),d['mass'].squeeze(),d['logt_logl'];T,L=(RG((A,M),X[...,i],bounds_error=False) for i in(0,1))
    return lambda m,a:2*10**(float(L((np.log10(a*1e6),m)))/2)*(5772/10**float(T((np.log10(a*1e6),m))))**2/(2*m)**(1/3)
O=[('R1042, NGC 1980',7,1.67,2.36,2.05,(8,8)),('TIC 458123688, UPK 640',21,1.41,1.53,1.49,(8,8)),('TIC 157459952, UBC 7',32,1.05,1.10,1.075,(-6,-22)),('R1084, NGC 2451A',53,1.05,1.10,1.09,(8,10)),('TIC 26017840, Pleiades',130,.75,.79,.77,(0,-24)),('TIC 456941299, Hyades',787,.85,.95,.90,(-2,14))]
G={n:grid(n) for n in('Baraffe','PARSECv2p0','SPOTS_Fspot_0169')}
for nm,a,lo,hi,b,xy in O:
    print('%-24s %4d Myr measured %.2f (%.2f-%.2f)'%(nm,a,b,lo,hi),' '.join('| %s '%n.replace('v2p0','')+' '.join('%.1f:%.2f'%(m,G[n](m,min(a,498) if n=='Baraffe' else a)) for m in(.25,.3,.4,.5,.6,.8)) for n in G))
f,x=plt.subplots(figsize=(7,4.3));A=np.geomspace(3,498,150)
for m,c in((.25,'#c7522a'),(.4,'#e5a052'),(.6,'#5b9aa0'),(.8,'#3a5a78')): x.plot(A,[G['Baraffe'](m,a) for a in A],color=c,lw=1.6,label=f'model, two stars of {m} M☉')
for nm,a,lo,hi,b,xy in O:
    x.errorbar(a,b,[[b-lo],[hi-b]],fmt='o',color='k',ms=6,capsize=3);x.annotate(nm,(a,b),textcoords='offset points',xytext=xy,ha='left' if xy[0]==8 else 'center',fontsize=8.5)
x.set_xscale('log');x.set_xlim(3,1500);x.set_ylim(.45,2.9);x.set_xlabel('age of the cluster (Myr)');x.set_ylabel('(R₁+R₂) / (M₁+M₂)$^{1/3}$, solar units');x.legend(frameon=False,fontsize=8.5);[x.spines[s].set_visible(False) for s in('top','right')];f.tight_layout();f.savefig(os.path.join(H,'contraction.svg'));f.savefig(os.path.expanduser('~/work/s/contraction.png'),dpi=130)
