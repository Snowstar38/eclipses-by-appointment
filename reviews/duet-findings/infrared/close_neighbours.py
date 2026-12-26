"""Which star of a close pair eclipses: every star of the TIC within 7 arcsec of a row whose eclipse NEOWISE measures or that is over 40 ppt deep in TESS, and the row's share of their light.
NEOWISE's beam (6 arcsec) holds both stars, so the dip there, as a share of all the light, can be no deeper than the share of the star that is hidden.
Steps: fetch     neighbours from the HATS copy of the TIC on MAST's bucket (close-neighbours-tic.csv; about 0.5 s a row)
       show      close-neighbours-output.txt: rows with a neighbour that holds over 5% of the light, the dip seen, and the dip the listed star alone would need
Run from the repository root:  python3 reviews/duet-findings/infrared/close_neighbours.py <step>   (after neo_clock.py; needs healpy, pyarrow)"""
import os,sys,csv,io,urllib.request,numpy as np,pandas as pd;H=os.path.dirname(os.path.abspath(__file__));OUT=H+'/close-neighbours-tic.csv'
C=['ID','GAIA','ra','dec','Tmag','GAIAmag','Jmag','Kmag','w1mag','disposition'];B='https://stpubdata.s3.amazonaws.com/tess/public/hats/tic/tic/'
if sys.argv[1]=='fetch':
    import healpy,pyarrow.parquet as pq;from concurrent.futures import ThreadPoolExecutor;sys.path.insert(0,H+'/../long-orbits');import gaia_rows as G;P={(int(r['Norder']),int(r['Npix'])) for r in csv.DictReader(io.StringIO(urllib.request.urlopen(B+'partition_info.csv').read().decode()))}
    def one(a):
        r,ra,de=a
        try:
            for o in range(12):
                x=int(healpy.ang2pix(2**o,ra,de,nest=True,lonlat=True))
                if (o,x) in P: break
            f=G.F(B+'dataset/Norder=%d/Dir=%d/Npix=%d.parquet'%(o,x//10000*10000,x));y=max(0,f.n-2**20);f.c.append((y,f.n,f.get(y,f.n)));pf=pq.ParquetFile(f);m=pf.metadata;N=[m.schema.column(i).name for i in range(m.num_columns)];h=N.index('_healpix_29') if '_healpix_29' in N else None
            hp=[int(v) for v in healpy.ang2pix(2**29,ra+np.array([0,1,-1,0,0])*7/3600/np.cos(np.radians(de)),de+np.array([0,0,0,1,-1])*7/3600,nest=True,lonlat=True)];O=[]
            for g in range(m.num_row_groups):
                if h is not None:
                    s=m.row_group(g).column(h).statistics
                    if s and not any(s.min<=v<=s.max for v in hp): continue
                for c in C: q=m.row_group(g).column(N.index(c));a=min([z for z in(q.dictionary_page_offset,q.data_page_offset) if z]);f.c.append((a,a+q.total_compressed_size,f.get(a,a+q.total_compressed_size)))
                t=pf.read_row_group(g,columns=C,use_threads=False).to_pandas();f.c=f.c[:1];t['sep']=np.hypot((t.ra-ra)*np.cos(np.radians(de)),t.dec-de)*3600;O.append(t[t.sep<7])
            return pd.concat(O).assign(row_id=r) if O else None
        except Exception as ex: print(r,repr(ex)[:80],flush=True)
    T=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');z=pd.read_csv(H+'/neo-clock.csv');R=[r for r in z.row_id[(z.amp_e<.2)]];d=pd.to_numeric(T.primary_depth_ppt,errors='coerce');R+=[r for r in T.index[(d>40)&T.ra_deg.notna()] if r not in set(R)]
    done=pd.read_csv(OUT,dtype={'GAIA':str}) if os.path.exists(OUT) else None;have=set(done.row_id) if done is not None else set();R=[r for r in R if r not in have][:int(sys.argv[2]) if len(sys.argv)>2 else None]
    with ThreadPoolExecutor(28) as p: O=[o for o in p.map(one,[(r,T.ra_deg[r],T.dec_deg[r]) for r in R]) if o is not None]
    pd.concat(([done] if done is not None else [])+O).to_csv(OUT,index=False,lineterminator='\n');print(len(R),'asked',len(O),'got')
if sys.argv[1]=='show':
    c=pd.read_csv(OUT,dtype={'GAIA':str});c=c[~c.disposition.isin(['DUPLICATE','ARTIFACT','SPLIT'])];T=pd.read_csv('catalogue/systems-table.csv',low_memory=False).drop_duplicates('row_id').set_index('row_id');z=pd.read_csv(H+'/neo-clock.csv').set_index('row_id');O=[];num2=lambda v:pd.to_numeric(v,errors='coerce');num=lambda v:float(''.join(ch for ch in str(v).split('.')[0] if ch.isdigit()) or 0)
    for r,g in c.groupby('row_id'):
        t=num(T.tic[r]);m=g[g.ID==t];m=m if len(m) else g[g.sep<.6]
        if not len(m): continue
        m=m.iloc[0];o=g[(g.ID!=m.ID)&g.Tmag.notna()&(g.sep>.3)]
        if not len(o) or not np.isfinite(m.Tmag): continue
        f=lambda q:10**(-.4*q);sh=f(m.Tmag)/(f(m.Tmag)+f(o.Tmag).sum());b=o.sort_values('Tmag').iloc[0];x=z.loc[r] if r in z.index and z.amp_e[r]<.3 else dict(P=num2(T.eclipse_period_d[r]),depth=num2(T.primary_depth_ppt[r])/1e3,amp=np.nan,amp_e=np.nan);x=x if isinstance(x,dict) else x.to_dict();x['P'],dt=x['P'],x['depth'];O.append(dict(row=r,conf=T.confidence[r],Tmag=m.Tmag,neighbour=b.ID,neighbour_gaia=b.GAIA,n_Tmag=b.Tmag,n_sep=b['sep'],share=sh,P=x['P'],depth_tab=dt,dip=x['amp']*dt,dip_e=x['amp_e']*dt,needs=(x['amp'] if x['amp']==x['amp'] else 1)*dt/sh))
    o=pd.DataFrame(O);print(len(c.row_id.unique()),'rows looked up;',(o.share<.95).sum(),'share the beam with a star that holds over 5% of the light (share: the listed star\'s, in TESS\'s band; dip: NEOWISE\'s, of all the light; needs: the depth the listed star alone would have to show, from TESS where NEOWISE has none)')
    print(o[(o.share<.95)].sort_values('needs',ascending=False).round(3).to_string(index=False));o[o.share<.95].round(4).to_csv(H+'/close-neighbours.csv',index=False,lineterminator='\n')
    k=o.share.between(.2,.85)&(o.dip_e/o.depth_tab<.12)&(o.dip/o.depth_tab<1.5);q=o[k];a=q.dip/q.depth_tab;print('rows whose neighbour gives 15 to 80%%: %d; NEOWISE\'s dip over the tabled depth, median %.2f; over tabled depth times share, median %.2f'%(k.sum(),a.median(),(a/q.share).median()))
