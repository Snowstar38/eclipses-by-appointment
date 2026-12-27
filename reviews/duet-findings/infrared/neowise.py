"""Ten years of 3.4- and 4.6-micron light for chosen rows: NEOWISE's single exposures (Dec 2013 to Jul 2024; IRSA's parquet copy on the public bucket nasa-irsa-wise), read by column ranges, about 10-60 MB a star and year.
Kept: detections within 2.5 arcsec, good frames (qual_frame > 0, qi_fact > 0, saa_sep > 0, moon_masked 00), clean flags in the band, reduced chi2 under 5.
Run from the repository root:  python3 reviews/duet-findings/infrared/neowise.py R4022 R755 ...   (adds to epochs.csv.gz; BTJD is barycentric)"""
import sys,os,time,urllib.request,urllib.error,numpy as np,pyarrow.parquet as pq,healpy as hp,pandas as pd,warnings;warnings.filterwarnings('ignore')
from concurrent.futures import ThreadPoolExecutor;from astropy.time import Time;from astropy.coordinates import SkyCoord,EarthLocation
H=os.path.dirname(os.path.abspath(__file__));sys.path.append(H+'/../spherex');import spherex as S;B='https://nasa-irsa-wise.s3.amazonaws.com/wise/neowiser/catalogs/p1bs_psd/healpix_k5/'
C=['mjd','w1mpro','w1sigmpro','w2mpro','w2sigmpro','w1rchi2','w2rchi2','cc_flags','qual_frame','qi_fact','saa_sep','moon_masked']
class F:
    def __init__(s,u):
        s.u=u;s.p=0;s.c=[];s.closed=False
        for t in range(4):
            try: s.n=int(urllib.request.urlopen(urllib.request.Request(u,method='HEAD'),timeout=40).headers['Content-Length']);break
            except urllib.error.HTTPError as e:
                if e.code in(403,404): raise
            except Exception: time.sleep(1)
    def get(s,a,b):
        for t in range(5):
            try:
                d=S.pool().request('GET',s.u,headers={'Range':f'bytes={a}-{b-1}'}).data
                if len(d)==b-a: return d
            except Exception as e: time.sleep(1+t)
        raise IOError('range')
    def seek(s,o,w=0): s.p=o if w==0 else s.p+o if w==1 else s.n+o;return s.p
    def tell(s): return s.p
    def size(s): return s.n
    def readable(s): return True
    def seekable(s): return True
    def writable(s): return False
    def close(s): pass
    def flush(s): pass
    def read(s,k=-1):
        a=s.p;b=s.n if k is None or k<0 else min(a+k,s.n)
        for x,y,d in s.c:
            if x<=a and b<=y: s.p=b;return d[a-x:b-x]
        d=s.get(a,b);s.p=b;return d
def year(a):
    k5,yr,S=a;O=[];u=B+f'{yr}/neowiser-healpix_k5-{yr}.parquet/healpix_k0={k5//1024}/healpix_k5={k5}/part0.snappy.parquet'
    try: f=F(u)
    except urllib.error.HTTPError: return O
    y=max(0,f.n-2**20);f.c.append((y,f.n,f.get(y,f.n)));pf=pq.ParquetFile(f)
    for g in range(pf.metadata.num_row_groups):
        d=pf.read_row_group(g,columns=['dec'],use_threads=False).column(0).to_numpy();K=[(i,ra,de,np.flatnonzero(np.abs(d-de)<2.5/3600)) for i,ra,de in S];del d
        r=pf.read_row_group(g,columns=['ra'],use_threads=False).column(0).to_numpy();K=[(i,k[np.abs((r[k]-ra+180)%360-180)*np.cos(np.radians(de))<2.5/3600]) for i,ra,de,k in K];del r
        if not sum(len(k) for _,k in K): continue
        t=pf.read_row_group(g,columns=C,use_threads=False)
        for i,k in K:
            if len(k): x=t.take(k).to_pandas();x.insert(0,'row_id',i);O.append(x)
    return O
def fetch(rows,threads=10,s=None):   # s: a table of other stars, indexed like rows, with ra_deg and dec_deg
    s=(pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id') if s is None else s).loc[rows];G={}
    for i,ra,de in zip(s.index,s.ra_deg,s.dec_deg): G.setdefault(int(hp.ang2pix(32,ra,de,nest=True,lonlat=True)),[]).append((i,ra,de))
    J=[(k,y,v) for k,v in G.items() for y in[f'year{n}' for n in range(1,12)]+['addendum']]
    with ThreadPoolExecutor(threads) as p: R=list(p.map(year,J))
    a=pd.concat([x for r in R for x in r]).drop_duplicates(['row_id','mjd']);a=a[(a.qual_frame>0)&(a.qi_fact>0)&(a.saa_sep>0)&(a.moon_masked.astype(str).str[:2]=='00')];cc=a.cc_flags.astype(str).str.zfill(4)
    for j,b in enumerate(('w1','w2')): bad=~((cc.str[j]=='0')&(a[b+'rchi2']<5)&a[b+'sigmpro'].notna());a.loc[bad,[b+'mpro',b+'sigmpro']]=np.nan
    a=a[a.w1mpro.notna()|a.w2mpro.notna()];o=[]
    for i,g in a.groupby('row_id'): t=Time(g.mjd.values,format='mjd',scale='utc',location=EarthLocation.from_geocentric(0,0,0,'m'));c=SkyCoord(s.ra_deg[i],s.dec_deg[i],unit='deg');o.append(g.assign(btjd=(t.tdb.jd+t.light_travel_time(c).jd-2457000).round(5)))
    return pd.concat(o)[['row_id','btjd','w1mpro','w1sigmpro','w2mpro','w2sigmpro']].sort_values(['row_id','btjd'])
if __name__=='__main__':
    t0=time.time();a=fetch(sys.argv[1:]);p=os.path.join(H,'epochs.csv.gz')
    if os.path.exists(p): a=pd.concat([pd.read_csv(p),a]).drop_duplicates(['row_id','btjd']).sort_values(['row_id','btjd'])
    a.round(4).assign(btjd=a.btjd).to_csv(p,index=False,lineterminator='\n',compression=dict(method='gzip',mtime=0));print(a.groupby('row_id').agg(n=('btjd','size'),w1=('w1mpro','median'),sd=('w1mpro','std'),sig=('w1sigmpro','median'),w2=('w2mpro','median')).round(3).to_string());print(round(time.time()-t0),'s')
