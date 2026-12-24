"""Gaia DR3 rows of the long-orbit additions by source_id, from the HATS copy on MAST's public bucket (parallel byte-range reads, about 6 min).
Run from the repository root:  python3 reviews/duet-findings/long-orbits/gaia_rows.py   (writes gaia-dr3-rows.csv)
Needs numpy, pandas, pyarrow."""
import sys,os,time,io,csv,pandas as pd,urllib.request,pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,'..','gaia-geometry')); import gaia_dr3_by_id as G
COL=['source_id','ra','dec','parallax','parallax_error','ruwe','phot_g_mean_mag','phot_bp_mean_mag','phot_rp_mean_mag','teff_gspphot','logg_gspphot','ag_gspphot','ebpminrp_gspphot','radial_velocity','rv_template_teff','vbroad','l','b']
parts={(int(r['Norder']),int(r['Npix'])) for r in csv.DictReader(io.StringIO(urllib.request.urlopen(G.BASE+'partition_info.csv').read().decode()))}
class F(io.RawIOBase):
    """in-memory sparse file from parallel range reads"""
    def __init__(s,url):
        s.u=url;s.pos=0;s.c=[]
        r=urllib.request.Request(url,method='HEAD');s.n=int(urllib.request.urlopen(r).headers['Content-Length'])
    def get(s,a,b):
        for t in range(4):
            try: return urllib.request.urlopen(urllib.request.Request(s.u,headers={'Range':f'bytes={a}-{b-1}'}),timeout=40).read()
            except Exception as e: err=e;time.sleep(.5)
        raise err
    def seek(s,o,w=0): s.pos=o if w==0 else s.pos+o if w==1 else s.n+o;return s.pos
    def tell(s): return s.pos
    def readable(s): return True
    def seekable(s): return True
    def read(s,k=-1):
        a=s.pos;b=s.n if k<0 else min(s.n,a+k);s.pos=b
        for x,y,d in s.c:
            if x<=a and b<=y: return d[a-x:b-x]
        d=s.get(a,b);s.c.append((a,b,d));return d
def one(o,pix,sids):
    url=G.BASE+'dataset/Norder=%d/Dir=%d/Npix=%d.parquet'%(o,(pix//10000)*10000,pix);f=F(url);x=max(0,f.n-2**20);f.c.append((x,f.n,f.get(x,f.n)))
    pf=pq.ParquetFile(f);md=pf.metadata;names=[md.schema.column(i).name for i in range(md.num_columns)];k=names.index('source_id');out=[]
    for g in range(md.num_row_groups):
        st=md.row_group(g).column(k).statistics;S=[s for s in sids if st.min<=s<=st.max]
        if not S: continue
        for c in COL:
            q=md.row_group(g).column(names.index(c));a=q.dictionary_page_offset or q.data_page_offset;a=min(a,q.data_page_offset);f.c.append((a,a+q.total_compressed_size,f.get(a,a+q.total_compressed_size)))
        t=pf.read_row_group(g,columns=COL,use_threads=False).to_pandas();out.append(t[t.source_id.isin(S)])
        f.c=f.c[:1]
    return pd.concat(out)
def fetch(ids,n=16,log=None):
    gr={}
    for sid in ids:
        p=int(sid)>>35
        for o in range(13):
            if (o,p>>(2*(12-o))) in parts: gr.setdefault((o,p>>(2*(12-o))),[]).append(int(sid));break
    def f(kv):
        try: r=one(*kv[0],kv[1])
        except Exception as e: print('ERR',kv,repr(e)[:100],flush=True);return pd.DataFrame()
        if log: r.to_csv(log,mode='a',header=False,index=False)
        return r
    with ThreadPoolExecutor(n) as p: return pd.concat(list(p.map(f,gr.items())))
if __name__=='__main__':
    h=pd.read_csv(os.path.join(HERE,'..','..','2026-12-23-long-appointments','host-stars.csv'))
    fetch(list(h.gaia_dr3.astype('int64')),24).sort_values('source_id').to_csv(os.path.join(HERE,'gaia-dr3-rows.csv'),index=False)
