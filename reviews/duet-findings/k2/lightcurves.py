"""Which catalogue rows K2 watched (2014-2018), and their long-cadence light, from MAST's public bucket.
The bucket has no table of K2's target positions, but EPIC numbers run in order of declination inside each block of a million, so one header in 25 (24,600 short range reads) is enough to know where to look; every header near a row's declination is then read, 79,000 in all.
Run from the repository root:  python3 reviews/duet-findings/k2/lightcurves.py match   (writes match.csv; about 3 min)
                               python3 reviews/duet-findings/k2/lightcurves.py          (light of match.csv's files to ~/.cache/duet-k2/light.parquet; seconds)
Kepler's own field: the TIC gives a KIC number to 44 rows, and Kepler never downloaded one of them."""
import os,re,io,sys,gzip,urllib.request,numpy as np,pandas as pd,warnings;warnings.filterwarnings('ignore')
from concurrent.futures import ThreadPoolExecutor
D=os.path.dirname(os.path.abspath(__file__));H=os.path.expanduser('~/.cache/duet-k2');os.makedirs(H,exist_ok=True);B='https://stpubdata.s3.amazonaws.com/k2/public/';R=np.radians
F={'0':(98.30,21.59),'1':(173.94,1.42),'2':(246.13,-22.45),'3':(336.67,-11.10),'4':(59.08,18.66),'5':(130.16,16.83),'16':(133.71,18.53),'18':(130.16,16.83),'6':(204.87,-11.30),'7':(287.83,-23.36),'8':(16.34,5.26),'111':(260.39,-23.97),'112':(260.39,-23.97),'102':(186.77,-4.01),'12':(351.66,-5.12),'13':(72.80,20.79),'14':(160.68,6.85),'15':(233.61,-20.08),'17':(202.55,-7.72),'19':(347.27,-4.20)}   # campaign centres (deg); 9's targets are not in the long-cadence set
def head(k):
    try: d=urllib.request.urlopen(urllib.request.Request(B+k,headers={'Range':'bytes=0-5759'}),timeout=40).read().decode('latin1')
    except Exception: return None
    g=lambda n:(re.search(n+r'\s*=\s*([-\d.]+)',d) or [0,'nan'])[1];return k,int(re.search(r'ktwo(\d+)',k)[1]),float(g('RA_OBJ')),float(g('DEC_OBJ')),float(g('KEPMAG'))
def many(K):
    with ThreadPoolExecutor(80) as p: return pd.DataFrame([r for r in p.map(head,K) if r and r[2]==r[2]],columns=['key','epic','ra','dec','kp'])
sep=lambda a,d,a0,d0:np.degrees(np.arccos(np.clip(np.sin(R(d))*np.sin(R(d0))+np.cos(R(d))*np.cos(R(d0))*np.cos(R(a-a0)),-1,1)))
def match():
    C=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id');L=[l.strip().lstrip('./') for l in gzip.decompress(urllib.request.urlopen(B+'manifest.txt.gz').read()).decode().split('\n') if l.strip().endswith('_llc.fits')]
    d=pd.DataFrame(dict(key=L)).drop_duplicates();d['epic']=d.key.str.extract(r'ktwo(\d+)').astype(int);d['c']=d.key.str.extract(r'lightcurves/c(\d+)/');d['blk']=d.epic//1000000;d=d.sort_values(['c','epic']);s=many(d.key.values[::25]).merge(d,on=['key','epic']);W={}
    for c,(a,de) in F.items():
        w=C[sep(C.ra_deg,C.dec_deg,a,de)<9]
        for b,g in d[(d.c==c)&(d.blk!=200)].groupby('blk'):          # block 200 is custom apertures: clusters, moving targets, galaxies
            z=s[(s.c==c)&(s.blk==b)].sort_values('epic')
            if len(z)<5 or z.dec.corr(z.epic,method='spearman')<.99: W.update(dict.fromkeys(g.key));continue
            for x in w.dec_deg:
                j=np.searchsorted(z.dec.values,x)
                if (j==0 and x<z.dec.iloc[0]-.4) or (j==len(z) and x>z.dec.iloc[-1]+.4): continue
                lo=z.epic.iloc[j-2] if j>1 else 0;hi=z.epic.iloc[j+1] if j+1<len(z) else 10**12;W.update(dict.fromkeys(g.key[g.epic.between(lo,hi)]))
    r=pd.concat([many(list(W)),s[['key','epic','ra','dec','kp']]]).drop_duplicates('key');from scipy.spatial import cKDTree;u=lambda a,e:np.c_[np.cos(R(e))*np.cos(R(a)),np.cos(R(e))*np.sin(R(a)),np.sin(R(e))];O=[]
    for c,l in zip(C.itertuples(),cKDTree(u(r.ra.values,r.dec.values)).query_ball_point(u(C.ra_deg.values,C.dec_deg.values),R(8/3600))):
        for j in l: x=r.iloc[j];O.append((c.row_id,c.tic,x.epic,x.key,round(3600*np.hypot((x.ra-c.ra_deg)*np.cos(R(c.dec_deg)),x.dec-c.dec_deg),2),x.kp,c.gaia_g_mag,c.eclipse_period_d,c.primary_depth_ppt))
    o=pd.DataFrame(O,columns='row_id tic epic key sep kp g P depth'.split());o.to_csv(D+'/match.csv',index=False,lineterminator='\n');print(len(W),'headers;',o.row_id.nunique(),'rows,',len(o),'light curves')
def one(j):
    from astropy.io import fits
    for _ in range(3):
        try: h=fits.open(io.BytesIO(urllib.request.urlopen(B+j[1],timeout=60).read()));d=h[1].data;break
        except Exception as e: err=e
    else: print('no file',j,err);return None
    o=pd.DataFrame(dict(btjd=d['TIME'].astype(float)+2454833-2457000,sap=d['SAP_FLUX'].astype(float),pdc=d['PDCSAP_FLUX'].astype(float),err=d['PDCSAP_FLUX_ERR'].astype(float),qual=d['SAP_QUALITY'].astype(int)));o.insert(0,'row_id',j[0]);return o.assign(seg=100+h[0].header['CAMPAIGN'],crowd=h[1].header.get('CROWDSAP'))[np.isfinite(o.btjd)]
if __name__=='__main__':
    if sys.argv[1:]==['match']: match();sys.exit()
    m=pd.read_csv(D+'/match.csv')
    with ThreadPoolExecutor(12) as p: a=pd.concat([x for x in p.map(one,zip(m.row_id,m.key)) if x is not None])
    a.to_parquet(H+'/light.parquet');print(a.row_id.nunique(),'rows,',len(a),'exposures')
