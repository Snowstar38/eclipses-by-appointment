"""ZTF DR23 light curves of thousands of stars from IRSA's public HATS copy (bucket ipac-irsa-ztf), some 20 MB a star where ztf_lc.py reads 100-600.
A star's objects sit in a few of its partition's row groups.  The positions (1 MB a row group) say which; there, of the times, magnitudes and flags,
only the pages that hold the star are read, found by stepping from page header to page header.  Checked point by point against a full read.
fetch(table with source_id, ra, dec, tag) writes shards of (source_id, obj, band, t [BTJD], mag; catflags 0, within 1.5 arcsec) to ~/.cache/duet-ztf-giants.
About 2.5 stars a second with 4 processes of 48 threads and 8 GB.  Needs numba, pyarrow, healpy, urllib3."""
import threading,numba,os,sys,re,time,struct,numpy as np,pandas as pd,pyarrow as pa,pyarrow.parquet as pq,healpy as hp
from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor,as_completed
D=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[D,D+'/../spherex'];import ztf_lc as Z,spherex as S
OUT=os.path.expanduser('~/.cache/duet-ztf-giants/');os.makedirs(OUT,exist_ok=True)
class F:
    """a remote file whose wanted stretches are fetched beforehand, in parallel"""
    closed=False
    def __init__(s,u): s.u=u;s.p=0;s.c=[];s.n=int(S.pool().request('HEAD',u).headers['Content-Length'])
    def raw(s,a,b):
        for k in range(4):
            r=S.pool().request('GET',s.u,headers={'Range':f'bytes={a}-{b-1}'})
            if len(r.data)==b-a: return r.data
        raise IOError
    def seek(s,o,w=0): s.p=o if w==0 else s.p+o if w==1 else s.n+o;return s.p
    def tell(s): return s.p
    def size(s): return s.n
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
def near(ra,dec):
    p=hp.ang2pix(2**16,ra,dec,nest=True,lonlat=True);q=np.r_[p,[v for v in hp.get_all_neighbours(2**16,p,nest=True) if v>=0]].astype(np.int64);return q<<26,(q+1)<<26
SN=pa.Codec('snappy')
def header(b):
    """thrift compact PageHeader -> (type, uncompressed, compressed, values, encoding), length"""
    p=0;d={}
    def vi():
        nonlocal p;r=s=0
        while True:
            c=b[p];p+=1;r|=(c&127)<<s;s+=7
            if c<128: return r
    zz=lambda v:(v>>1)^-(v&1)
    def skip(t):
        nonlocal p
        if t in(1,2): return
        if t==3: p+=1
        elif t in(4,5,6): vi()
        elif t==7: p+=8
        elif t==8: n=vi();p+=n
        elif t in(9,10):
            h=b[p];p+=1;n=h>>4;n=vi() if n==15 else n
            for _ in range(n): skip(h&15) if (h&15)>2 else None;p+=n if (h&15)<=2 else 0
        elif t==12: struct_({})
    def struct_(o):
        nonlocal p;f=0
        while True:
            h=b[p];p+=1
            if h==0: return o
            t=h&15;f=f+(h>>4) if h>>4 else zz(vi())
            if t in(4,5,6): o[f]=zz(vi())
            elif t==12: o[f]=struct_({})
            else: skip(t)
    struct_(d);q=d.get(5) or d.get(8) or d.get(7) or {};return (d.get(1),d.get(2),d.get(3),q.get(1),q.get(2) if 5 in d else (q.get(4) if 8 in d else None)),p
@numba.njit(cache=True,nogil=True)
def hybrid(b,w,n):
    """RLE / bit-packed runs of w-bit numbers"""
    o=np.empty(n,np.int64);i=p=0;B=(w+7)//8;N=len(b)
    while i<n and p<N:
        r=s=0
        while True:
            c=int(b[p]);p+=1;r|=(c&127)<<s;s+=7
            if c<128: break
        if r&1:
            k=(r>>1)*8;q=p*8;p+=(r>>1)*w
            for j in range(min(k,n-i)):
                v=0
                for m in range(w):
                    if q>>3<N and (b[q>>3]>>(q&7))&1: v|=1<<m
                    q+=1
                o[i]=v;i+=1
        else:
            k=r>>1;v=0
            for m in range(B): v|=int(b[p+m])<<(8*m)
            p+=B
            for j in range(min(k,n-i)): o[i]=v;i+=1
    return o
def values(f,c,want):
    """values [a, b) of a list column's chunk for every (a, b) in want"""
    ty_=dict(FLOAT='<f4',DOUBLE='<f8',INT32='<i4',INT64='<i8')[c.physical_type];dp=c.dictionary_page_offset;q=dp if dp and dp<c.data_page_offset else c.data_page_offset;end=q+c.total_compressed_size;D=None;cum=0;W=sorted(want);out={w:[] for w in W};last=max(b for _,b in W)
    while q<end and cum<last:
        h=f.raw(q,min(q+400,end));(ty,un,co,nv,en),l=header(h)
        if ty==2: D=np.frombuffer(SN.decompress(f.raw(q+l,q+l+co),un,asbytes=True),ty_)
        else:
            hit=[w for w in W if w[0]<cum+nv and w[1]>cum]
            if hit:
                assert ty==0;x=SN.decompress(f.raw(q+l,q+l+co),un,asbytes=True);p=0
                for _ in range(2): n,=struct.unpack_from('<I',x,p);p+=4+n
                v=np.frombuffer(x,ty_,offset=p) if en==0 else D[hybrid(np.frombuffer(x,np.uint8,offset=p+1),x[p],min(nv,max(w[1] for w in hit)-cum))]
                assert len(v)==nv or en
                for w in hit: out[w].append(v[max(w[0]-cum,0):w[1]-cum])
            cum+=nv
        q+=l+co
    return {w:np.concatenate(v) for w,v in out.items()}
