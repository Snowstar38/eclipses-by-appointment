"""The giants south of -28 that Gaia tilts far enough to eclipse (2,260 of 38,985) -> ~/.cache/duet-southgiant/rows.csv.  The export has no period errors: they are guessed from those of the northern giants.
TILTS=tilts_dr4_south.part1of1.csv.gz NORTHTILTS=tilts_dr4_bright.part1of1.csv.gz GIANTS=giants_dr4_bright.csv python3 south_rows.py     (south_places.py first)
Then, L being the cache: cd ../../circumbinary/raw-search; ROWS=$L/rows.csv LIGHT=$L/ python3 light.py plan new; ... plan old; ... run new; ... run old   (8 min)
  MINE=$L/ ALSO=/none/ WIN=8,12,16,24,36,54,80,120 python3 longfit.py lc N0.csv; ... lc1 N1.csv; south_pick.py; bright_sheet.py look.csv sh; south_verdicts.py; store.py with eclfit.py, place.py, clock.py, second.py; south_table.py"""
import os,pandas as pd,numpy as np
C=os.path.expanduser('~/.cache/duet-southgiant/');os.makedirs(C,exist_ok=True)
p=pd.read_csv('pos.csv').drop_duplicates('source_id').rename(columns={'parallax':'plx3'});s=pd.read_csv(os.environ['TILTS']).sort_values('period').drop_duplicates('source_id');g=s.merge(p,on='source_id');print(len(g))
g['m_g']=g.phot_g_mean_mag+5*np.log10(g.parallax/100);g['R']=10**(np.interp(np.clip(g.bp_rp,.9,2.0),[1,1.2,1.4,1.6,1.8,2.0],[.96,1.067,1.109,1.117,1.136,1.152])-g.m_g/5)
M1=1.5;si=np.sin(np.radians(g.inclination));f=1.0361e-7*g.semi_amplitude_primary**3*g.period*(1-g.eccentricity**2)**1.5/si**3;m2=np.full(len(g),1.)
for _ in range(80): m2=np.clip((f*(M1+m2)**2)**(1/3),.02,20)
g['m2']=m2;g['a']=4.208*g.period**(2/3)*(M1+m2)**(1/3);R2=np.where(m2<1,m2**.9,m2**.75);rng=np.random.default_rng(1)
ci=np.cos(np.radians(g.inclination.values[:,None]+g.inclination_error.values[:,None]*rng.normal(size=(1,4000))));r=g.a.values[:,None]*(1-g.eccentricity.values[:,None]**2)*abs(ci);e=g.eccentricity.values;lim=(g.R*1.1+R2).values
# either conjunction, omega unknown: averaged over omega
w=rng.uniform(0,2*np.pi,4000);g['p']=[(r[i]/(1+e[i]*np.sin(w))<lim[i]).mean() for i in range(len(g))]
MT=lambda m:np.interp(m,[.1,.2,.3,.5,.7,.85,1.,1.2,1.5,2,3],[13,11,9.9,8.1,6.4,5.2,4.2,3.5,2.6,1.3,0]);MTg=g.m_g-(.35+.495*np.clip(g.bp_rp-.7,0,2))
g['d']=np.maximum((R2/g.R)**2*1.3,10**(-.4*(MT(m2)-MTg)));g['dur']=2*g.R/(2*np.pi*g.a/g.period)*24*.8
k=g[(g.d>.003)&(g.p>.05)&(g.R>1.3)&(g.R<80)];print(len(k),'giants asked; tilts foretell',k.p.sum().round(),'eclipsing orbits; G',k.phot_g_mean_mag.describe().round(1).to_dict(),'P',k.period.describe().round(0).to_dict(),'dec?',k.dec.min(),k.dec.max())
print('p>.5',(k.p>.5).sum(),'p>.9',(k.p>.9).sum(),k.ruwe.describe().round(2).to_dict())
k=k.rename(columns={'semi_amplitude_primary':'k1'});k.assign(row_id='G'+k.source_id.astype(str),tic=0,ra_deg=k.ra,dec_deg=k.dec,g=k.phot_g_mean_mag,gaia_g_mag=k.phot_g_mean_mag,tess_mag=12.,Puse=1e6,P=np.nan,T0=-5e5,T14=5.,dep=np.nan,dep2=np.nan,R1=k.R,M2=k.m2,durA_h=k.dur).to_csv(C+'rows.csv',index=False)
import pandas as pd,numpy as np,os
n=pd.read_csv(os.environ['GIANTS'],low_memory=False);b=pd.read_csv(os.environ['NORTHTILTS']);m=n[n.solution_type=='AstroSpectroSB1'].drop_duplicates('source_id')[['source_id','period_error']].merge(b.drop_duplicates('source_id'),on='source_id')
X=lambda d:np.c_[np.ones(len(d)),np.log(d.period),np.log(d.period)**2,np.log(d.k1e/d.k1),np.log(d.semi_major_axis_error/d.semi_major_axis),np.log(d.eccentricity_error)]
m=m.rename(columns={'semi_amplitude_primary':'k1','semi_amplitude_primary_error':'k1e'});y=np.log(m.period_error/m.period);ok=np.isfinite(X(m)).all(1)&np.isfinite(y);c=np.linalg.lstsq(X(m)[ok],y[ok],rcond=None)[0];r=y[ok]-X(m)[ok]@c;print('scatter of the guess (ln)',r.std(),c.round(2))
C=os.path.expanduser('~/.cache/duet-southgiant/rows.csv');q=pd.read_csv(C);q['k1e']=q.semi_amplitude_primary_error;z=X(q);z[~np.isfinite(z)]=-3;q['period_error']=1.3*q.period*np.exp(z@c);q['k1_error']=q.k1e;print((q.period_error/q.period).describe());q.to_csv(C,index=False)
