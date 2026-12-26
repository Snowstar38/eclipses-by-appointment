"""Parallax and colour of the rows on the X-ray sky: Gaia DR3 values from old-stars/kinematics.csv, else the TIC's (HATS copy on MAST's bucket).   Run from the repository root:  python3 reviews/duet-findings/xrays/stars.py   (writes stars.csv)"""
import os,sys,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(H,'..','clusters')]
import tic_photometry as TP;from concurrent.futures import ThreadPoolExecutor;from astropy.coordinates import SkyCoord
TP.C=['ID','plx','GAIAmag','gaiabp','gaiarp','Tmag','Teff']
s=pd.read_csv('catalogue/systems-table.csv',low_memory=False);s=s[SkyCoord(s.ra_deg.values,s.dec_deg.values,unit='deg').galactic.l.deg>=179.4];k=pd.read_csv(os.path.join(H,'..','old-stars','kinematics.csv')).dropna(subset=['row_id']).drop_duplicates('row_id').set_index('row_id')
o=pd.DataFrame(dict(row_id=s.row_id,tic=s.tic,ra=s.ra_deg,dec=s.dec_deg,P=pd.to_numeric(s.eclipse_period_d,errors='coerce'),e=pd.to_numeric(s.gaia_eccentricity,errors='coerce'),K1=pd.to_numeric(s.gaia_K1_kms,errors='coerce'),d1=pd.to_numeric(s.primary_depth_ppt,errors='coerce'),d2=pd.to_numeric(s.secondary_depth_ppt,errors='coerce'))).set_index('row_id')
o['G']=k.phot_g_mean_mag.reindex(o.index);o['bp_rp']=k.bp_rp.reindex(o.index);o['plx']=k.parallax.reindex(o.index);m=o[o.plx.isna()]
def f(a):
    for t in range(3):
        try: return TP.one(a)
        except Exception: pass
with ThreadPoolExecutor(24) as p: R=list(p.map(f,m[['tic','ra','dec']].itertuples(index=False,name=None)))
for r,x in zip(m.index,R):
    if x is not None: x=pd.to_numeric(x.iloc[0],errors='coerce').astype(float);o.loc[r,['G','bp_rp','plx']]=[x.GAIAmag,x.gaiabp-x.gaiarp,x.plx]
o.round(5).to_csv(os.path.join(H,'stars.csv'),lineterminator='\n');print(len(o),o.plx.notna().sum())