LOCK=threading.Lock()
CL='lightcurve.%s.list.element'
def group(a):
    u,n,g,w,m,foot=a;f=F.__new__(F);f.u,f.p,f.n=u,0,n;f.c=[foot];pf=pq.ParquetFile(f,metadata=m);rg=m.row_group(g);J={rg.column(j).path_in_schema:rg.column(j) for j in range(rg.num_columns)}
    def want(N):
        for k in N: c=J[k];a0=c.dictionary_page_offset;a0=min(a0,c.data_page_offset) if a0 else c.data_page_offset;f.c.append((a0,a0+c.total_compressed_size,f.raw(a0,a0+c.total_compressed_size)))
    want(['objra','objdec']);t=pf.read_row_group(g,columns=['objra','objdec'],use_threads=False);ra=t['objra'].to_numpy();de=t['objdec'].to_numpy();sel={}
    for i,r0,d0 in w:
        for j in np.flatnonzero((np.abs(de-d0)<1.5/3600)&(np.abs(ra-r0)*np.cos(np.radians(d0))<1.5/3600)): sel[int(j)]=i
    if not sel: return []
    want(['filterid','nepochs']);t=pf.read_row_group(g,columns=['filterid','nepochs'],use_threads=False);fi=t['filterid'].to_numpy();of=np.r_[0,np.cumsum(t['nepochs'].to_numpy().astype(np.int64))];C=J[CL%'mag'].num_values
    if of[-1]!=C:       # a light curve longer than its nepochs says: the lengths come from the times themselves
        with LOCK: want([CL%'hmjd']);L=pf.read_row_group(g,columns=[CL%'hmjd'],use_threads=False)['lightcurve'].combine_chunks();L=(L.chunk(0) if hasattr(L,'chunk') else L).field('hmjd');of=L.offsets.to_numpy().astype(np.int64);of=of-of[0];del L;f.c.pop();assert of[-1]==C
    I={j:(int(of[j]),int(of[j+1])) for j in sel if of[j+1]-of[j]>=20}
    if not I: return []
    M,T,C=[values(f,J[CL%k],set(I.values())) for k in('mag','hmjd','catflags')];O=[]
    for j,(a0,b0) in I.items():
        mg=M[a0,b0];ok=(C[a0,b0]==0)&np.isfinite(mg)
        if ok.sum()>=20: O.append(pd.DataFrame(dict(source_id=sel[j],obj=g*1000000+j,band='xgri'[fi[j]],t=T[a0,b0][ok]+2400000.5-2457000,mag=mg[ok])))
    return O
def part(a):
    (k,pix),st=a
    try:
        O=[]
        for u in Z.files(k,pix):
            f=F(u);foot=(f.n-2**19,f.n,f.raw(max(f.n-2**19,0),f.n));f.c.append(foot);m=pq.ParquetFile(f).metadata
            for g in range(m.num_row_groups):
                s=m.row_group(g).column(0).statistics;w=[r for r in st if any((lo<=s.max)&(hi>s.min) for lo,hi in zip(*near(r[1],r[2])))]
                if w: O+=group((u,f.n,g,w,m,foot))
        return O,None
    except Exception as e: return [],f'{k} {pix} {e!r}'[:160]
def many(L):
    with ThreadPoolExecutor(48) as ex: R=list(ex.map(part,L))
    O=[x for o,_ in R for x in o];return (pd.concat(O) if O else None),[e for _,e in R if e]
def fetch(T,tag,workers=4):
    T=T[T.dec>-29];Z.partitions();G={}
    for r in T.itertuples():
        try: G.setdefault(Z.partition(r.ra,r.dec),[]).append((r.source_id,r.ra,r.dec))
        except KeyError: pass
    L=list(G.items());print(len(T),'stars',len(L),'partitions',flush=True);t0=time.time();B=[L[i:i+48] for i in range(0,len(L),48)];A=[];q=0
    with ProcessPoolExecutor(workers) as ex:
        for n,z in enumerate(as_completed([ex.submit(many,b) for b in B])):
            d,e=z.result();[print(x,flush=True) for x in e]
            if d is not None: A.append(d)
            if 1: print(n*48,len(L),round(time.time()-t0),'s',flush=True)
            if len(A)>=12: pd.concat(A).to_parquet(OUT+f'{tag}-{q:03d}.parquet');A=[];q+=1
    if A: pd.concat(A).to_parquet(OUT+f'{tag}-{q:03d}.parquet')
    print('done',round(time.time()-t0),'s')
