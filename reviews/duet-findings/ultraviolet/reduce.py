"""Exposure, mid-time (barycentric) and sky-subtracted counts of every visit in visits.parquet, from the spacecraft's pointing record.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/reduce.py   (after visits.py; reads aspect.parquet from the bucket once, 1.2 GB)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import os,numpy as np,pandas as pd
if not os.path.exists(O+'aspect.parquet'):
    import fsspec,pyarrow.parquet as pq
    fs=fsspec.filesystem('s3',anon=True); G='stpubdata/galex/gap/galex_metadata/'
    pq.read_table(G+'boresight.parquet',filesystem=fs).to_pandas().to_parquet(O+'boresight.parquet')
    pq.ParquetFile(G+'aspect.parquet',filesystem=fs,pre_buffer=True).read(columns=['eclipse','time','ra','dec','flags']).to_pandas().to_parquet(O+'aspect.parquet')
v=pd.read_parquet(O+'visits.parquet').reset_index(drop=True); b=pd.read_parquet(O+'boresight.parquet').sort_values(['eclipse','time']); a=pd.read_parquet(O+'aspect.parquet')
print(len(v),'rows',v.row.nunique(),'stars',v.eclipse.nunique(),'visits; sep',v.sep.describe().round(2).to_dict())
v=v.sort_values(['row','eclipse','sep']); 
a=a[a.eclipse.isin(set(v.eclipse))]; G={e:(x.time.values,x.ra.values,x.dec.values,x['flags'].values) for e,x in a.groupby('eclipse')}; print('visits without pointing record',(~v.eclipse.isin(G)).sum())
rows=[]
for r in v.itertuples():
    if r.eclipse not in G: rows.append((np.nan,)*4); continue
    t,ra,de,fl=G[r.eclipse]; d=np.hypot(((ra-r.ra+180)%360-180)*np.cos(np.radians(r.dec)),de-r.dec); k=(d<.61)
    rows.append((t[k].mean() if k.any() else np.nan,k.sum(),(k&(fl==0)).sum(),d[k].mean() if k.any() else np.nan))
v[['t','sec','sec0','off']]=rows
from astropy.time import Time; from astropy.coordinates import SkyCoord,EarthLocation; import astropy.units as u
T=Time(v.t.fillna(8e8).values+315964800,format='unix',scale='utc',location=EarthLocation.from_geocentric(0,0,0,unit=u.m)); v['btjd']=np.where(v.t.notna(),(T.tdb+T.light_travel_time(SkyCoord(v.ra.values*u.deg,v.dec.values*u.deg),ephemeris='builtin')).jd-2457000,np.nan)
for x in 'nf':
    s,l=[v[f'aperture_sum_{x}_{q}'].astype(float) for q in('12_8','25_6')]; v['net_'+x]=s-(l-s)/3; v['cts_'+x]=s; v['err_'+x]=np.sqrt(s.clip(lower=1)+((l-s).clip(lower=0)/9)); v['edge_'+x]=v[f'aperture_sum_edge_{x}_25_6']
v[['row','eclipse','obj_id','ra','dec','sep','xcenter','ycenter','btjd','sec','sec0','off']+[k+x for x in 'nf' for k in('net_','cts_','err_','edge_')]].to_parquet(O+'red.parquet'); print(v[['sec','sec0','off','net_n','err_n','net_f']].describe().round(2).to_string())
