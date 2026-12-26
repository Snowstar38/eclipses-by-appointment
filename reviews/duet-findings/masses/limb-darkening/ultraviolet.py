"""GALEX ultraviolet magnitudes (HATS copy of the merged catalogue on MAST's public bucket) of the locked stars and the planet hosts, nearest source within 6 arcsec, deepest visit kept.
Run from the repository root:  python3 reviews/duet-findings/masses/limb-darkening/ultraviolet.py   (writes galex.csv; about 3 min)"""
import os,sys,csv,io,urllib.request,healpy,numpy as np,pandas as pd,pyarrow.parquet as pq;H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(H,'..','..','clusters')]
import tic_photometry as TP;from concurrent.futures import ThreadPoolExecutor
B='https://stpubdata.s3.amazonaws.com/galex/public/hats/galex/galex/';P={(int(r['Norder']),int(r['Npix'])) for r in csv.DictReader(io.StringIO(urllib.request.urlopen(B+'partition_info.csv').read().decode()))}
C=['ra','dec','nuv_mag','nuv_magerr','fuv_mag','fuv_magerr','fov_radius','nuv_artifact','E_bv','nuv_weight']
def group(a):
    (o,p),S=a
    for t in range(3):
        try:
            f=TP.G.F(B+'dataset/Norder=%d/Dir=%d/Npix=%d.parquet'%(o,p//10000*10000,p));y=max(0,f.n-2**21);f.c.append((y,f.n,f.get(y,f.n)));pf=pq.ParquetFile(f);m=pf.metadata;N=[m.schema.column(i).name for i in range(m.num_columns)];O=[]
            for g in range(m.num_row_groups):
                for c in C: q=m.row_group(g).column(N.index(c));b=min([z for z in(q.dictionary_page_offset,q.data_page_offset) if z]);f.c.append((b,b+q.total_compressed_size,f.get(b,b+q.total_compressed_size)))
                O.append(pf.read_row_group(g,columns=C,use_threads=False).to_pandas())
            d=pd.concat(O,ignore_index=True);X={c:d[c].to_numpy(float) for c in C};R=[]
            for i,ra,de in S:
                r=np.hypot((X['ra']-ra)*np.cos(np.radians(de)),X['dec']-de)*3600;w=np.flatnonzero((r<6)&(X['nuv_mag']>0)&(X['fov_radius']<.58));k=pd.DataFrame({c:X[c][w] for c in C}).assign(sep=r[w])
                if len(k): x=k.sort_values('nuv_magerr').iloc[0];fu=k[k.fuv_mag>0].sort_values('fuv_magerr');R.append(dict(id=i,nuv=x.nuv_mag,nuv_e=x.nuv_magerr,fuv=fu.fuv_mag.iloc[0] if len(fu) else np.nan,fuv_e=fu.fuv_magerr.iloc[0] if len(fu) else np.nan,ebv=x.E_bv,sep=x.sep,n=len(k)))
            return R
        except Exception as e: err=e
    return []
if __name__=='__main__':
    s=pd.read_csv(os.path.join(H,'..','companions','sample.csv')).set_index('row_id');a=pd.read_csv(os.path.join(H,'stars.csv')).row_id;h=pd.read_csv(os.path.join(H,'planet-hosts-sample.csv'));L=[(r,s.ra[r],s.dec[r]) for r in a]+[(str(x.ID),x.ra_tic,x.dec_tic) for x in h.itertuples()];Q={}
    for i,ra,de in L:
        for o in range(12):
            p=int(healpy.ang2pix(2**o,ra,de,nest=True,lonlat=True))
            if (o,p) in P: Q.setdefault((o,p),[]).append((i,ra,de));break
    with ThreadPoolExecutor(16) as p: R=[x for r in p.map(group,Q.items()) for x in r]
    d=pd.DataFrame(R);d.round(4).to_csv(os.path.join(H,'galex.csv'),index=False,lineterminator='\n');print(len(L),'stars',len(Q),'files',len(d),'with NUV,',d.fuv.notna().sum(),'with FUV')
    m=pd.read_csv(os.path.join(H,'planet-hosts-sample.csv'))
    if 'bp_rp' not in m:
        with ThreadPoolExecutor(12) as p: r=list(p.map(TP.one,m[['ID','ra_tic','dec_tic']].itertuples(index=False,name=None)))
        m['bp_rp']=[np.nan if x is None else float(x.gaiabp.iloc[0]-x.gaiarp.iloc[0]) for x in r];m['G']=[np.nan if x is None else float(x.GAIAmag.iloc[0]) for x in r];m.to_csv(os.path.join(H,'planet-hosts-sample.csv'),index=False,lineterminator='\n')
