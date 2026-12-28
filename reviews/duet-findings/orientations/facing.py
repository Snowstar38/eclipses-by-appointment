"""Do binaries' orbits face or turn any way in particular: with the Galaxy, with their neighbours, with their cluster?
Needs the house's export of DR4's orbits in $YARD (yardstick.part*.csv.gz) and, for clusters, a checkout of github.com/ucc23/ucc in $UCC.  cos i = -(pole of the orbit).(direction to the star), so its mean over the sky gives the mean pole; cos^2 i gives the planes.
Periods in the holes of holes.py are left out.  python3 reviews/duet-findings/orientations/facing.py galaxy | neighbours | clusters"""
import os,sys,glob,numpy as np,pandas as pd,healpy as hp
from astropy.coordinates import SkyCoord,Galactic,BarycentricTrueEcliptic
import astropy.units as u
H=os.path.dirname(os.path.abspath(__file__))+'/'
def load(smin=10):
    t=pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.expanduser(os.environ['YARD'])+'/*.gz'))],ignore_index=True);t['snr']=t.a0_mas/t.a0_mas_error;P=t.period
    t=t[t.solution_type.isin(['Orbital','AstroSpectroSB1'])&(t.snr>smin)&(P>20)&~(P.between(45.5,49)|P.between(88,101)|P.between(325,410))].sort_values('snr').drop_duplicates('source_id',keep='last').reset_index(drop=True)
    x=np.array(hp.pix2vec(4096,t.source_id.values//2**35,nest=True)).T;return t,x,np.cos(np.radians(t.inclination.values))
def galaxy():
    t,x,c=load();g=SkyCoord(x[:,0],x[:,1],x[:,2],representation_type='cartesian').galactic.cartesian.xyz.value.T;ep=SkyCoord(0*u.deg,90*u.deg,frame=BarycentricTrueEcliptic()).galactic.cartesian.xyz.value;snr,P,d=t.snr.values,t.period.values,1/t.parallax.values;m1=t.m1.values
    print('mean pole of the orbits toward the Galaxy\'s centre, its rotation, its north pole, in 1e-4 (1 = every orbit turns alike; the Galaxy itself is 0, 0, -1)')
    C={'all':snr>0,'signal over 20':snr>20,'within 300 pc':d<.3,'300-800 pc':(d>.3)&(d<.8),'beyond 800 pc':d>.8,'P < 300 d':P<300,'P > 1000 d':P>1000,'star > 1.3 Msun':m1>1.3,'star < 0.95 Msun':m1<.95}
    for n,k in C.items():
        A=np.c_[np.ones(k.sum()),g[k]];I=np.linalg.inv(A.T@A);b=-(I@(A.T@c[k]))[1:]*3;e=3*(c[k].std()*np.diag(I)[1:]**.5);print(f'  {n:18s}{k.sum():8d} ',' '.join(f'{p*1e4:+5.0f}+-{q*1e4:.0f}' for p,q in zip(b/3,e/3)))
    print('planes: the part of cos^2 i that follows P2 of the angle from the Galactic pole, in 1e-4 (all orbits in the Galaxy\'s plane = 6667), after a free trend with ecliptic latitude in 40 bins; and the same about 17 other axes at the pole\'s own ecliptic latitude')
    m=g@ep;eb=np.digitize(m,np.linspace(-1,1,41));y=pd.Series(c**2);y=y-y.groupby([np.digitize(np.log(snr),np.log([12,15,20,30,50,100])),np.digitize(P,[100,200,300,600,1000,1500,2500])]).transform('mean')
    z0=np.array([0,0,1.]);a=z0-(z0@ep)*ep;a/=np.linalg.norm(a);b=np.cross(ep,a);sb=ep[2];cb=(1-sb*sb)**.5
    for n,k in {'100-1500 d':(P>100)&(P<1500),'  over 20':(P>100)&(P<1500)&(snr>20),'  100-325 d':(P>100)&(P<325),'  410-1500 d':(P>410)&(P<1500),'  within 400 pc':(P>100)&(P<1500)&(d<.4),'  beyond 800 pc':(P>100)&(P<1500)&(d>.8)}.items():
        v=y[k]-y[k].groupby(eb[k]).transform('mean');R=[]
        for an in np.radians(np.arange(0,360,20)):
            q=pd.Series(1.5*(g[k]@(sb*ep+cb*(np.cos(an)*a+np.sin(an)*b)))**2-.5,index=v.index);q=q-q.groupby(eb[k]).transform('mean');R.append((q*v).sum()/(q*q).sum()*1e4)
            if an==0: er=v.std()/(q*q).sum()**.5*1e4
        print(f'  {n:18s}{k.sum():8d}  {R[0]:+.0f}+-{er:.0f}   others: rms {np.std(R[1:]):.0f}, largest {max(map(abs,R[1:])):.0f}')
def neighbours():
    from scipy.spatial import cKDTree
    t,x,c=load();k=((t.parallax/t.parallax_error>50)&(t.parallax>1)).values;x,c=x[k],c[k];d=1000/t.parallax.values[k];ed=d*(t.parallax_error/t.parallax).values[k];c=c-c.mean();q2=c**2-(c**2).mean();E=np.r_[.1,.3,1,3,10];print(len(c),'orbits within 1 kpc; pairs by separation on the sky, distances alike to 3 sigma and 20 pc');O=[]
    T=cKDTree(x);b=np.digitize(d,np.arange(0,1050,50))
    for s in np.unique(b):
        i0=np.where(b==s)[0];M=cKDTree(x[i0]).sparse_distance_matrix(T,min(E[-1]/max(d[i0].min(),20),1.),output_type='coo_matrix');i,j=i0[M.row],M.col;r=M.data*(d[i]+d[j])/2;dd=abs(d[i]-d[j]);g=(i<j)&(dd<3*np.hypot(ed[i],ed[j]))&(dd<20)&(r<E[-1])&(r>=E[0]);i,j,h=i[g],j[g],np.digitize(r[g],E)
        O.append(pd.DataFrame(dict(h=h,a=c[i]*c[j],q=q2[i]*q2[j],same=c[i]*c[j]>0)).groupby('h').agg(n=('a','size'),a=('a','sum'),q=('q','sum'),same=('same','sum')))
    O=pd.concat(O).groupby(level=0).sum();v,w=(c**2).mean(),(q2**2).mean()
    for h,r in O.iterrows(): n=r.n;print(f'  {E[h-1]:4}-{E[h]:<4} pc {n:8.0f} pairs, same sense {r.same/n:.4f}+-{.5/n**.5:.4f}, mean cosine between poles {3*r.a/n:+.4f}+-{3*v/n**.5:.4f}, planes {r.q/n/w:+.4f}+-{1/n**.5:.4f}')
def clusters():
    U=os.path.expanduser(os.environ['UCC'])+'/assets';M=pd.concat([pd.read_csv(f,dtype={'Source':str},usecols=['name','Source','probs']) for f in glob.glob(U+'/members/*.gz')]);C=pd.read_csv(glob.glob(U+'/clusters_*.csv.gz')[0]);C['name']=C.fnames.str.split(';').str[0]
    t,_,_=load(5);M=M[M.Source.str.isdigit().fillna(False)&(M.probs>.5)];M['source_id']=M.Source.astype('int64');j=M.merge(t,on='source_id').merge(C[['name','UTI','age','dist_plx_pc']],on='name');j=j[j.UTI>.5].sort_values('UTI',ascending=False).drop_duplicates('source_id').reset_index(drop=True);c=np.cos(np.radians(j.inclination.values));n,_=pd.factorize(j.name);print(len(j),'orbits in',n.max()+1,'clusters')
    def stat(c,n):
        q=c*c-(c*c).mean();k=np.bincount(n);w=np.where(k>1,1/np.maximum(k-1,1),0);f=lambda y:((np.bincount(n,y)**2-np.bincount(n,y*y))/2*w).sum()/((k*(k-1)/2)*w).sum();return 3*f(c),f(q)/q.var()
    for lab,k in (('all',j.age>0),('under 200 Myr',j.age<200)):
        k=k.values;m,_=pd.factorize(n[k]);r=np.random.default_rng(0);S=np.array([stat(r.permutation(c[k]),m) for _ in range(1000)]).std(0);s=stat(c[k],m);print(f'  {lab}: {k.sum()} orbits, mean cosine between poles {s[0]:+.3f}+-{S[0]:.3f}, planes {s[1]:+.3f}+-{S[1]:.3f} (errors from shuffled members)')
    g=pd.DataFrame(dict(n=j.name,c=c)).groupby('n').c.agg(['size','sum']);g=g[g['size']>=8];z=(g['sum']/(g['size']*(c*c).mean())**.5);print(f'  {len(g)} clusters with eight or more: scatter of their mean cos i over chance {z.std():.2f}, largest {z.abs().max():.1f} sigma ({z.abs().idxmax()})')
    j[['name','source_id','period','eccentricity','inclination','snr','age','dist_plx_pc']].round(3).to_csv(H+'cluster-orbits.csv',index=False)
if __name__=='__main__': globals()[sys.argv[1]]()
