"""Is there a second, cooler star in the infrared light?  2MASS K and WISE W1 (from the TIC on MAST's bucket) of the stars of barium_galex.py ($GP/sample-wide.pkl), against the colour that DESI's temperature, gravity and metals foretell.
python3 reviews/duet-findings/spectra/barium_infrared.py fetch  (1 min; barium-infrared.csv);  barium_infrared.py say > reviews/duet-findings/spectra/barium-infrared-output.txt"""
import os,sys,io,csv;H=os.path.dirname(os.path.abspath(__file__))+'/';os.environ.setdefault('GP',os.path.expanduser('~/.cache/duet-ba'));sys.path.insert(0,H+'../faint-giants/pairs')
import numpy as np,pandas as pd,healpy;W=os.environ['GP']+'/'
def grab(a):
    import tic as T,pyarrow.parquet as pq;(o,x),m=a;C=['ID','ra','dec','Tmag','GAIAmag','Jmag','Hmag','Kmag','e_Kmag','w1mag','e_w1mag']
    try:
        f=T.F(T.B+'dataset/Norder=%d/Dir=%d/Npix=%d.parquet'%(o,x//10000*10000,x));y=max(0,f.n-2**20);f.c.append((y,f.n,f.raw(y,f.n)));pf=pq.ParquetFile(f);md=pf.metadata;N=[md.schema.column(i).name for i in range(md.num_columns)];h=N.index('_healpix_29');hp=np.sort(healpy.ang2pix(2**29,m.ra.values,m.dec.values,nest=True,lonlat=True));R=[]
        for q in range(md.num_row_groups):
            s=md.row_group(q).column(h).statistics
            if s and not ((hp>=s.min-2**33)&(hp<=s.max+2**33)).any(): continue
            for c in C: z=md.row_group(q).column(N.index(c));w=min(v for v in(z.dictionary_page_offset,z.data_page_offset) if v);f.c.append((w,w+z.total_compressed_size,f.raw(w,w+z.total_compressed_size)))
            t=pf.read_row_group(q,columns=C,use_threads=False).to_pandas().apply(pd.to_numeric,errors='coerce');f.c=f.c[:1]
            for r in m.itertuples():
                d=np.hypot((t.ra-r.ra)*np.cos(np.radians(r.dec)),t.dec-r.dec)*3600;k=(d<3)&((t.GAIAmag-r.g).abs()<.35)
                if k.any(): R.append((r.source_id,*t.loc[d[k].idxmin(),C[4:]]))
        return R
    except Exception as e: return repr(e)[:90]
if sys.argv[1]=='fetch':
    import tic as T;from concurrent.futures import ProcessPoolExecutor
    PI={(int(r['Norder']),int(r['Npix'])) for r in csv.DictReader(io.StringIO(T.g(T.B+'partition_info.csv').data.decode()))};m=pd.read_pickle(W+'sample-wide.pkl')[['source_id','ra','dec','g','set']].reset_index(drop=True)
    m['k']=[next((o,p) for o in range(11,-1,-1) for p in[int(healpy.ang2pix(2**o,r.ra,r.dec,nest=True,lonlat=True))] if (o,p) in PI) for r in m.itertuples()]
    with ProcessPoolExecutor(16) as p: O=[]; [O.extend(y) if not isinstance(y,str) else print(y) for y in p.map(grab,list(m.groupby('k')),chunksize=4)]
    pd.DataFrame(O,columns='source_id G J H K eK W1 eW1'.split()).drop_duplicates('source_id').merge(m[['source_id','set']]).to_csv(H+'barium-infrared.csv',index=False,lineterminator='\n');print(len(O))
if sys.argv[1]=='say':
    from scipy.stats import mannwhitneyu
    d=pd.read_csv(H+'barium-infrared.csv').merge(pd.read_pickle(W+'sample-wide.pkl')[['source_id','teff','logg','feh','alpha','bp_rp','g','plx','ruwe','ba']].drop_duplicates('source_id'),on='source_id');d=d[(d.eK<.035)&d.bp_rp.notna()].reset_index(drop=True)
    x=d[['bp_rp','teff','logg','feh','alpha']].astype(float);s=(d['set']=='single')&(d.ruwe<1.15);x=((x-x[s].mean())/x[s].std()).clip(-4,4).values;A=np.array([np.ones(len(x))]+[x[:,i] for i in range(5)]+[x[:,i]*x[:,j] for i in range(5) for j in range(i,5)]).T
    for c,n in(('K','K'),('W1','W1')):
        y=(d.G-d[c]).values;k=s.values&np.isfinite(y)
        for _ in range(8): b=np.linalg.lstsq(A[k],y[k],rcond=None)[0];r=y-A@b;m=np.median(r[k]);sg=1.4826*np.median(abs(r[k]-m));k=s.values&(abs(r-m)<3*sg)
        d['x'+c]=r-m;print(f'infrared over the forecast (mag, + = a cooler second star), G-{n}: scatter of the steady single stars {sg:.3f}')
        for q,l in((s,'steady single'),(d['set']=='wobbling','wobbling, ordinary barium'),(d['set']=='barium','barium dwarfs'),(d['set']=='barium, single to DR3','the 824 single to DR3')):
            v=d['x'+c][q].dropna();print(f'   {l:27s}{len(v):4d}  median {v.median():+.3f} +- {1.25*v.std()/len(v)**.5:.3f}   over 2 widths {100*(v>2*sg).mean():.0f}%  under -2 widths {100*(v<-2*sg).mean():.0f}%')
    b=d[d['set']=='barium'];w=d[d['set']=='wobbling'];print('barium against wobbling, rank p: K %.1g, W1 %.1g'%tuple(mannwhitneyu(b[c].dropna(),w[c].dropna())[1] for c in('xK','xW1')))
    p=pd.read_csv(H+'barium-partners.csv');p=p[p.list=='dwarf'];b=b.merge(p[['dr3_source_id','period','m2','m2_orbit_err']].rename(columns=dict(dr3_source_id='source_id')),on='source_id',how='left')
    for l,q in(('partner 0.55-0.70',b[b.m2.between(.55,.7)]),('partner under 0.5',b[b.m2<.5]),('partner over 0.8',b[b.m2>.8]),('no orbit on the sky',b[b.m2.isna()])): print(f'   barium dwarfs, {l:20s}{len(q):4d}  G-K {q.xK.median():+.3f}, G-W1 {q.xW1.median():+.3f}')
    print(b[b.source_id.isin([1564798083631778944,844680811399751424,503046468293158528,3575473348078690176])|(b.xK>.1)][['source_id','G','period','m2','ba','xK','xW1','ruwe']].sort_values('xK').round(3).to_string(index=False))
    o=pd.read_csv(H+'barium-infrared.csv').drop(columns=['xK','xW1'],errors='ignore');o.merge(d[['source_id','xK','xW1']].round(4),on='source_id',how='left').to_csv(H+'barium-infrared.csv',index=False,lineterminator='\n')
