"""The sample of giants.py: catalogue rows with an eclipse period of 12-80 d, a Gaia SB1-family orbit of e < 0.15 and a clock, with their Gaia DR3 rows (parallel reads from MAST's bucket, a few min).
Run from the repository root:  python3 reviews/duet-findings/masses/giants/sample.py   (writes sample.csv; needs numpy pandas pyarrow astropy)"""
import os,sys,numpy as np,pandas as pd
H=os.path.dirname(os.path.abspath(__file__));D=os.path.join(H,'..','..');sys.path[:0]=[os.path.join(D,'second-eclipsers'),os.path.join(D,'long-orbits')]
import search as S,gaia_rows as G
c=pd.read_csv(os.path.join(D,'..','..','catalogue','systems-table.csv'),low_memory=False);E=S.ephem()
c=c[c.eclipse_period_d.between(12,80)&(c.gaia_eccentricity<.15)&c.gaia_K1_kms.notna()&c.gaia_dr3_source_id.notna()&c.tic.isin(E)&~c.gaia_orbit_type.astype(str).str.contains('SB2')].copy()
c['P']=[E[t][0] for t in c.tic];c['T0']=[E[t][1] for t in c.tic];c['ps']=[E[t][3] for t in c.tic]
c['dur']=[E[t][2] for t in c.tic];c['dur']=c.dur.fillna(c.primary_duration_h.astype(str).str.extract(r'([\d.]+)')[0].astype(float))
c=c[(c.P/c.eclipse_period_d-1).abs()<.01].rename(columns=dict(gaia_orbit_period_d='Pg',gaia_eccentricity='e',gaia_K1_kms='K1',gaia_orbit_type='orbit',primary_depth_ppt='d1',secondary_depth_ppt='d2'))
g=G.fetch(list(c.gaia_dr3_source_id.astype('int64')),32).drop(columns=['ra','dec'])
o=c[['row_id','tic','gaia_dr3_source_id','ra_deg','dec_deg','tess_mag','P','T0','ps','dur','d1','d2','Pg','e','K1','orbit']].merge(g,left_on='gaia_dr3_source_id',right_on='source_id',how='left').drop(columns='source_id')
o.to_csv(os.path.join(H,'sample.csv'),index=False);print(len(o),o.parallax.notna().sum())
