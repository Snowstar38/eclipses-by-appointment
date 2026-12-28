"""Do the orbits' planes line up across the sky, with the Galaxy or with their neighbours?  facing.py uses the tilt i alone; here the orbit's node Omega is read too, so the direction of the orbit's pole on the sky (an axis: Gaia alone cannot tell its two ends) is known.
Needs the house's DR4 orbits in $YARD (yardstick.part*.csv.gz) and their nodes in $NODES (yardstick-nodes.part*.csv.gz).
python3 reviews/duet-findings/orientations/nodes.py > reviews/duet-findings/orientations/nodes-output.txt   (60 s)"""
import os,glob,numpy as np,pandas as pd,healpy as hp
from astropy.coordinates import SkyCoord,BarycentricTrueEcliptic;import astropy.units as u
from scipy.spatial import cKDTree
rd=lambda v,**k:pd.concat([pd.read_csv(f,**k) for f in sorted(glob.glob(os.path.expanduser(os.environ[v])+'/*.gz'))],ignore_index=True)
t=rd('YARD',usecols=['source_id','solution_type','period','inclination','a0_mas','a0_mas_error','parallax','parallax_error','eccentricity']);n=rd('NODES');oc=[c for c in n.columns if 'node' in c and 'err' not in c][0];ie=[c for c in n.columns if 'node' in c and 'err' in c][0];t=t.merge(n[['source_id','solution_type',oc,ie]],on=['source_id','solution_type']);t['snr']=t.a0_mas/t.a0_mas_error;P=t.period
t=t[t.solution_type.isin(['Orbital','AstroSpectroSB1'])&(t.snr>12)&(P>20)&~(P.between(45.5,49)|P.between(88,101)|P.between(325,410))].sort_values('snr').drop_duplicates('source_id',keep='last').reset_index(drop=True)
x=np.array(hp.pix2vec(4096,t.source_id.values//2**35,nest=True)).T;E=np.c_[-x[:,1],x[:,0],0*x[:,0]];E/=np.linalg.norm(E,axis=1)[:,None];N=np.cross(x,E);i=np.radians(t.inclination.values);O=np.radians(t[oc].values);a=np.sin(i)[:,None]*(np.cos(O)[:,None]*E-np.sin(O)[:,None]*N);c=np.cos(i)
# a: the pole's part on the sky, sign unknown; c: along the line of sight, sign known only relative to the sense of turning
print(f'{len(t)} orbits, signal over 12')
g=SkyCoord(0*u.deg,90*u.deg,frame='galactic').icrs.cartesian.xyz.value;ep=SkyCoord(0*u.deg,90*u.deg,frame=BarycentricTrueEcliptic()).icrs.cartesian.xyz.value;W,D,s=t.period.values,1/t.parallax.values,t.snr.values
# the pull of Gaia's scans: a star's scans favour some directions, and orbits that move along them are kept more easily.  C2, S2 = mean cos, sin of twice the scan angle (from ecliptic north) in 3,072 cells of sky
import sys;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import scanlaw as SL
ec=SkyCoord(x[:,0],x[:,1],x[:,2],representation_type='cartesian').transform_to(BarycentricTrueEcliptic(equinox='J2000'));lo,la=ec.lon.deg,ec.lat.deg;cell=hp.ang2pix(16,lo,la,lonlat=True);tt,zz,L=SL.axis();V=np.array([(lambda v:[(v[3]*(v[2]**2-v[1]**2)).sum()/v[3].sum(),(v[3]*2*v[1]*v[2]).sum()/v[3].sum()])(SL.visits(np.array(hp.pix2vec(16,h)),tt,zz,L)) for h in range(3072)])
EE=np.cross(ep,x);EE/=np.linalg.norm(EE,axis=1)[:,None];NE=np.cross(x,EE);a2=(a**2).sum(1);pe,pn=(a*EE).sum(1),(a*NE).sum(1);y2=np.c_[pn**2-pe**2,2*pn*pe]   # |a|^2 (cos, sin) of twice the pole's angle from ecliptic north
lb=np.digitize(np.sin(np.radians(la)),np.linspace(-1,1,41))
def clean(k):
    Y=y2[k].copy();F=V[cell[k]];l=lb[k]
    for b in np.unique(l):   # in each belt of ecliptic latitude: a constant, and a pull along and across the favoured direction
        q=l==b;f=F[q];w=a2[k][q]
        for o in(0,1): M=np.c_[w,w*f[:,0],w*f[:,1]];Y[q,o]-=M@np.linalg.lstsq(M,Y[q,o],rcond=None)[0]
    return Y
def al(q,k,Y): X=x[k];e,n=EE[k]@q,NE[k]@q;return ((n*n-e*e)*Y[:,0]+2*n*e*Y[:,1])/2,e*e+n*n
z0=(g@ep);b0=g-z0*ep;b0/=np.linalg.norm(b0);b1=np.cross(ep,b0);se,ce=z0,(1-z0*z0)**.5
print('planes against the Galaxy\'s: strength in 1e-4 (all orbits in its plane = 10,000), and in brackets the mean, scatter and largest over 17 other axes at the same angle to the ecliptic\'s pole; as measured | with a constant and the scans\' pull taken out in each belt of ecliptic latitude')
mask={'all':s>0,'signal 12-25':s<25,'signal 25-60':(s>25)&(s<60),'signal > 60':s>60,'P 100-325 d':(W>100)&(W<325),'P 410-1500 d':(W>410)&(W<1500),'within 300 pc':D<.3,'300-700 pc':(D>.3)&(D<.7),'beyond 700 pc':D>.7}
for nme,k in mask.items():
    o=[]
    for Y in(y2[k],clean(k)):
        R=[]
        for an in np.radians(np.arange(0,360,20)):
            v,w=al(se*ep+ce*(np.cos(an)*b0+np.sin(an)*b1),k,Y);den=(w*w).sum()*.5;R.append((v*w).sum()/den*1e4);er=np.sqrt((v*v*w*w).sum())/den*1e4 if an==0 else er
        o.append(f'{R[0]:+.0f}+-{er:.0f} ({np.mean(R[1:]):+.0f}, {np.std(R[1:]):.0f}, {max(map(abs,R[1:])):.0f})')
    print(f'  {nme:16s}{k.sum():8d}  '+' | '.join(o))
# neighbours: cos 2(angle between the poles on the sky), weights 1; control: neighbours on the sky at other distances
A=np.arctan2((a*E).sum(1),(a*N).sum(1));d=1000*D;ed=d*t.parallax_error.values/t.parallax.values;k=(d<1000)&(ed/d<.02);X,A2,d,ed,Em,Nm=x[k],A[k],d[k],ed[k],E[k],N[k];T=cKDTree(X);bins=[.1,.3,1,3,10];S={h:[0,0,0,0] for h in range(1,5)};print(len(X),'orbits within 1 kpc; neighbours by separation on the sky: mean cos 2(angle between poles on the sky), and the same for stars as near on the sky at other distances')
q=np.digitize(d,np.arange(0,1050,50))
for v in np.unique(q):
    i0=np.where(q==v)[0];M=cKDTree(X[i0]).sparse_distance_matrix(T,min(bins[-1]/max(d[i0].min(),20),.6),output_type='coo_matrix');I,J=i0[M.row],M.col;r=M.data*d[I];ok=(r>=bins[0])&(r<bins[-1])&(I!=J);I,J,r=I[ok],J[ok],r[ok];dd=abs(d[I]-d[J]);near=(dd<3*np.hypot(ed[I],ed[J]))&(dd<20);far=dd>60
    # transport of I's axis to J by the small-angle turn of the meridians
    ax=a[k][I]/np.linalg.norm(a[k][I],axis=1)[:,None];ax=ax-(ax*X[J]).sum(1)[:,None]*X[J];th=np.arctan2((ax*Em[J]).sum(1),(ax*Nm[J]).sum(1));cs=np.cos(2*(th-A2[J]));h=np.digitize(r,bins)
    for m in range(1,5):
        for o,w in((0,near),(2,far)): f=w&(h==m);S[m][o]+=f.sum()/2;S[m][o+1]+=cs[f].sum()/2
for m in range(1,5): n1,c1,n2,c2=S[m];print(f'  {bins[m-1]}-{bins[m]} pc: {n1:.0f} pairs {c1/n1:+.4f}+-{(.5/n1)**.5:.4f}; other distances {n2:.0f} pairs {c2/n2:+.4f}+-{(.5/n2)**.5:.4f}')
