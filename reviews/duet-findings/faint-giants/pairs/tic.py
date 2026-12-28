"""TIC numbers by position and G, from the HATS copy of the TIC on MAST's bucket (3 min for 19,000 stars): tic.csv"""
import os,sys,csv,io,time,healpy,numpy as np,pandas as pd,pyarrow.parquet as pq,urllib3
from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor,as_completed
B='https://stpubdata.s3.amazonaws.com/tess/public/hats/tic/tic/';W=os.path.expanduser(os.environ.get('GP','~/.cache/duet-giant-pairs/A'))+'/';P=None;C=['ID','ra','dec','Tmag','GAIAmag','rad','Teff']
def g(u,h=None,m='GET'):
    global P
    if P is None: P=urllib3.PoolManager(maxsize=48,num_pools=2,retries=3,timeout=60)
    return P.request(m,u,headers=h or {})
class F:
    closed=False
    def __init__(s,u): s.u=u;s.p=0;s.c=[];s.n=int(g(u,m='HEAD').headers['Content-Length'])
    def raw(s,a,b):
        for _ in range(4):
            r=g(s.u,{'Range':f'bytes={a}-{b-1}'}).data
            if len(r)==b-a: return r
        raise IOError
    def seek(s,o,w=0): s.p=o if w==0 else s.p+o if w==1 else s.n+o;return s.p
    def tell(s): return s.p
    def readable(s): return True
    def seekable(s): return True
    def writable(s): return False
    def close(s): pass
    def flush(s): pass
    def read(s,k=-1):
        a=s.p;b=s.n if k is None or k<0 else min(a+k,s.n);s.p=b
        for x,y,d in s.c:
            if x<=a and b<=y: return d[a-x:b-x]
        return s.raw(a,b)
def part(a):
    (o,x),m=a
    try:
        f=F(B+'dataset/Norder=%d/Dir=%d/Npix=%d.parquet'%(o,x//10000*10000,x));y=max(0,f.n-2**20);f.c.append((y,f.n,f.raw(y,f.n)));pf=pq.ParquetFile(f);md=pf.metadata;N=[md.schema.column(i).name for i in range(md.num_columns)];h=N.index('_healpix_29');hp=np.sort(healpy.ang2pix(2**29,m.ra.values,m.dec.values,nest=True,lonlat=True));R=[]
        def rg(q):
            s=md.row_group(q).column(h).statistics
            if s and not ((hp>=s.min-2**33)&(hp<=s.max+2**33)).any(): return None
            k=F.__new__(F);k.u=f.u;k.n=f.n;k.p=0;k.c=list(f.c)
            for c in C: z=md.row_group(q).column(N.index(c));w=min(v for v in(z.dictionary_page_offset,z.data_page_offset) if v);k.c.append((w,w+z.total_compressed_size,k.raw(w,w+z.total_compressed_size)))
            t=pq.ParquetFile(k,metadata=md).read_row_group(q,columns=C,use_threads=False).to_pandas()
            for c in C[1:]: t[c]=pd.to_numeric(t[c],errors='coerce')
            return t[t.Tmag<15.5]
        with ThreadPoolExecutor(4) as p: O=[t for t in p.map(rg,range(md.num_row_groups)) if t is not None]
        t=pd.concat(O).reset_index(drop=True);v=np.radians(t.dec.values);ra=t.ra.values
        for r in m.itertuples():
            d=np.hypot((ra-r.ra)*np.cos(np.radians(r.dec)),t.dec.values-r.dec)*3600;k=(d<3)&((t.GAIAmag-r.g).abs().values<.35)
            if k.any(): i=np.flatnonzero(k)[d[k].argmin()];q=t.iloc[i];R.append((r.source_id,int(q.ID),q.Tmag,q.rad,q.Teff))
        return R
    except Exception as e: return repr(e)[:90]
def many(J):
    with ThreadPoolExecutor(10) as p: return list(p.map(part,J))
if __name__=='__main__':
    PI={(int(r['Norder']),int(r['Npix'])) for r in csv.DictReader(io.StringIO(g(B+'partition_info.csv').data.decode()))}
    m=pd.read_pickle(W+'sample.pkl')[['source_id','ra','dec','g']].reset_index(drop=True);k=np.empty(len(m),object)
    for o in range(12):
        x=healpy.ang2pix(2**o,m.ra.values,m.dec.values,nest=True,lonlat=True)
        for i,xx in enumerate(x):
            if (o,int(xx)) in PI: k[i]=(o,int(xx))
    m['k']=k;J=[(a,b) for a,b in m.groupby('k')];J=[J[i::60] for i in range(60)];t=time.time();O=[]
    with ProcessPoolExecutor(4) as p:
        for j,f in enumerate(as_completed([p.submit(many,x) for x in J])):
            for y in f.result(): 
                if isinstance(y,str): print(y)
                else: O+=y
            print(j,len(O),round(time.time()-t),flush=True)
    pd.DataFrame(O,columns='source_id tic Tmag rad Teff'.split()).drop_duplicates('source_id').to_csv(W+'tic.csv',index=False)
