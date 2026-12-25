"""Step 2. Their TIC numbers, by position and G magnitude, from the HATS copy of the TIC on the public bucket.  Run: python3 step2_tic.py  (3 min)"""
import os;H=os.path.dirname(os.path.abspath(__file__));K=os.path.expanduser('~/.cache/duet-clusters');os.makedirs(K,exist_ok=True)
import os,sys,csv,io,urllib.request,healpy,numpy as np,pandas as pd,pyarrow.parquet as pq,time
from multiprocessing import Pool
sys.path[:0]=[os.path.join(H,'..','..','long-orbits')];import gaia_rows as G
B='https://stpubdata.s3.amazonaws.com/tess/public/hats/tic/tic/'
P={(int(r['Norder']),int(r['Npix'])) for r in csv.DictReader(io.StringIO(urllib.request.urlopen(B+'partition_info.csv').read().decode()))}
C=['ID','GAIA','ra','dec','Tmag','GAIAmag','Teff','rad','contratio']
def job(a):
    (o,x),m=a
    for tr in range(3):
        try: return job_(o,x,m)
        except Exception as e: err=e;time.sleep(1)
    print('ERR',o,x,repr(err)[:80],flush=True);return pd.DataFrame()
def job_(o,x,m):
    f=G.F(B+'dataset/Norder=%d/Dir=%d/Npix=%d.parquet'%(o,x//10000*10000,x));y=max(0,f.n-2**20);f.c.append((y,f.n,f.get(y,f.n)));pf=pq.ParquetFile(f);md=pf.metadata;N=[md.schema.column(i).name for i in range(md.num_columns)];O=[];h=N.index('_healpix_29')
    hp=np.sort(healpy.ang2pix(2**29,m.RA_ICRS.values,m.DE_ICRS.values,nest=True,lonlat=True))
    for g in range(md.num_row_groups):
        s=md.row_group(g).column(h).statistics
        if s and not ((hp>=s.min-2**33)&(hp<=s.max+2**33)).any(): continue
        for c in C:
            q=md.row_group(g).column(N.index(c));z=min([v for v in(q.dictionary_page_offset,q.data_page_offset) if v]);f.c.append((z,z+q.total_compressed_size,f.get(z,z+q.total_compressed_size)))
        t=pf.read_row_group(g,columns=C,use_threads=False).to_pandas();f.c=f.c[:1]
        for c in ('ra','dec','Tmag','GAIAmag','Teff','rad','contratio'): t[c]=pd.to_numeric(t[c],errors='coerce')
        O.append(t[t.Tmag<(16.6 if os.environ.get('TAG') else 14)])
    t=pd.concat(O).reset_index(drop=True);R=[]
    for r in m.itertuples():
        d=np.hypot((t.ra-r.RA_ICRS)*np.cos(np.radians(r.DE_ICRS)),t.dec-r.DE_ICRS)*3600;k=(d<3)&((t.GAIAmag-r.Gmag).abs()<.35)
        if k.any(): i=d[k].idxmin();q=t.loc[i];R.append((r.Source,int(q.ID),q.Tmag,q.Teff,q.rad,q.contratio)) 
    return pd.DataFrame(R,columns='Source tic Tmag Teff rad contratio'.split())
if __name__=='__main__':
    m=pd.read_csv(K+'/sel%s.csv'%os.environ.get('TAG',''),dtype={'Source':str});gr={}
    k={}
    for o in range(12):
        x=healpy.ang2pix(2**o,m.RA_ICRS.values,m.DE_ICRS.values,nest=True,lonlat=True)
        for i,xx in enumerate(x):
            if (o,int(xx)) in P: k[i]=(o,int(xx))
    m['k']=[k[i] for i in range(len(m))];J=[(kk,g) for kk,g in m.groupby('k')];print(len(J),'partitions',flush=True)
    with Pool(8) as p: R=pd.concat(p.imap_unordered(job,J))
    m.drop(columns='k').merge(R,on='Source').to_csv(K+'/sel-tic%s.csv'%os.environ.get('TAG',''),index=False);print(len(R),'of',len(m))
