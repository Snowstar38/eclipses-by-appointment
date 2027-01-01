"""The two lists searched: stars of ../outcomes.csv.gz whose eclipse should last over 14 h, and the red giants of ../../faint-giants/wide-giants-pool.csv.gz -> rows.csv in ~/.cache/duet-longlight and ~/.cache/duet-giantlight.
Then, for each of the two (L = the cache), fetch the light (network, 35 min in all, 8 GB):
  cd ../../circumbinary/raw-search; ROWS=$L/rows.csv LIGHT=$L/ python3 light.py plan old; ... plan new; ... run old; ... run new"""
import os,pandas as pd,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../'
C=os.path.expanduser('~/.cache/duet-longlight/');os.makedirs(C,exist_ok=True)
o=pd.read_csv(R+'edge-on/outcomes.csv.gz').drop_duplicates('tic');q=pd.read_csv(R+'edge-on/unseen/orbits.csv.gz').drop_duplicates('source_id')
print(len(o),len(q),o.source_id.isin(q.source_id).sum(),q.solution_type.value_counts().to_dict(),q.omega_sign.value_counts().to_dict())
o=o.merge(q.drop(columns=['solution_type','significance','period','eccentricity','inclination']),on='source_id')
M=1.15;o['R']=np.sqrt(M/(10**o.logg/27400.));o['a']=((M+o.m2_dark)*(o.period/365.25)**2)**(1/3)*215
o['dur']=2*o.R/(2*np.pi*o.a/o.period)*24
k=o[(o.dur>14)].copy();print(len(k),k.outcome.value_counts().to_dict())
r=pd.DataFrame(dict(row_id='Q'+k.tic.astype(str),tic=k.tic,ra_deg=k.ra,dec_deg=k.dec,gaia_g_mag=12.,tess_mag=12.,Puse=1e6,P=np.nan,T0=-5e5,T14=5.,dep=np.nan,dep2=np.nan))
for c in 'source_id period period_error t_periastron_error eccentricity inclination inclination_error significance m2_dark logg pe outcome parallax conj_a_btjd conj_b_btjd omega_sign R a dur catalogued'.split(): r[c]=k[c].values
r.to_csv(C+'rows.csv',index=False)
C=os.path.expanduser('~/.cache/duet-giantlight/');os.makedirs(C,exist_ok=True)
p=pd.read_csv(R+'faint-giants/wide-giants-pool.csv.gz').drop_duplicates('source_id');f=pd.read_csv(R+'faint-giants/wide-giants-found.csv');print(list(f.columns),len(f))
p['found']=p.source_id.isin(f.source_id);p['dur']=p.durA_h
print(len(p),p.found.sum(),p.p.sum(),p[~p.found].p.sum(),(p.dur>14).sum(),p.dur.describe().to_dict())
r=p.assign(row_id='G'+p.source_id.astype(str),tic=0,ra_deg=p.ra,dec_deg=p.dec,gaia_g_mag=p.g,tess_mag=12.,Puse=1e6,P=np.nan,T0=-5e5,T14=5.,dep=np.nan,dep2=np.nan)
r.to_csv(C+'rows.csv',index=False)
