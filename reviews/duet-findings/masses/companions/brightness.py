"""What the companions' radii in wide-companions.csv depend on besides period: how they were weighed, the host's brightness, and QLP's depths against TESS-SPOC's (ffi-pixels/qlp-depths-against-spoc.csv).
python3 reviews/duet-findings/masses/companions/brightness.py > .../brightness-output.txt   (10 s)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,H)
import numpy as np,pandas as pd,relation as L
a=pd.read_csv(H+'wide-companions.csv');q=a[(abs(a.dR)<.3)&a.gaia_g_mag.notna()].copy();q['sky_']=q.sky.astype(float);me=lambda x:'%.3f +- %.3f (%d)'%(x.median(),1.25*x.std()/max(len(x),1)**.5,len(x))
def R(z,n,*x):
    D={'P':('log P',np.log10(z.P.values/10)),'M2':('M2',(z.M2.values-.4)/.1),'G':('G',z.gaia_g_mag.values-12),'sky':('sky',z.sky_.values),'Kf':('K error/.05',z.Kf.values/.05-1)};print(' '+n,end='');L.reg(z,'dR',[D[i] for i in x],.05)
v=q[~q.sky];z=q[q.P.between(20,60)]
print('excess radius at 20-60 d: velocities',me(z.dR[~z.sky]),', sky',me(z.dR[z.sky]),'; beyond 60 d: velocities',me(q.dR[(q.P>60)&~q.sky]),', sky',me(q.dR[(q.P>60)&q.sky]))
R(v,'velocities','P');R(v,'velocities','P','G');R(v,'velocities','P','G','Kf','M2');R(q,'all','P','G','sky');R(q[q.sky],'sky','P','G')
for lo,hi in((0,10),(10,11),(11,12),(12,13),(13,15)): u=v[v.gaia_g_mag.between(lo,hi)];print(f'  velocities, G {lo}-{hi}: {me(u.dR)}')
s=pd.read_csv(H+'wide-sample.csv').drop_duplicates('row_id');d=s[s.row_id.str[0].ne('T')&s.K_sky.notna()&(s.sky_err<.1)&(s.K_err/s.K<.05)];print('K1 from the sky over K1 from velocities, both good:',me(d.K_sky/d.K))
z=pd.read_csv(H+'../../ffi-pixels/qlp-depths-against-spoc.csv');z=z[(z.pdc>8*z.pdc_e)&(z.qlp>8*z.qlp_e)];q['r']=q.row_id.map((z.qlp/z.pdc).groupby(z.row_id).median());u=q[q.r.between(.8,1.2)].copy();u['dR']=(1+u.dR)/np.sqrt(u.r)-1;print('with each depth put on TESS-SPOC\'s scale: velocities',me(u.dR[~u.sky]),', sky',me(u.dR[u.sky]))
w=u[~u.sky];R(w,'velocities, corrected','P');R(w,'velocities, corrected','P','G');R(u,'all, corrected','P','G','sky')
