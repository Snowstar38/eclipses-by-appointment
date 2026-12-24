"""The Gaia DR3 star under each second signal of placement.csv: pixel offsets from the row's own eclipse centre (or the target) turned to the sky with the frame's WCS and averaged over sectors, then every Gaia DR3 source within 3.2 arcmin
(MAST's HATS copy) bright enough to make the dip: its share of the light in the target aperture has to be at least the depth there. The likeliest is the nearest to the measured place, in units of 4 arcsec plus the scatter;
the target's own parallax and proper motion are set beside it.  Writes identified.csv and neighbours.csv.
Run from the repository root:  python3 reviews/duet-findings/second-eclipsers/identify.py   (needs healpy, pyarrow; about 2 min)"""
import os,sys,numpy as np,pandas as pd,healpy as hp,pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','long-orbits'),os.path.join(H,'..','ffi-pixels')]
import gaia_rows as G,ffi_wcs as W,search as S
COL=['source_id','ra','dec','parallax','parallax_error','pmra','pmra_error','pmdec','pmdec_error','phot_g_mean_mag','bp_rp','ruwe','phot_variable_flag']
def cone(ra,dec,rad):      # source_id carries the level-12 pixel in its top bits
    v=hp.ang2vec(ra,dec,lonlat=True);px=hp.query_disc(4096,v,np.radians(rad/3600),inclusive=True,nest=True);out=[];gr={}
    for p in px:
        for o in range(13):
            k=(o,int(p)>>(2*(12-o)))
            if k in G.parts: gr.setdefault(k,[]).append(int(p));break
    for (o,pix),pp in gr.items():
        url=G.G.BASE+'dataset/Norder=%d/Dir=%d/Npix=%d.parquet'%(o,(pix//10000)*10000,pix);f=G.F(url);x=max(0,f.n-2**20);f.c.append((x,f.n,f.get(x,f.n)));pf=pq.ParquetFile(f);md=pf.metadata;names=[md.schema.column(i).name for i in range(md.num_columns)];k=names.index('source_id');co=[c for c in COL if c in names]
        rg=[(p<<35,(p+1)<<35) for p in pp]
        for g in range(md.num_row_groups):
            st=md.row_group(g).column(k).statistics
            if not any(a<=st.max and b>st.min for a,b in rg): continue
            for c in co:
                q=md.row_group(g).column(names.index(c));a=min(q.dictionary_page_offset or q.data_page_offset,q.data_page_offset);f.c.append((a,a+q.total_compressed_size,f.get(a,a+q.total_compressed_size)))
            t=pf.read_row_group(g,columns=co,use_threads=False).to_pandas();out.append(t);f.c=f.c[:1]
    t=pd.concat(out);dx=(t.ra-ra+180)%360-180;t['x']=dx*np.cos(np.radians(dec))*3600;t['y']=(t.dec-dec)*3600;return t[np.hypot(t.x,t.y)<rad]
def sky(r,ra,dec):         # arcsec east, north of a pixel offset
    cam,ccd,c,w=W.locate(int(r.sector),ra,dec)[0];m=W.cube_meta(int(r.sector),cam,ccd)['wcs'];e=1/3600*10
    p0=np.array(W.sky2pix(m,ra,dec));pe=(np.array(W.sky2pix(m,ra+e/np.cos(np.radians(dec)),dec))-p0)/10;pn=(np.array(W.sky2pix(m,ra,dec+e))-p0)/10;ref=(r.oy,r.ox) if r.own_sn>8 else (0,0);return np.linalg.solve(np.column_stack([pe,pn]),[r.dx-ref[1],r.dy-ref[0]])
if __name__=='__main__':
    p=pd.read_csv(os.path.join(H,'placement.csv'));p=p[p.sn>8];q=pd.read_csv(os.path.join(H,'refined.csv')).set_index('row_id');J=[]
    for rid,g in p.groupby('row_id'):
        ra,dec=S.C.ra_deg[rid],S.C.dec_deg[rid];o=np.array([sky(r,ra,dec) for r in g.itertuples()]);m=np.median(o,0);J.append((rid,ra,dec,m,np.hypot(*(o-m).T).max(),len(g),np.median(g.ap_ppt),q.depth[rid]))
    def do(a):
        rid,ra,dec,m,sc,n,ap,dep=a
        try: t=cone(ra,dec,190)
        except Exception as ex: return rid,None,repr(ex)[:80]
        return rid,t,''
    with ThreadPoolExecutor(8) as ex: R=list(ex.map(do,J))
    out=[];nb=[]
    for a,(rid,t,er) in zip(J,R):
        r0=dict(row_id=rid,tic=q.tic[rid],P=q.P[rid],P2=q.P2[rid],depth_ppt=a[7],n_sec=a[5],east=a[3][0],north=a[3][1],sep=np.hypot(*a[3]),scatter=a[4])
        if t is None: out.append(dict(r0,note=er));continue
        i0=np.hypot(t.x,t.y).values.argmin();z=t.iloc[i0];d=np.hypot(t.x-a[3][0],t.y-a[3][1]);fr=10**(-.4*(t.phot_g_mean_mag-z.phot_g_mean_mag));ok=(fr>1e-3*a[7]/2)|(np.arange(len(t))==i0);sg=np.hypot(4,a[4]/2)
        c=t[ok].assign(dist=d[ok],fr=fr[ok]);c=c.assign(rank=(c.dist/sg)**2-2*np.log(np.minimum(c.fr,1)+1e-6)*.5).sort_values('rank');b=c.iloc[0];nb.append(c[c.dist<25].head(5).assign(row_id=rid));tgt=b.source_id==z.source_id
        dpm=np.hypot(b.pmra-z.pmra,b.pmdec-z.pmdec);dpl=(b.parallax-z.parallax)/np.hypot(b.parallax_error,z.parallax_error)
        out.append(dict(r0,source=int(b.source_id),is_target=tgt,dist=b.dist,src_sep=np.hypot(b.x-z.x,b.y-z.y),G=b.phot_g_mean_mag,bp_rp=b.bp_rp,G_target=z.phot_g_mean_mag,plx=b.parallax,plx_target=z.parallax,plx_z=dpl if not tgt else np.nan,dpm=dpm if not tgt else np.nan,pm_target=np.hypot(z.pmra,z.pmdec),var=b.phot_variable_flag,second=int(c.iloc[1].source_id) if len(c)>1 else 0,second_dist=c.iloc[1].dist if len(c)>1 else np.nan,second_G=c.iloc[1].phot_g_mean_mag if len(c)>1 else np.nan))
    pd.DataFrame(out).round(4).to_csv(os.path.join(H,'identified.csv'),index=False);pd.concat(nb).round(5).to_csv(os.path.join(H,'neighbours.csv'),index=False);print(len(out),'rows')
