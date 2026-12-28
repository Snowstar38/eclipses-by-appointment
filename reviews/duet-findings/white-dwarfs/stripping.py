"""Where theory leaves a stripped giant: the period at which a star whose envelope is all but gone (0.02 Msun of it left) just fills its Roche lobe beside a star of 1.1 Msun, against the weight of the core it leaves.
Radii and cores of single giants from Hurley, Pols & Tout (2000) as shipped in COSMIC (pip install cosmic-popsynth), R taken to M^-0.28 at a given core.  python3 reviews/duet-findings/white-dwarfs/stripping.py > .../stripping-output.txt   (5 s, writes stripping.csv)"""
import sys,os,warnings;warnings.filterwarnings('ignore');H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H+'../old-stars');import tracks,numpy as np,pandas as pd
def line(M,Z,ma=1.1):
    from cosmic.sample.initialbinarytable import InitialBinaryTable;from cosmic.evolve import Evolve
    b=InitialBinaryTable.InitialBinaries(m1=[M],m2=[.09],porb=[1e7],ecc=[0.],tphysf=[13800.],kstar1=[1],kstar2=[0],metallicity=[Z]);d=Evolve.evolve(initialbinarytable=b,BSEDict=dict(tracks.B,neta=.001,pts1=.0005,pts2=.001,pts3=.002),dtp=0.,nproc=1)[1];o={}
    for k,n in((3,'first giant branch'),(5,'early second branch'),(6,'thermal pulses')):
        g=d[d.kstar_1==k]
        if len(g)>2: mc=(g.massc_he_layer_1+g.massc_co_layer_1).values;R=g.rad_1.values*(g.mass_1.values/(mc+.02))**.28;q=(mc+.02)/ma;a=R/(.49*q**(2/3)/(.6*q**(2/3)+np.log(1+q**(1/3))));o[n]=(.1159*np.sqrt(a**3/(mc+.02+ma)),mc)
    return o
if __name__=='__main__':
    O=[]
    for Z in(.0024,.008,.014):
        for M in(1.0,1.2,1.5):
            o=line(M,Z);p,m=o['first giant branch'];print(f'[M/H] {np.log10(Z/.014):+.2f}  star of {M}: helium core at 450, 600, 800 d',np.interp([450,600,800],p,m).round(3).tolist(),f'; the branch ends at {p[-1]:.0f} d, {m[-1]:.3f} Msun')
            for n in list(o)[1:]:
                p,m=o[n];k=np.maximum.accumulate(p)==p;print(f'      {n:20s} {p[k][0]:.0f}-{p[k][-1]:.0f} d, {m[k][0]:.3f}-{m[k][-1]:.3f} Msun')
            for n,(p,m) in o.items(): k=np.maximum.accumulate(p)==p;j=np.unique(np.linspace(0,k.sum()-1,200).astype(int));O+=[(Z,M,n,round(x,1),round(y,4)) for x,y in zip(p[k][j],m[k][j])]
    pd.DataFrame(O,columns='Z star branch period core'.split()).to_csv(H+'stripping.csv',index=False,lineterminator='\n')
