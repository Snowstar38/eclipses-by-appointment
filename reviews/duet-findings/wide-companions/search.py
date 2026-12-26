"""Wide co-moving companions of the catalogue's eclipsing pairs in Gaia DR3, and of field stars like them.
For each catalogue row the Gaia row group (200,000 neighbouring sources) that holds it is read from the HATS copy on MAST's
public bucket. Companions are sources out to 100,000 au whose parallax agrees and whose proper motion differs by no more than
a bound orbit allows (El-Badry, Rix & Heintz 2021: 0.44 mas/yr plx^1.5 theta^-0.5, plus 2 sigma). Up to 25 control stars from
the same row group, matched in G (0.5 mag), parallax (20%) and BP-RP (0.15), go through the same search.
Run from the repository root:  python3 reviews/duet-findings/wide-companions/search.py [first last]
Writes targets.csv (rows and controls, with cone coverage and crowding) and pairs.csv.gz in ~/.cache/duet-wide.
Needs numpy, pandas, pyarrow; run in four slices (0 274, 274 548, 548 822, 822 1096) it takes about 15 min."""
import os,sys,zlib,numpy as np,pandas as pd,pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,'..','long-orbits'))
import gaia_rows as R, gaia_dr3_by_id as G
OUT=os.path.expanduser('~/.cache/duet-wide'); os.makedirs(OUT,exist_ok=True)
COL=['source_id','ra','dec','parallax','parallax_error','pmra','pmra_error','pmdec','pmdec_error','ruwe','phot_g_mean_mag','bp_rp','radial_velocity','radial_velocity_error','non_single_star']
SMAX=1e5; NC=25
def astrom(t):
    a={c:t[c].to_numpy(float) for c in COL if c!='source_id'}; a['sid']=t.source_id.to_numpy('int64')
    k=np.maximum(1.0,np.nan_to_num(a['ruwe'],nan=1.0)/1.0)          # formal errors grow with RUWE
    a['ep']=np.hypot(a['parallax_error']*np.where(k>1.2,k,1.1),0.03); a['ea']=np.hypot(a['pmra_error']*np.where(k>1.2,k,1.1),0.03); a['ed']=np.hypot(a['pmdec_error']*np.where(k>1.2,k,1.1),0.03)
    a['snr']=a['parallax']/a['parallax_error']; return a
def search(a,good,i):
    """indices, separations (arcsec) of candidates around source i, and its crowding number"""
    p=a['parallax'][i]; cd=np.cos(np.radians(a['dec'][i])); rmax=SMAX*p/1000/3600  # degrees
    dd=a['dec'][good]-a['dec'][i]; m=np.abs(dd)<rmax; g=good[m]; dr=(a['ra'][g]-a['ra'][i]+180)%360-180; g=g[np.abs(dr*cd)<rmax]
    x=((a['ra'][g]-a['ra'][i]+180)%360-180)*cd*3600; y=(a['dec'][g]-a['dec'][i])*3600; th=np.hypot(x,y)
    m=(th>0.3)&(th<rmax*3600); g,th=g[m],th[m]
    dp=np.abs(a['parallax'][g]-p); sp=np.hypot(a['ep'][g],a['ep'][i]); okp=dp<np.where(th<4,6,3)*sp
    da=a['pmra'][g]-a['pmra'][i]; de=a['pmdec'][g]-a['pmdec'][i]; dm=np.hypot(da,de)
    sm=np.hypot(da*np.hypot(a['ea'][g],a['ea'][i]),de*np.hypot(a['ed'][g],a['ed'][i]))/np.maximum(dm,1e-9)
    orb=0.44*p**1.5*np.maximum(th,0.3)**-0.5
    crowd=int(((dp<2*sp)&(dm<1.05*p+2*sm)).sum())                    # within 5 km/s and 1e5 au
    ok=okp&(dm<orb+2*sm)
    return g[ok],th[ok],dm[ok],sm[ok],orb[ok],crowd
