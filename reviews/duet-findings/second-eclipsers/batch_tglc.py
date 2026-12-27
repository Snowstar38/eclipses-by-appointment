"""The hunt of batch.py (single extra dips, second periods) for the catalogue rows with no QLP light, on TGLC's light curves (sectors 1-55, to about 16th magnitude).  Rows already in search.csv, batch624-periods.csv or batch294-periods.csv are left out.
Light is kept in ~/.cache/duet-tglc-rows.pkl.  Writes tglc-dips.csv and tglc-periods.csv.   Run from the repository root:  python3 reviews/duet-findings/second-eclipsers/batch_tglc.py > reviews/duet-findings/second-eclipsers/tglc-output.txt"""
import os,sys,io,time,pickle,collections,urllib.request,urllib.error,numpy as np,pandas as pd,importlib.util,warnings;warnings.filterwarnings('ignore')
os.environ['OMP_NUM_THREADS']='1'
from multiprocessing import Pool;from concurrent.futures import ThreadPoolExecutor;from astropy.io import fits
D='reviews/duet-findings/';sys.path.insert(0,D+'second-eclipsers');import search as S
sp=importlib.util.spec_from_file_location('sd',D+'triples/extra-dips/search.py');SD=importlib.util.module_from_spec(sp);sp.loader.exec_module(SD)
E=S.ephem();PK=os.path.expanduser('~/.cache/duet-tglc-rows.pkl');C=S.C.reset_index().drop_duplicates('tic');seen=set().union(*[set(pd.read_csv(D+'second-eclipsers/'+f).row_id) for f in('search.csv','batch624-periods.csv','batch294-periods.csv')]);C=C[~C.row_id.isin(seen)&C.tic.isin(E)&C.gaia_dr3_source_id.notna()];nm=C.set_index('tic').row_id
def where(a):
    from tess_stars2px import tess_stars2px_function_entry as X
    o=X(0,a[2],a[3]);return [(a[0],a[1],int(s),int(c),int(k)) for s,c,k in zip(o[3],o[4],o[5]) if 1<=s<=55]
def get(a):
    tic,gaia,s,c,k=a;g='00'+f'{int(gaia):019d}';n=f'https://stpubdata.s3.amazonaws.com/mast/hlsp/tglc/s{s:04d}/cam{c}-ccd{k}/{g[:4]}/{g[4:8]}/{g[8:12]}/{g[12:16]}/hlsp_tglc_tess_ffi_gaiaid-{int(gaia)}-s{s:04d}-cam{c}-ccd{k}_tess_v1_llc.fits'
    for _ in range(3):
        try: return tic,s,urllib.request.urlopen(n,timeout=30).read()
        except urllib.error.HTTPError: return tic,s,None
        except Exception: time.sleep(.5)
    return tic,s,None
def chunk(J):
    O=[]
    with ThreadPoolExecutor(20) as p:
        for tic,s,b in p.map(get,J):
            if b is None: continue
            d=fits.open(io.BytesIO(b))[1].data;f=d['aperture_flux'].astype(float);t=d['time'].astype(float);k=(d['TESS_flags']==0)&(d['TGLC_flags']==0)&np.isfinite(f)&np.isfinite(t);t,f=t[k],f[k]
            if len(t)<300 or not np.median(f)>0: continue
            b=np.floor(t*48).astype(int);b-=b[0];n=np.bincount(b);g=n>0;O.append((tic,s,np.bincount(b,t)[g]/n[g],(np.bincount(b,f)[g]/n[g]/np.median(f)).astype(np.float32)))
    return O
if not os.path.exists(PK):
    if __name__=='__main__':
        with Pool(4) as p: J=[x for v in p.map(where,[(int(a),int(b),c,d) for a,b,c,d in zip(C.tic,C.gaia_dr3_source_id,C.ra_deg,C.dec_deg)],chunksize=20) for x in v]
        with Pool(5) as p: pickle.dump([x for o in p.imap_unordered(chunk,[J[i:i+100] for i in range(0,len(J),100)]) for x in o],open(PK,'wb'))
DD=collections.defaultdict(list)
for tic,s,t,f in pickle.load(open(PK,'rb')) if os.path.exists(PK) else []: DD[tic].append((s,t,f.astype(float)))
S.load=lambda tic,secs:iter(sorted((x for x in DD[tic] if x[0] in secs),key=lambda x:x[0]))
def sd1(a): return SD.one(a)
def bl(k): return S.one((nm[k],k,*E[k],[x[0] for x in sorted(DD[k],key=lambda x:-x[0])[:8]]))
if __name__=='__main__':
    K=list(DD);print(len(C),'rows without QLP light searched before;',len(K),'have TGLC light,',sum(map(len,DD.values())),'light curves')
    with Pool(4) as p:
        R=[x for r in p.imap_unordered(sd1,[(k,[x[0] for x in DD[k]],E[k]) for k in K],chunksize=4) for x in r];B=[x for x in p.imap_unordered(bl,K,chunksize=4) if x]
    d=pd.DataFrame(R,columns='tic sector sn time width_h depth_ppt noise_ppt phase rise_sn covered repeats other_max_ppt'.split());d.insert(0,'row_id',d.tic.map(nm));d['shared']=[((d.sector==s)&(np.abs(d.time-t)<.15)&(d.tic!=k)).sum() for s,t,k in zip(d.sector,d.time,d.tic)]
    k=d[(d.sn>8)&(d.sn>1.7*d.rise_sn)&(d.shared<3)&(d.covered>=1)].sort_values(['tic','time']).round(3);k.to_csv(D+'second-eclipsers/tglc-dips.csv',index=False,lineterminator='\n');print(len(k),k.tic.nunique());print(k.drop(columns=['tic','noise_ppt','shared']).to_string(index=False))
    b=pd.DataFrame(B).sort_values('sde',ascending=False);b.to_csv(D+'second-eclipsers/tglc-periods.csv',index=False,lineterminator='\n');b=b[(b.sde>8)&(b.ratio>1.7)];print(b[['row_id','P','P2','sde','n_sec','depth','rise','ratio','width','noise','depths']].round(3).to_string(index=False))
