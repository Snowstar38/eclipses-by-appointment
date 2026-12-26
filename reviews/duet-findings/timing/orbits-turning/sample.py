"""Rows for fit_ecc.py: eclipse period 2.5-45 d, T < 13.6, an ephemeris in the house's tables, a second eclipse tabled over 1.5 ppt (or none tabled and a primary over 10 ppt or of unknown depth),
and no second eclipse timed near half phase by light-travel/fit.py.  Run from the repository root:  python3 reviews/duet-findings/timing/orbits-turning/sample.py"""
import pandas as pd,numpy as np,re
import os;H=os.path.dirname(os.path.abspath(__file__))+'/';R=H+'../../../../';D=R+'reviews/duet-findings/'
C=pd.read_csv(R+'catalogue/systems-table.csv',low_memory=False).set_index('row_id')
num=lambda s:float(np.mean([float(x) for x in re.findall(r'\d+\.?\d*',str(s))[:2]])) if re.search(r'\d',str(s)) else np.nan
s=pd.read_csv(D+'masses/inverted/sides.csv').drop_duplicates('row_id').set_index('row_id');b=pd.read_csv(D+'masses/beaming/sweep-all.csv').drop_duplicates('row_id').set_index('row_id')
o=pd.DataFrame(index=C.index);o['tic']=C.tic;o['tmag']=C.tess_mag.fillna(C.gaia_g_mag-.4);o['ra']=C.ra_deg;o['dec']=C.dec_deg
o['P']=s.P.reindex(o.index).fillna(b.P.reindex(o.index));o['T0']=s['T0'].reindex(o.index).fillna(b['T0'].reindex(o.index))
o['d1']=C.primary_depth_ppt.map(num);o['d2']=C.secondary_depth_ppt.map(num);o['T14']=C.primary_duration_h.map(num);o['orb']=C.gaia_orbit_type;o['K1']=C.gaia_K1_kms;o['e']=C.gaia_eccentricity;o['side']=s.side.reindex(o.index)
q=o[o.P.between(2.5,45)&(o.tmag<13.6)&o["T0"].notna()&((o.d2>1.5)|(o.d2.isna()&((o.d1>10)|o.d1.isna())))&~o.index.isin(pd.read_csv(H+'../light-travel/sectors.csv').row_id)]
print(len(q),'rows');q.round(6).to_csv(H+'sample.csv',lineterminator='\n')
