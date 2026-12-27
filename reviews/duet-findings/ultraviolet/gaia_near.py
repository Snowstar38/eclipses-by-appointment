"""Gaia DR3 sources within 6 arcsec of a row.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/gaia_near.py R801 ...   (after excess.py)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import os,sys,numpy as np,pandas as pd,healpy,pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,F+'/long-orbits'); import gaia_rows as GR; G=GR.G
C=['source_id','ra','dec','ref_epoch','parallax','parallax_error','pmra','pmra_error','pmdec','pmdec_error','ruwe','phot_g_mean_mag','phot_bp_mean_mag','phot_rp_mean_mag','phot_bp_rp_excess_factor','astrometric_params_solved','radial_velocity']
def one(a,R=6):
    r,ra,de=a
    for o in range(12):
        x=int(healpy.ang2pix(2**o,ra,de,nest=True,lonlat=True))
        if (o,x) in GR.parts: break
    f=GR.F(G.BASE+'dataset/Norder=%d/Dir=%d/Npix=%d.parquet'%(o,x//10000*10000,x));y=max(0,f.n-2**21);f.c.append((y,f.n,f.get(y,f.n)));pf=pq.ParquetFile(f);m=pf.metadata;N=[m.schema.column(i).name for i in range(m.num_columns)];c0=[c for c in C if c in N];k=N.index('source_id')
    hp=[int(v)<<35 for v in healpy.ang2pix(2**12,ra+np.array([0,1,-1,0,0])*R/3600/np.cos(np.radians(de)),de+np.array([0,0,0,1,-1])*R/3600,nest=True,lonlat=True)];O=[]
    for g in range(m.num_row_groups):
        s=m.row_group(g).column(k).statistics
        if not any(s.min<=v+2**35 and v<=s.max for v in hp): continue
        for c in c0: q=m.row_group(g).column(N.index(c));b=min([z for z in(q.dictionary_page_offset,q.data_page_offset) if z]);f.c.append((b,b+q.total_compressed_size,f.get(b,b+q.total_compressed_size)))
        t=pf.read_row_group(g,columns=c0,use_threads=False).to_pandas();f.c=f.c[:1];t['dx']=(t.ra-ra)*np.cos(np.radians(de))*3600;t['dy']=(t.dec-de)*3600;t['sep']=np.hypot(t.dx,t.dy);O.append(t[t.sep<R])
    return pd.concat(O).assign(row_id=r) if O else None
if __name__=='__main__':
    z=pd.read_csv((O+'uv.csv')).set_index('row_id'); L=sys.argv[1:]
    with ThreadPoolExecutor(6) as p: O=[o for o in p.map(one,[(r,z.ra[r],z.dec[r]) for r in L]) if o is not None]
    d=pd.concat(O); d['bp_rp']=d.phot_bp_mean_mag-d.phot_rp_mean_mag; pd.set_option('display.width',250); print(d[['row_id','source_id','sep','dx','dy','parallax','parallax_error','pmra','pmra_error','pmdec','pmdec_error','ruwe','phot_g_mean_mag','bp_rp']].round(3).to_string(index=False))
