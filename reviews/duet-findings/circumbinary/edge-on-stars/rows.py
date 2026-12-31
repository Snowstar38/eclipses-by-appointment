"""The eclipsing stars of ../../edge-on/ that the catalogue does not hold, as a list for ../raw-search/ -> ~/.cache/duet-edgelight/rows.csv.   python3 rows.py"""
import os,pandas as pd,numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/';C=os.path.expanduser('~/.cache/duet-edgelight/');os.makedirs(C,exist_ok=True)
e=pd.read_csv(H+'../../edge-on/eclipsers.csv');c=pd.read_csv(H+'../../../../catalogue/systems-table.csv',usecols=['tic','eclipse_period_d'],low_memory=False)
p=pd.read_csv(H+'../../edge-on/second-looks-periods.csv').set_index('tic');b=set(pd.read_csv(H+'../../edge-on/false-singles.csv').tic)
f=pd.read_csv(H+'../../edge-on/recheck.csv').set_index('tic')
e=e[~e.tic.isin(c.tic)&~e.tic.isin(b)&(e.place!='off the star')]
P=e.P.copy();T=e.epoch_btjd.copy()
for d,k in((p,'epoch'),(f,'epoch_btjd')):
    i=e.tic.isin(d.index);P[i]=e.tic[i].map(d.P);T[i]=e.tic[i].map(d[k])
u=P.isna();P[u]=e.gaia_period[u]                    # one eclipse seen: Gaia's own period
o=pd.DataFrame(dict(row_id='T'+e.tic.astype(str),tic=e.tic,ra_deg=e.ra,dec_deg=e.dec,gaia_g_mag=e.g,tess_mag=e.g-.5,Puse=P,P=P,T0=T,T14=e.hours,dep=e.depth*1e3,dep2=e.second_depth*1e3,ph2=e.second_phase,gaia_orbit_period_d=e.gaia_period,kind=e.kind,known_period=~u))
o.to_csv(C+'rows.csv',index=False);print(len(o),'stars',int((~u).sum()),'with a period')
