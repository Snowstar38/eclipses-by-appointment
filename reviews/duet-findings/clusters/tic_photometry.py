"""TIC photometry (2MASS, WISE, Gaia) of the cluster members in members.csv, from the HATS copy of the TIC on MAST's public bucket.   Run: python3 tic_photometry.py  (writes tic-photometry.csv)"""
import os,sys,csv,io,urllib.request,healpy,pandas as pd,pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(H,'..','long-orbits')];import gaia_rows as G
B='https://stpubdata.s3.amazonaws.com/tess/public/hats/tic/tic/'
P={(int(r['Norder']),int(r['Npix'])) for r in csv.DictReader(io.StringIO(urllib.request.urlopen(B+'partition_info.csv').read().decode()))}
C=['ID','GAIA','Tmag','GAIAmag','gaiabp','gaiarp','Bmag','Vmag','Jmag','e_Jmag','Hmag','e_Hmag','Kmag','e_Kmag','w1mag','w2mag','w3mag','ebv','Teff','rad','mass']
def one(r):
    tic,ra,de=r
    for o in range(12):
        x=int(healpy.ang2pix(2**o,ra,de,nest=True,lonlat=True))
        if (o,x) in P: break
    f=G.F(B+'dataset/Norder=%d/Dir=%d/Npix=%d.parquet'%(o,x//10000*10000,x));y=max(0,f.n-2**20);f.c.append((y,f.n,f.get(y,f.n)));pf=pq.ParquetFile(f);m=pf.metadata;N=[m.schema.column(i).name for i in range(m.num_columns)]
    k=N.index('ID');h=N.index('_healpix_29') if '_healpix_29' in N else None;hp=int(healpy.ang2pix(2**29,ra,de,nest=True,lonlat=True))
    for g in range(m.num_row_groups):
        if h is not None:
            s=m.row_group(g).column(h).statistics
            if s and not (s.min-2**34<=hp<=s.max+2**34): continue
        for c in ['ID']+C[1:]:
            q=m.row_group(g).column(N.index(c));a=min([z for z in(q.dictionary_page_offset,q.data_page_offset) if z]);f.c.append((a,a+q.total_compressed_size,f.get(a,a+q.total_compressed_size)))
        t=pf.read_row_group(g,columns=C,use_threads=False).to_pandas();f.c=f.c[:1];t=t[t.ID.astype(str)==str(tic)]
        if len(t): return t
if __name__=='__main__':
    m=pd.read_csv(os.path.join(H,'members.csv')).drop_duplicates('tic')
    with ThreadPoolExecutor(12) as p: r=list(p.map(one,m[['tic','ra_deg','dec_deg']].itertuples(index=False,name=None)))
    print([t for t,x in zip(m.tic,r) if x is None]);pd.concat([x for x in r if x is not None]).to_csv(os.path.join(H,'tic-photometry.csv'),index=False)
