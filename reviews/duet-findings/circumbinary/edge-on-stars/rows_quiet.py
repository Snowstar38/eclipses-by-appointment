"""The stars of ../../edge-on/outcomes.csv.gz that show no eclipse on Gaia's period and stand in no list of eclipsers here, as a list for ../raw-search/ -> ~/.cache/duet-quietlight/rows.csv.   python3 rows_quiet.py   (after places.py)"""
import os,pandas as pd,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-quietlight/');os.makedirs(C,exist_ok=True)
o=pd.read_csv(H+'../../edge-on/outcomes.csv.gz');p=pd.read_csv(os.path.expanduser('~/.cache/duet-edgelight/places.csv')).set_index('tic');print(o.outcome.value_counts().to_dict(),'catalogued',int(o.catalogued.sum()))
e=set(pd.read_csv(H+'../../edge-on/eclipsers.csv').tic)|set(pd.read_csv(H+'../../../../catalogue/systems-table.csv',usecols=['tic'],low_memory=False).tic)
o=o[~o.tic.isin(e)&~o.catalogued].drop_duplicates('tic');o=o[o.tic.map(p.sector)>0]
r=pd.DataFrame(dict(row_id='Q'+o.tic.astype(str),tic=o.tic,ra_deg=o.tic.map(p.ra),dec_deg=o.tic.map(p.dec),gaia_g_mag=o.tic.map(p.tmag)+.5,tess_mag=o.tic.map(p.tmag),Puse=1e6,P=np.nan,T0=-5e5,T14=5.,dep=np.nan,dep2=np.nan,gaia_orbit_period_d=o.period,ecc=o.eccentricity,inclination=o.inclination,significance=o.significance,m2_dark=o.m2_dark,logg=o.logg,pe=o.pe,outcome=o.outcome))   # no clock: nothing is cut or folded
r.to_csv(C+'rows.csv',index=False);print(len(r),r.outcome.value_counts().to_dict(),r.tess_mag.describe().round(1).to_dict())