def group(o,pix,rows):
    url=G.BASE+'dataset/Norder=%d/Dir=%d/Npix=%d.parquet'%(o,(pix//10000)*10000,pix);f=R.F(url);x=max(0,f.n-2**20);f.c.append((x,f.n,f.get(x,f.n)))
    pf=pq.ParquetFile(f);md=pf.metadata;names=[md.schema.column(i).name for i in range(md.num_columns)];k=names.index('_healpix_29');T=[];P=[]
    for g in range(md.num_row_groups):
        st=md.row_group(g).column(k).statistics;S={s:r for s,r in rows.items() if st.min<=((s>>35)<<34)+2**34-1 and (s>>35)<<34<=st.max}
        if not S: continue
        def col(c):
            q=md.row_group(g).column(names.index(c));u=q.dictionary_page_offset or q.data_page_offset;u=min(u,q.data_page_offset);return u,u+q.total_compressed_size,f.get(u,u+q.total_compressed_size)
        with ThreadPoolExecutor(5) as e: f.c+=list(e.map(col,COL))
        a=astrom(pf.read_row_group(g,columns=COL,use_threads=False).to_pandas()); f.c=f.c[:1]
        good=np.where((a['snr']>5)&(a['phot_g_mean_mag']<20.5))[0]; pos={s:i for i,s in enumerate(a['sid']) if s in S}
        for s,row in S.items():
            i=pos.get(s)
            if i is None or not a['snr'][i]>5:
                if i is not None: T.append(dict(row=row,kind='row',sid=s,skip=1))
                continue
            m=np.where((np.abs(a['phot_g_mean_mag']-a['phot_g_mean_mag'][i])<.5)&(np.abs(a['parallax']/a['parallax'][i]-1)<.2)&(np.abs(a['bp_rp']-a['bp_rp'][i])<.15)&(a['snr']>5)&(a['sid']!=s))[0]
            m=np.random.default_rng(zlib.crc32(row.encode())).permutation(m)[:NC]
            for j,q in enumerate([i,*m]):
                h,th,dm,sm,orb,crowd=search(a,good,q); kind='row' if j==0 else 'control'
                T.append(dict(row=row,kind=kind,sid=a['sid'][q],skip=0,crowd=crowd,**{c:a[c][q] for c in COL[1:]}))
                for z in range(len(h)):
                    P.append(dict(row=row,kind=kind,sid=a['sid'][q],sep=th[z],s_au=th[z]*1000/a['parallax'][q],dpm=dm[z],spm=sm[z],orb=orb[z],crowd=crowd,sid2=a['sid'][h[z]],**{c+'2':a[c][h[z]] for c in COL[1:]}))
    return T,P
if __name__=='__main__':
    d=pd.read_csv('catalogue/systems-table.csv',low_memory=False); gr={}
    for s,r in zip(d.gaia_dr3_source_id.astype('int64'),d.row_id):
        for o in range(13):
            q=(s>>35)>>(2*(12-o))
            if (o,q) in R.parts: gr.setdefault((o,q),{})[s]=r;break
    ks=sorted(gr); a,b=(int(x) for x in sys.argv[1:3]) if len(sys.argv)>2 else (0,len(ks)); T=[];P=[];done=[0]
    def one(k):
        for t in range(3):
            try: r=group(*k,gr[k]);break
            except Exception as e: r=None; err=e
        if r is None: print('ERR',k,repr(err)[:100],flush=True); return
        T.extend(r[0]);P.extend(r[1]);done[0]+=1
        if done[0]%50==0: print(done[0],len(T),len(P),flush=True)
    with ThreadPoolExecutor(12) as p: list(p.map(one,ks[a:b]))
    tag='' if len(sys.argv)<3 else f'-{a}-{b}'
    pd.DataFrame(T).to_csv(f'{OUT}/targets{tag}.csv.gz',index=False); pd.DataFrame(P).to_csv(f'{OUT}/pairs{tag}.csv.gz',index=False)
