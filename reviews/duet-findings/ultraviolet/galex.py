"""Every GALEX measurement (visits and tiles, both bands) within 9 arcsec of a catalogue star, from the HATS copy of the merged catalogue on MAST's public bucket.
Run from the repository root:  python3 reviews/duet-findings/ultraviolet/galex.py   (about 7 min; writes ~/.cache/duet-uv/all.csv, the source of measures.csv.gz)"""
import os,sys;H=os.path.dirname(os.path.abspath(__file__));F=os.path.dirname(H);RT=os.path.dirname(os.path.dirname(F));O=os.path.expanduser('~/.cache/duet-uv/');os.makedirs(O,exist_ok=True);sys.path.insert(0,H);os.chdir(RT)
import sys,os,pandas as pd,numpy as np,healpy,time
sys.path.insert(0,F+'/masses/limb-darkening')
import ultraviolet as U; from concurrent.futures import ProcessPoolExecutor

C=['ra','dec','photoExtractID','tilenum','type','subvisit','leg','img','band','primary_flag','fov_radius','nuv_mag','nuv_magerr','fuv_mag','fuv_magerr','nuv_flux','nuv_fluxerr','fuv_flux','fuv_fluxerr','nuv_weight','fuv_weight','nuv_artifact','fuv_artifact','E_bv','fuv_ncat_flux','fuv_ncat_fluxerr','NUV_FLUX_APER_4','NUV_FLUXERR_APER_4','NUV_FWHM_WORLD']
def grp(a):
    (o,p),S=a
    for t in range(3):
        try:
            f=U.TP.G.F(U.B+'dataset/Norder=%d/Dir=%d/Npix=%d.parquet'%(o,p//10000*10000,p));y=max(0,f.n-2**21);f.c.append((y,f.n,f.get(y,f.n)));pf=U.pq.ParquetFile(f);m=pf.metadata;N=[m.schema.column(i).name for i in range(m.num_columns)];c0=[c for c in C if c in N];ix=[N.index(c) for c in c0];R=[]
            for gi in range(m.num_row_groups):
                rg=m.row_group(gi)
                def sp(i): q=rg.column(i);b=min([z for z in(q.dictionary_page_offset,q.data_page_offset) if z]);return b,b+q.total_compressed_size
                st={c:rg.column(N.index(c)).statistics for c in('ra','dec')}
                if not any(st['ra'].min-.01<ra<st['ra'].max+.01 and st['dec'].min-.01<de<st['dec'].max+.01 for _,ra,de in S): continue
                for i in ix: b,e=sp(i);f.c.append((b,e,f.get(b,e)))
                d=pf.read_row_group(gi,columns=c0,use_threads=False).to_pandas();X,Y=d.ra.to_numpy(float),d.dec.to_numpy(float)
                for i,ra,de in S:
                    r=np.hypot((X-ra)*np.cos(np.radians(de)),Y-de)*3600;w=np.flatnonzero(r<9)
                    if len(w): k=d.iloc[w].copy();k['row']=i;k['sep']=r[w];R+=k.to_dict('records')
            return R
        except Exception as e: err=e
    print('failed',o,p,repr(err)[:200],flush=True);return []
if __name__=='__main__':
    d=pd.read_csv('catalogue/systems-table.csv',low_memory=False).dropna(subset=['ra_deg','dec_deg']); Q={}
    for r in d.itertuples():
        for o in range(12):
            p=int(healpy.ang2pix(2**o,r.ra_deg,r.dec_deg,nest=True,lonlat=True))
            if (o,p) in U.P: Q.setdefault((o,p),[]).append((r.row_id,r.ra_deg,r.dec_deg)); break
    print(len(d),'rows',len(Q),'files',flush=True); t=time.time(); R=[]
    with ProcessPoolExecutor(20) as ex:
        for i,x in enumerate(ex.map(grp,Q.items(),chunksize=2)):
            R+=x
            if i%50==0: print(i,len(R),round(time.time()-t),flush=True); pd.DataFrame(R).to_csv((O+'all.csv'),index=False)
    pd.DataFrame(R).to_csv((O+'all.csv'),index=False); print('done',len(R),flush=True)
