"""TIC numbers by Gaia id, else by the id's place and G (3 min) -> tic.csv"""
import sys,os,csv,io,time;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../faint-giants/pairs')
import healpy,numpy as np,pandas as pd,pyarrow.parquet as pq,tic as T
from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor,as_completed
C=['ID','GAIA','ra','dec','Tmag','GAIAmag','rad','Teff'];W=os.path.expanduser(os.environ.get('EDGE','~/.cache/duet-edge/'))
def part(a):
    (o,x),m=a
    try:
        f=T.F(T.B+'dataset/Norder=%d/Dir=%d/Npix=%d.parquet'%(o,x//10000*10000,x));y=max(0,f.n-2**20);f.c.append((y,f.n,f.raw(y,f.n)));pf=pq.ParquetFile(f);md=pf.metadata;N=[md.schema.column(i).name for i in range(md.num_columns)];h=N.index('_healpix_29');hp=np.sort(healpy.ang2pix(2**29,m.ra.values,m.dec.values,nest=True,lonlat=True));R=[]
        def rg(q):
            s=md.row_group(q).column(h).statistics
            if s and not ((hp>=s.min-2**36)&(hp<=s.max+2**36)).any(): return None
            k=T.F.__new__(T.F);k.u=f.u;k.n=f.n;k.p=0;k.c=list(f.c)
            for c in C: z=md.row_group(q).column(N.index(c));w=min(v for v in(z.dictionary_page_offset,z.data_page_offset) if v);k.c.append((w,w+z.total_compressed_size,k.raw(w,w+z.total_compressed_size)))
            t=pq.ParquetFile(k,metadata=md).read_row_group(q,columns=C,use_threads=False).to_pandas()
            for c in C: 
                if c!='GAIA': t[c]=pd.to_numeric(t[c],errors='coerce')
            return t[t.Tmag<16]
        with ThreadPoolExecutor(3) as p: O=[t for t in p.map(rg,range(md.num_row_groups)) if t is not None]
        t=pd.concat(O).reset_index(drop=True);G=t.GAIA.astype(str).str.replace(r'\.0$','',regex=True).values
        for r in m.itertuples():
            d=np.hypot((t.ra.values-r.ra)*np.cos(np.radians(r.dec)),t.dec.values-r.dec)*3600;k=np.flatnonzero(G==r.source_id);how='id'
            if not len(k): k=np.flatnonzero((d<40)&((t.GAIAmag-r.g).abs().values<.12));how='g'
            if len(k)!=1: continue
            q=t.iloc[k[0]];nb=(d<70)&(np.arange(len(t))!=k[0]);R.append((r.source_id,int(q.ID),q.ra,q.dec,q.Tmag,q.rad,q.Teff,how,abs(q.GAIAmag-r.g)))
        return R
    except Exception as e: return repr(e)[:90]
def many(J):
    with ThreadPoolExecutor(10) as p: return list(p.map(part,J))
if __name__=='__main__':
    PI={(int(r['Norder']),int(r['Npix'])) for r in csv.DictReader(io.StringIO(T.g(T.B+'partition_info.csv').data.decode()))}
    m=pd.read_parquet(W+'sample.parquet').drop_duplicates('source_id')[['source_id','g']].reset_index(drop=True);hx=m.source_id.astype('int64').values//34359738368;m['ra'],m['dec']=healpy.pix2ang(4096,hx,nest=True,lonlat=True);k=np.empty(len(m),object)
    for o in range(12):
        x=healpy.ang2pix(2**o,m.ra.values,m.dec.values,nest=True,lonlat=True)
        for i,xx in enumerate(x):
            if (o,int(xx)) in PI: k[i]=(o,int(xx))
    m['k']=k;J=[(a,b) for a,b in m.groupby('k')];J=[J[i::100] for i in range(100)];t=time.time();O=[]
    with ProcessPoolExecutor(4) as p:
        for j,f in enumerate(as_completed([p.submit(many,x) for x in J])):
            for y in f.result():
                if isinstance(y,str): print(y)
                else: O+=y
            if j%10==9: print(j,len(O),round(time.time()-t),flush=True)
    d=pd.DataFrame(O,columns='source_id tic ra dec Tmag rad Teff how dg'.split()).drop_duplicates('source_id');d.to_csv(W+'tic.csv',index=False);print(len(m),len(d),d.how.value_counts(),d.dg.describe())
