"""second_clocks.py's search for a second eclipse clock, on the hidden pairs R7661 on (reviews/2026-12-29-fainter-pairs), in ten parts; QLP's light where it has some, TGLC's (sectors 1-55) for the fainter stars.
python3 second_clocks_fainter.py    -> second-clocks-fainter-all.csv   (some 20 min on four cores; parts stay in ~/.cache/duet-unseen)"""
import os,sys,io;import second_clocks as SC;from common import *
B=os.path.dirname(os.path.abspath(__file__))+'/'
q=pd.read_csv(F+'../2026-12-29-fainter-pairs/host-stars.csv',low_memory=False).drop_duplicates('tic').rename(columns={'ra_deg':'ra','dec_deg':'dec'}).reset_index(drop=True)
SC.d=q.set_index('tic');NP=10;PM=None
def where(b):
    from tess_stars2px import tess_stars2px_function_entry as tp
    z=tp(np.arange(len(b)),b.ra.values,b.dec.values);return [(int(b.tic.iloc[i]),int(b.gaia_dr3.iloc[i]),int(s),int(c),int(k)) for i,s,c,k in zip(z[0],z[3],z[4],z[5]) if 0<s<=55]
def get(a):
    from astropy.io import fits
    t,g0,s,c,k=a;g='00'+f'{g0:019d}';u=f'https://stpubdata.s3.amazonaws.com/mast/hlsp/tglc/s{s:04d}/cam{c}-ccd{k}/{g[:4]}/{g[4:8]}/{g[8:12]}/{g[12:16]}/hlsp_tglc_tess_ffi_gaiaid-{g0}-s{s:04d}-cam{c}-ccd{k}_tess_v1_llc.fits';r=None
    for _ in range(4):
        try:
            r=PM.request('GET',u,timeout=40)
            if r.status in(200,403,404): break
        except Exception: r=None
    if r is None or r.status!=200: return None
    try: d=fits.open(io.BytesIO(r.data))[1].data;f=d['aperture_flux'].astype(float);T=d['time'].astype(float);o=(d['TESS_flags']==0)&(d['TGLC_flags']==0)&np.isfinite(f)&np.isfinite(T)
    except Exception: return None
    if o.sum()<300 or not np.median(f[o])>0: return None
    T,f=T[o],f[o];b=np.floor(T*48).astype(int);b-=b[0];n=np.bincount(b);h=n>0;return t,s,np.bincount(b,T)[h]/n[h],np.bincount(b,f)[h]/n[h]/np.median(f)
def many(L):
    global PM
    import urllib3;from concurrent.futures import ThreadPoolExecutor
    if PM is None: PM=urllib3.PoolManager(maxsize=28,num_pools=1,retries=False)
    with ThreadPoolExecutor(24) as p: return [x for x in p.map(get,L) if x]
def tglc(b,name):
    if not os.path.exists(W+name):
        with ProcessPoolExecutor(4) as p:
            L=sorted(y for x in p.map(where,[b.iloc[i::4] for i in range(4)]) for y in x);R=[r for x in p.map(many,[L[i:i+80] for i in range(0,len(L),80)]) for r in x]
        pickle.dump(R,open(W+name,'wb'))
    D={}
    for t,s,T,f in pickle.load(open(W+name,'rb')): D.setdefault(t,{})[s]=(T,f)
    return D
def light(i):
    b=q.iloc[i::NP];D=qlp(b[b.tess_mag<14],f'fainter-qlp-b{i}.pkl');E=tglc(b[~b.tic.isin([t for t in D if len(D[t])>2])],f'fainter-tglc{i}.pkl');return {**D,**{t:{**v,**D.get(t,{})} for t,v in E.items()}}
def part(i):
    f=W+f'fainter-part{i}.csv'
    if not os.path.exists(f):
        D={k:v for k,v in light(i).items() if k in SC.d.index};J=list(D.items());SC.job(J[0])
        with ProcessPoolExecutor(4) as p: O=list(p.map(SC.job,J,chunksize=4))
        SC.vet(D,O).to_csv(f,index=False);print(i,len(D),flush=True)
    return pd.read_csv(f)
if __name__=='__main__': pd.concat([part(i) for i in range(NP)]).sort_values('sn',ascending=False).to_csv(B+'second-clocks-fainter-all.csv',index=False)
